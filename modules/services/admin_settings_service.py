"""Admin-facing settings, summary, and audit services."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from pathlib import Path
import sqlite3
from typing import Any

import yaml

from modules.config_protocol import ConfigProvider as ConfigManager, get_all_config
from modules.db.connection import immediate_transaction, json_loads
from modules.db.repositories import (
    AppSettingsRepository,
    AuditRepository,
    ConfigVersionRepository,
    PipelineTemplateRepository,
)
from modules.services.config_validation_service import ConfigValidationService
from modules.services.audit_service import AuditService
from modules.services.review_timeout import MAX_LOCK_MINUTES, effective_lock_minutes, valid_lock_minutes
from modules.services.pipeline_config_service import PipelineConfigService


ADMIN_SETTINGS_KEY = "admin.non_secret_settings"
TIMEOUT_KEY = "review.lock_timeout_minutes"
REVIEW_GATE_SETTINGS_KEY = "admin.review_gate_rules"
SPLIT_SETTINGS_KEY = "admin.split_settings"
ADMIN_SETTINGS_CONFIG_TYPE = "admin_settings"
REVIEW_GATE_CONFIG_TYPE = "review_gate_rules"
SPLIT_SETTINGS_CONFIG_TYPE = "split_settings"
CONFIG_NAME = "default"

REVIEW_SCOPES = {"document", "low_confidence_fields", "schema_errors", "split_result"}
RESUME_POLICIES = {"next_task"}
UNCATEGORIZED_POLICIES = {"include", "forbid", "omit"}
SECRET_KEYS = {
    "api_key",
    "apikey",
    "password",
    "password_hash",
    "secret",
    "secret_key",
    "token",
    "access_token",
    "refresh_token",
    "authorization",
}
EDITABLE_SETTINGS: dict[str, dict[str, Any]] = {
    "ui.app_name": {"group": "ui", "label": "Application Name", "type": "string", "default": "DocFlow AI"},
    "ui.page_size": {"group": "ui", "label": "Default Page Size", "type": "positive_int", "default": 25},
    "validation.config_validation_enabled": {
        "group": "validation",
        "label": "Configuration Validation",
        "type": "bool",
        "default": True,
    },
    "validation.strict_mode_default": {
        "group": "validation",
        "label": "Strict Mode Default",
        "type": "bool",
        "default": False,
    },
    "validation.allow_ui_config_save": {
        "group": "validation",
        "label": "Allow UI Config Save",
        "type": "bool",
        "default": False,
    },
    "review.default_queue_name": {
        "group": "review",
        "label": "Default Review Queue",
        "type": "string",
        "default": "default_review",
    },
    TIMEOUT_KEY: {
        "group": "review",
        "label": "Review Lock Timeout",
        "type": "positive_int",
        "default": 60,
    },
}


class AdminSettingsError(ValueError):
    """Raised when an admin settings payload is invalid."""


class AdminSettingsConflict(AdminSettingsError):
    """A submitted field changed after the caller's last settings read."""

    def __init__(self, current: dict[str, Any]) -> None:
        super().__init__("Settings changed. Compare your edits with the saved values.")
        self.current = current


class AdminSettingsService:
    """Read and persist non-secret admin configuration settings."""

    def __init__(self, config_manager: ConfigManager, conn: sqlite3.Connection) -> None:
        """Initialize the service.

        Args:
            config_manager: Active application configuration.
            conn: SQLite connection for settings, versions, and audit events.
        """
        self.config_manager = config_manager
        self.conn = conn
        self.settings = AppSettingsRepository(conn)
        self.versions = ConfigVersionRepository(conn)
        self.audit = AuditService(conn)

    def get_review_gate_rules(self) -> dict[str, Any]:
        """Return normalized review-gate settings for the admin UI."""
        config = self._active_config()
        task_key, task_params, all_task_keys = self._task_params(config, "ReviewGateTask")
        stored = self.settings.get(REVIEW_GATE_SETTINGS_KEY, {})
        defaults = self._review_gate_defaults(config)
        current = self._normalize_review_gate_rules(
            {
                **defaults,
                **task_params,
                **(stored if isinstance(stored, dict) else {}),
                "lock_timeout_minutes": defaults["lock_timeout_minutes"],
            }
        )
        return {
            "settings": current,
            "task_key": task_key,
            "task_keys": all_task_keys,
            "source": "task_params" if task_key else "app_settings",
            "pass_through_behavior": {
                "status": "passed",
                "review_required": False,
                "description": "When all fields meet or exceed the confidence threshold, no review item is created.",
            },
        }

    def update_review_gate_rules(self, payload: dict[str, Any], *, user: str | None = None) -> dict[str, Any]:
        """Persist normalized review-gate settings and audit the change."""
        with self._settings_transaction() as rollback:
            return self._apply_gate_patch(payload, user, rollback)

    def _apply_gate_patch(
        self, payload: dict[str, Any], user: str | None, rollback: ExitStack,
    ) -> dict[str, Any]:
        """Merge partial rules against the latest saved timeout under the writer lock."""
        snapshot = self.get_review_gate_rules()
        before = snapshot["settings"]
        incoming = self._payload_settings(payload)
        config = self._active_config()
        # Overview & Settings can compare and repair invalid legacy values.
        _check_timeout(_get_nested(config, TIMEOUT_KEY, 60))
        key = "lock_timeout_minutes"
        if key in incoming:
            _check_timeout(incoming[key])
        after = self._normalize_review_gate_rules({**before, **incoming})
        expected = payload.get("expected", {})
        if "expected" in payload and (
            key not in incoming or not isinstance(expected, dict) or expected.keys() != {key}
            or type(expected[key]) is not int or not valid_lock_minutes(expected[key])
        ):
            raise AdminSettingsError("Supply expected.lock_timeout_minutes as the saved integer timeout.")
        if after[key] != before[key] and expected.get(key) != before[key]:
            raise AdminSettingsConflict({key: before[key]})
        if after == before:
            return snapshot

        saved = self.settings.get(ADMIN_SETTINGS_KEY, {})
        if isinstance(saved, dict):
            for name in EDITABLE_SETTINGS.keys() & saved.keys():
                _set_nested(config, name, saved[name])
            self.settings.set(ADMIN_SETTINGS_KEY, {
                **saved, TIMEOUT_KEY: after[key],
            })
        self._apply_review_gate_to_config(config, after)
        self.settings.set(REVIEW_GATE_SETTINGS_KEY, after)
        published = self._record_config_version(
            config_type=REVIEW_GATE_CONFIG_TYPE,
            settings=after,
            user=user,
        )
        self.audit.append_event(
            event_type="admin_review_gate_rules_updated",
            user=user,
            before=before,
            after=after,
            metadata={"config_version_id": published.get("id") if published else None},
        )
        self._publish_config(config, rollback)
        return self.get_review_gate_rules()

    def get_split_settings(self) -> dict[str, Any]:
        """Return normalized non-secret split settings for the admin UI."""
        config = self._active_config()
        task_key, task_params, all_task_keys = self._task_params(config, "LlamaCloudSplitTask")
        stored = self.settings.get(SPLIT_SETTINGS_KEY, {})
        current = self._normalize_split_settings(
            {
                **self._split_defaults(config),
                **task_params,
                **(stored if isinstance(stored, dict) else {}),
            }
        )
        api_key = str(task_params.get("api_key") or stored.get("api_key") or "") if isinstance(stored, dict) else str(task_params.get("api_key") or "")
        return {
            "settings": self._redact_split_settings(current, api_key_configured=bool(api_key)),
            "task_key": task_key,
            "task_keys": all_task_keys,
            "source": "task_params" if task_key else "app_settings",
            "adapter_status": self._split_adapter_status(current, api_key_configured=bool(api_key)),
        }

    def update_split_settings(self, payload: dict[str, Any], *, user: str | None = None) -> dict[str, Any]:
        """Persist non-secret split settings and audit the change."""
        before = self.get_split_settings()["settings"]
        incoming = self._payload_settings(payload)
        if self._contains_secret_key(incoming):
            raise AdminSettingsError("Secret split settings such as api_key cannot be saved through this endpoint.")
        after = self._normalize_split_settings({**before, **incoming})

        config = self._active_config()
        self._apply_split_to_config(config, after)
        self.settings.set(SPLIT_SETTINGS_KEY, after)
        published = self._record_config_version(
            config_type=SPLIT_SETTINGS_CONFIG_TYPE,
            settings=after,
            user=user,
        )
        self._write_active_config(config)
        self._replace_in_memory_config(config)
        self.audit.append_event(
            event_type="admin_split_settings_updated",
            user=user,
            before=before,
            after=after,
            metadata={"config_version_id": published.get("id") if published else None},
        )
        return self.get_split_settings()

    def test_split_connection(self, *, user: str | None = None) -> dict[str, Any]:
        """Return a non-invasive Split adapter readiness check."""
        payload = self.get_split_settings()
        settings = payload["settings"]
        status = payload["adapter_status"]
        self.audit.append_event(
            event_type="admin_split_connection_tested",
            user=user,
            after=status,
            metadata={"enabled": settings["enabled"], "network_checked": False},
        )
        return status

    def review_page_size(self) -> int:
        """Expose only the effective queue preference to signed-in users."""
        stored = self.settings.get(ADMIN_SETTINGS_KEY, {})
        value = self.config_manager.get("ui.page_size", 25)
        if isinstance(stored, dict):
            value = stored.get("ui.page_size", value)
        try:
            return min(_positive_int(value, "ui.page_size"), 100)
        except (AdminSettingsError, OverflowError):
            return 25

    def get_admin_settings(self) -> dict[str, Any]:
        """Return editable non-secret runtime settings."""
        config = self._active_config()
        stored = self.settings.get(ADMIN_SETTINGS_KEY, {})
        values = {
            key: _get_nested(config, key, _default_for_setting(schema))
            for key, schema in EDITABLE_SETTINGS.items()
        }
        if isinstance(stored, dict):
            values.update(
                {
                    key: stored[key]
                    for key in EDITABLE_SETTINGS
                    if key in stored
                }
            )
        normalized = {
            key: self._normalize_admin_setting(key, value)
            for key, value in values.items()
        }
        startup = self.config_manager.get(TIMEOUT_KEY, 60)
        return {
            "active_timeout": effective_lock_minutes(startup),
            "timeout_fallback": not valid_lock_minutes(startup),
            "settings": normalized,
            "groups": _settings_groups(normalized),
            "editable_keys": [
                {"key": key, **schema}
                for key, schema in EDITABLE_SETTINGS.items()
            ],
        }

    def update_admin_settings(self, payload: dict[str, Any], *, user: str | None = None) -> dict[str, Any]:
        """Persist allow-listed non-secret runtime settings and audit the change."""
        incoming = self._payload_settings(payload)
        if self._contains_secret_key(incoming):
            raise AdminSettingsError("Secret settings cannot be saved through this endpoint.")
        unknown = sorted(set(incoming) - set(EDITABLE_SETTINGS))
        if unknown:
            raise AdminSettingsError(f"Unsupported admin setting key: {unknown[0]}.")

        expected = payload.get("expected")
        if not isinstance(expected, dict) or expected.keys() != incoming.keys():
            raise AdminSettingsError("Refresh settings and supply the expected value for each edited field.")
        # Validate JSON numbers before int() can truncate them. Limit this
        # check to updates so existing configuration reads remain compatible.
        for key, value in incoming.items():
            if EDITABLE_SETTINGS[key]["type"] == "positive_int" and (
                isinstance(value, bool) or (isinstance(value, float) and not value.is_integer())
            ):
                raise AdminSettingsError(f"{key} must be a positive integer.")
        if TIMEOUT_KEY in incoming:
            _check_timeout(incoming[TIMEOUT_KEY])
        patch = {key: self._normalize_admin_setting(key, value) for key, value in incoming.items()}
        with self._settings_transaction() as rollback:
            return self._apply_settings_patch(patch, expected, user, rollback)

    @contextmanager
    def _settings_transaction(self) -> Iterator[ExitStack]:
        """Serialize both settings endpoints and keep YAML reversible until commit."""
        if self.conn.in_transaction:
            raise AdminSettingsError("Settings updates require a dedicated transaction.")
        with ExitStack() as rollback:
            with immediate_transaction(self.conn):
                yield rollback
            rollback.pop_all()

    def _apply_settings_patch(
        self, patch: dict[str, Any], expected: dict[str, Any], user: str | None, rollback: ExitStack,
    ) -> dict[str, Any]:
        """Compare and publish under the SQLite writer reservation."""
        snapshot = self.get_admin_settings()
        before = snapshot["settings"]
        for key, value in expected.items():
            if key == TIMEOUT_KEY and isinstance(value, str) and not valid_lock_minutes(value):
                # A concurrent repair can change the saved type to an integer.
                # Compare the original text below so this still returns 409.
                continue
            if type(value) is not type(before[key]) or self._normalize_admin_setting(key, value) != value:
                raise AdminSettingsError("Invalid expected setting. Refresh and compare values again.")
        if any(before[key] not in (expected[key], value) for key, value in patch.items()):
            raise AdminSettingsConflict(before)
        after = {**before, **patch}
        _check_timeout(after[TIMEOUT_KEY])
        if after == before:
            return snapshot

        config = self._active_config()
        # A read-only startup snapshot may predate a saved gate edit.
        gate = self.settings.get(REVIEW_GATE_SETTINGS_KEY, {})
        if isinstance(gate, dict) and gate:
            rules = self.get_review_gate_rules()["settings"]
            rules["lock_timeout_minutes"] = after[TIMEOUT_KEY]
            self._apply_review_gate_to_config(config, rules)
            if gate.get("lock_timeout_minutes") != after[TIMEOUT_KEY]:
                self.settings.set(REVIEW_GATE_SETTINGS_KEY, {**gate, "lock_timeout_minutes": after[TIMEOUT_KEY]})
        for key, value in after.items():
            _set_nested(config, key, value)
        self.settings.set(ADMIN_SETTINGS_KEY, after)
        published = self._record_config_version(
            config_type=ADMIN_SETTINGS_CONFIG_TYPE, settings=after, user=user,
        )
        self.audit.append_event(
            event_type="admin_settings_updated",
            user=user,
            before=before,
            after=after,
            metadata={"config_version_id": published.get("id") if published else None},
        )
        result = self.get_admin_settings()
        self._publish_config(config, rollback)
        return result

    def _publish_config(self, config: dict[str, Any], rollback: ExitStack) -> None:
        """Preserve the actual memory snapshot without uncommitted SQLite overrides."""
        config_path = getattr(self.config_manager, "_config_path", None)
        if config_path:
            path = Path(config_path)
            previous = path.read_bytes() if path.exists() else None
            self._write_active_config(config)
            rollback.callback(self._restore_config_file, path, previous)
        rollback.callback(self._replace_in_memory_config, deepcopy(get_all_config(self.config_manager)))
        self._replace_in_memory_config(config)

    @staticmethod
    def _restore_config_file(path: Path, previous: bytes | None) -> None:
        """Restore the exact YAML, including comments, after a failed commit."""
        if previous is None:
            path.unlink(missing_ok=True)
            return
        temp = path.with_name(f"{path.name}.rollback")
        temp.write_bytes(previous)
        temp.replace(path)

    def _active_config(self) -> dict[str, Any]:
        """Return a deep copy of the active config mapping."""
        config = get_all_config(self.config_manager)
        snapshot = deepcopy(config) if isinstance(config, dict) else {}
        # A write to another settings group must not undo a pending restart.
        saved = self.settings.get(ADMIN_SETTINGS_KEY, {})
        if isinstance(saved, dict) and TIMEOUT_KEY in saved:
            _set_nested(snapshot, TIMEOUT_KEY, saved[TIMEOUT_KEY])
        return snapshot

    @staticmethod
    def _payload_settings(payload: dict[str, Any]) -> dict[str, Any]:
        """Return the settings object from supported API payload shapes."""
        settings = payload.get("settings", payload)
        if not isinstance(settings, dict):
            raise AdminSettingsError("Settings payload must be an object.")
        return settings

    @staticmethod
    def _normalize_admin_setting(key: str, value: Any) -> Any:
        """Normalize one allow-listed admin setting."""
        if key == TIMEOUT_KEY and not valid_lock_minutes(value):
            # Writes are checked before normalization. Preserve invalid
            # legacy numbers exactly even outside JavaScript's safe range.
            return str(value) if isinstance(value, (str, int, float)) else ""
        schema = EDITABLE_SETTINGS[key]
        setting_type = schema["type"]
        if setting_type == "bool":
            return bool(value)
        if setting_type == "positive_int":
            return _positive_int(value, key)
        text = str(value or "").strip()
        if setting_type in {"string", "path"} and not text:
            raise AdminSettingsError(f"{key} cannot be empty.")
        return text

    @staticmethod
    def _task_params(config: dict[str, Any], class_name: str) -> tuple[str | None, dict[str, Any], list[str]]:
        """Return the first task params and all task keys matching a class."""
        raw_tasks = config.get("tasks")
        tasks: dict[str, Any] = raw_tasks if isinstance(raw_tasks, dict) else {}
        matches: list[tuple[str, dict[str, Any]]] = []
        for task_key, task_config in tasks.items():
            if not isinstance(task_config, dict) or str(task_config.get("class") or "") != class_name:
                continue
            raw_params = task_config.get("params")
            params: dict[str, Any] = raw_params if isinstance(raw_params, dict) else {}
            matches.append((str(task_key), deepcopy(params)))
        if not matches:
            return None, {}, []
        return matches[0][0], matches[0][1], [match[0] for match in matches]

    def _review_gate_defaults(self, config: dict[str, Any]) -> dict[str, Any]:
        """Return review-gate defaults derived from runtime config."""
        raw_review = config.get("review")
        review: dict[str, Any] = raw_review if isinstance(raw_review, dict) else {}
        return {
            "confidence_threshold": 0.8,
            "per_document_type_thresholds": {},
            "field_threshold_overrides": {},
            "review_scope": "low_confidence_fields",
            "queue_name": str(review.get("default_queue_name") or "default_review"),
            "always_review": False,
            "split_confidence_levels_requiring_review": [],
            "business_rule_flag_names": [],
            "require_review_when_missing_confidence": True,
            "require_review_for_missing_required_fields": True,
            "allow_operator_to_edit_high_confidence_fields": True,
            "schema_file": "",
            "resume_policy": "next_task",
            "lock_timeout_minutes": effective_lock_minutes(review.get("lock_timeout_minutes")),
        }

    @staticmethod
    def _normalize_review_gate_rules(raw: dict[str, Any]) -> dict[str, Any]:
        """Normalize and validate review-gate settings."""
        threshold = _float_between(raw.get("confidence_threshold", 0.8), "confidence_threshold")
        per_document = _threshold_map(raw.get("per_document_type_thresholds", {}), "per_document_type_thresholds")
        per_field = _threshold_map(raw.get("field_threshold_overrides", {}), "field_threshold_overrides")
        review_scope = str(raw.get("review_scope") or "low_confidence_fields")
        if review_scope not in REVIEW_SCOPES:
            raise AdminSettingsError(f"review_scope must be one of: {', '.join(sorted(REVIEW_SCOPES))}.")
        resume_policy = str(raw.get("resume_policy") or "next_task")
        if resume_policy not in RESUME_POLICIES:
            raise AdminSettingsError(f"resume_policy must be one of: {', '.join(sorted(RESUME_POLICIES))}.")
        lock_timeout = _positive_int(raw.get("lock_timeout_minutes", 60), "lock_timeout_minutes")
        return {
            "confidence_threshold": threshold,
            "per_document_type_thresholds": per_document,
            "field_threshold_overrides": per_field,
            "review_scope": review_scope,
            "queue_name": str(raw.get("queue_name") or "default_review"),
            "always_review": bool(raw.get("always_review", False)),
            "split_confidence_levels_requiring_review": _string_list(
                raw.get("split_confidence_levels_requiring_review", [])
            ),
            "business_rule_flag_names": _string_list(raw.get("business_rule_flag_names", [])),
            "require_review_when_missing_confidence": bool(raw.get("require_review_when_missing_confidence", True)),
            "require_review_for_missing_required_fields": bool(
                raw.get("require_review_for_missing_required_fields", True)
            ),
            "allow_operator_to_edit_high_confidence_fields": bool(
                raw.get("allow_operator_to_edit_high_confidence_fields", True)
            ),
            "schema_file": str(raw.get("schema_file") or ""),
            "resume_policy": resume_policy,
            "lock_timeout_minutes": lock_timeout,
        }

    def _apply_review_gate_to_config(self, config: dict[str, Any], settings: dict[str, Any]) -> None:
        """Apply review settings to configured ReviewGateTask params."""
        review = config.setdefault("review", {})
        if isinstance(review, dict):
            review["lock_timeout_minutes"] = settings["lock_timeout_minutes"]
            review.setdefault("default_queue_name", settings["queue_name"])

        params = {
            "confidence_threshold": settings["confidence_threshold"],
            "per_document_type_thresholds": settings["per_document_type_thresholds"],
            "field_threshold_overrides": settings["field_threshold_overrides"],
            "split_confidence_levels_requiring_review": settings["split_confidence_levels_requiring_review"],
            "require_review_when_missing_confidence": settings["require_review_when_missing_confidence"],
            "require_review_for_missing_required_fields": settings["require_review_for_missing_required_fields"],
            "always_review": settings["always_review"],
            "schema_file": settings["schema_file"] or None,
            "queue_name": settings["queue_name"],
            "review_scope": settings["review_scope"],
            "allow_operator_to_edit_high_confidence_fields": settings[
                "allow_operator_to_edit_high_confidence_fields"
            ],
            "resume_policy": settings["resume_policy"],
        }
        self._update_task_params(config, "ReviewGateTask", params)

    def _split_defaults(self, config: dict[str, Any]) -> dict[str, Any]:
        """Return split defaults derived from runtime config."""
        return {
            "enabled": False,
            "categories": [],
            "allow_uncategorized": "include",
            "split_dir": "data/app/split",
            "configuration_id": "",
            "project_id": "",
            "organization_id": "",
            "poll_interval_seconds": 1.0,
            "timeout_seconds": 7200.0,
        }

    @staticmethod
    def _normalize_split_settings(raw: dict[str, Any]) -> dict[str, Any]:
        """Normalize and validate non-secret split settings."""
        allow_uncategorized = str(raw.get("allow_uncategorized") or "include")
        if allow_uncategorized not in UNCATEGORIZED_POLICIES:
            raise AdminSettingsError(
                f"allow_uncategorized must be one of: {', '.join(sorted(UNCATEGORIZED_POLICIES))}."
            )
        categories = _normalize_categories(raw.get("categories", []))
        return {
            "enabled": bool(raw.get("enabled", False)),
            "categories": categories,
            "allow_uncategorized": allow_uncategorized,
            "split_dir": str(raw.get("split_dir") or "data/app/split"),
            "configuration_id": str(raw.get("configuration_id") or ""),
            "project_id": str(raw.get("project_id") or ""),
            "organization_id": str(raw.get("organization_id") or ""),
            "poll_interval_seconds": _positive_float(raw.get("poll_interval_seconds", 1.0), "poll_interval_seconds"),
            "timeout_seconds": _positive_float(raw.get("timeout_seconds", 7200.0), "timeout_seconds"),
        }

    @staticmethod
    def _redact_split_settings(settings: dict[str, Any], *, api_key_configured: bool) -> dict[str, Any]:
        """Return split settings with secret state only, not secret values."""
        redacted = deepcopy(settings)
        redacted["api_key_configured"] = api_key_configured
        return redacted

    def _apply_split_to_config(self, config: dict[str, Any], settings: dict[str, Any]) -> None:
        """Apply split settings to configured LlamaCloudSplitTask params."""
        params = {
            "enabled": settings["enabled"],
            "categories": settings["categories"],
            "allow_uncategorized": settings["allow_uncategorized"],
            "split_dir": settings["split_dir"],
            "configuration_id": settings["configuration_id"] or None,
            "project_id": settings["project_id"] or None,
            "organization_id": settings["organization_id"] or None,
            "poll_interval_seconds": settings["poll_interval_seconds"],
            "timeout_seconds": settings["timeout_seconds"],
        }
        self._update_task_params(config, "LlamaCloudSplitTask", params)

    @staticmethod
    def _update_task_params(config: dict[str, Any], class_name: str, params: dict[str, Any]) -> None:
        """Merge params into every configured task matching class_name."""
        raw_tasks = config.get("tasks")
        tasks: dict[str, Any] = raw_tasks if isinstance(raw_tasks, dict) else {}
        for task_config in tasks.values():
            if not isinstance(task_config, dict) or str(task_config.get("class") or "") != class_name:
                continue
            task_params = task_config.setdefault("params", {})
            if isinstance(task_params, dict):
                for key, value in params.items():
                    if value is None:
                        task_params.pop(key, None)
                    else:
                        task_params[key] = value

    def _record_config_version(
        self,
        *,
        config_type: str,
        settings: dict[str, Any],
        user: str | None,
    ) -> dict[str, Any] | None:
        """Persist a published config version row for audit and rollback."""
        draft = self.versions.create_draft(
            config_type=config_type,
            name=CONFIG_NAME,
            content_text=yaml.safe_dump(settings, sort_keys=False, allow_unicode=False),
            created_by=user,
            metadata={"settings": settings},
        )
        return self.versions.publish(draft["id"])

    def _write_active_config(self, config: dict[str, Any]) -> None:
        """Write active config YAML when a config path is available."""
        config_path = getattr(self.config_manager, "_config_path", None)
        if not config_path:
            return
        path = Path(config_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        yaml_text = yaml.safe_dump(config, sort_keys=False, allow_unicode=False)
        temp_path = path.with_name(f"{path.name}.tmp")
        temp_path.write_text(yaml_text, encoding="utf-8")
        temp_path.replace(path)

    def _replace_in_memory_config(self, config: dict[str, Any]) -> None:
        """Keep test and runtime config objects aligned after saving."""
        # Deployment snapshots are read-only. Live admin values come from SQLite.
        descriptor = getattr(type(self.config_manager), "config", None)
        if isinstance(descriptor, property) and descriptor.fset is None:
            return
        if hasattr(self.config_manager, "config"):
            setattr(self.config_manager, "config", deepcopy(config))
        if hasattr(self.config_manager, "_values"):
            setattr(self.config_manager, "_values", deepcopy(config))
        if hasattr(self.config_manager, "values"):
            setattr(self.config_manager, "values", deepcopy(config))

    def _split_adapter_status(self, settings: dict[str, Any], *, api_key_configured: bool) -> dict[str, Any]:
        """Build a non-invasive Split adapter status payload."""
        if not settings.get("enabled"):
            return {
                "ok": False,
                "status": "disabled",
                "message": "LlamaCloud Split is disabled.",
                "api_key_configured": api_key_configured,
                "network_checked": False,
            }
        if not api_key_configured:
            return {
                "ok": False,
                "status": "missing_api_key",
                "message": "Set LLAMA_CLOUD_API_KEY or configure an api_key in the active pipeline task.",
                "api_key_configured": False,
                "network_checked": False,
            }
        if not settings.get("configuration_id") and not settings.get("categories"):
            return {
                "ok": False,
                "status": "missing_configuration",
                "message": "Configure split categories or a LlamaCloud Split configuration ID.",
                "api_key_configured": True,
                "network_checked": False,
            }
        try:
            import llama_cloud  # noqa: F401
        except ImportError:
            return {
                "ok": False,
                "status": "package_missing",
                "message": "The llama-cloud package is not installed.",
                "api_key_configured": True,
                "network_checked": False,
            }
        return {
            "ok": True,
            "status": "ready",
            "message": "Split adapter dependency is available and non-secret settings are valid.",
            "api_key_configured": True,
            "network_checked": False,
        }

    @staticmethod
    def _contains_secret_key(value: Any) -> bool:
        """Return True when the payload attempts to save a secret key."""
        if isinstance(value, dict):
            for key, item in value.items():
                lowered = str(key).lower()
                if lowered in SECRET_KEYS:
                    return True
                if AdminSettingsService._contains_secret_key(item):
                    return True
        if isinstance(value, list):
            return any(AdminSettingsService._contains_secret_key(item) for item in value)
        return False


class AdminAuditService:
    """Read admin-scoped audit events from the immutable audit stream."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.audit = AuditRepository(conn)

    def list_events(
        self,
        *,
        event_type: str | None = None,
        user: str | None = None,
        created_from: str | None = None,
        created_to: str | None = None,
        limit: int = 100,
        offset: int = 0,
        sort_by: str = "created_at",
        sort_dir: str = "desc",
    ) -> dict[str, Any]:
        """Return filtered admin audit events with parsed JSON payloads."""
        safe_limit = min(max(int(limit), 1), 500)
        safe_offset = max(int(offset), 0)
        safe_sort_by = sort_by if sort_by in {"created_at", "user", "event_type"} else "created_at"
        safe_sort_dir = "asc" if str(sort_dir).lower() == "asc" else "desc"
        events = self.audit.list_admin_events(
            event_type=event_type or None,
            user=user or None,
            created_from=created_from or None,
            created_to=created_to or None,
            limit=safe_limit,
            offset=safe_offset,
            sort_by=safe_sort_by,
            sort_dir=safe_sort_dir,
        )
        total = self.audit.count_admin_events(
            event_type=event_type or None,
            user=user or None,
            created_from=created_from or None,
            created_to=created_to or None,
        )
        return {
            "events": [_audit_event_payload(event) for event in events],
            "total": total,
            "limit": safe_limit,
            "offset": safe_offset,
            "sort_by": safe_sort_by,
            "sort_dir": safe_sort_dir,
            "filters": {
                "event_type": event_type,
                "user": user,
                "created_from": created_from,
                "created_to": created_to,
            },
        }


class AdminSummaryService:
    """Build the admin dashboard summary from existing admin services."""

    def __init__(self, config_manager: ConfigManager, conn: sqlite3.Connection) -> None:
        self.config_manager = config_manager
        self.conn = conn
        self.settings = AdminSettingsService(config_manager, conn)
        self.audit = AdminAuditService(conn)

    def summary(self) -> dict[str, Any]:
        """Return configuration, pipeline, settings, split, and audit health."""
        config_health = self._safe_active_config_validation()
        schema_validation = self._safe_schema_validation()
        pipeline = PipelineConfigService(self.config_manager, self.conn).get_pipeline()
        review_gate = self.settings.get_review_gate_rules()
        split = self.settings.get_split_settings()
        recent_audit = self.audit.list_events(limit=5)
        version_counts = ConfigVersionRepository(self.conn).status_counts()

        return {
            "config_health": {
                "valid": bool(config_health.get("valid", False)),
                "summary": config_health.get("summary", {}),
                "source": config_health.get("source"),
            },
            "schema_validation": {
                "valid": bool(schema_validation.get("valid", False)),
                "summary": _summary_for_findings(schema_validation.get("findings", [])),
            },
            "pipeline": {
                "current_template_count": PipelineTemplateRepository(self.conn).count_current(),
                "active": pipeline["active"]["summary"],
                "draft": pipeline["draft"]["summary"] if pipeline.get("draft") else None,
                "has_draft": bool(pipeline.get("has_draft")),
            },
            "review_gate": {
                "task_key": review_gate.get("task_key"),
                "confidence_threshold": review_gate["settings"]["confidence_threshold"],
                "review_scope": review_gate["settings"]["review_scope"],
                "always_review": review_gate["settings"]["always_review"],
            },
            "split": {
                "enabled": bool(split["settings"].get("enabled")),
                "categories": len(split["settings"].get("categories") or []),
                "adapter_status": split.get("adapter_status", {}),
            },
            "audit": {
                "total_admin_events": recent_audit["total"],
                "recent_events": recent_audit["events"],
            },
            "config_versions": version_counts,
        }

    def _safe_active_config_validation(self) -> dict[str, Any]:
        try:
            return ConfigValidationService(self.config_manager).validate_active_config()
        except (OSError, ValueError, TypeError) as exc:
            return {
                "valid": False,
                "source": "active config",
                "summary": {"errors": 1, "warnings": 0},
                "findings": [
                    {
                        "severity": "error",
                        "path": "config",
                        "message": str(exc),
                        "code": "admin-summary-config-validation-failed",
                    }
                ],
            }

    def _safe_schema_validation(self) -> dict[str, Any]:
        try:
            return ConfigValidationService(self.config_manager).validate_all_schemas()
        except (OSError, ValueError, TypeError) as exc:
            return {
                "valid": False,
                "findings": [
                    {
                        "severity": "error",
                        "path": "schemas",
                        "message": str(exc),
                        "code": "admin-summary-schema-validation-failed",
                    }
                ],
            }


def _float_between(value: Any, field_name: str) -> float:
    """Return a float between 0 and 1 inclusive."""
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise AdminSettingsError(f"{field_name} must be a number between 0 and 1.") from exc
    if number < 0 or number > 1:
        raise AdminSettingsError(f"{field_name} must be between 0 and 1.")
    return number


def _positive_float(value: Any, field_name: str) -> float:
    """Return a positive float."""
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise AdminSettingsError(f"{field_name} must be a positive number.") from exc
    if number <= 0:
        raise AdminSettingsError(f"{field_name} must be a positive number.")
    return number


def _check_timeout(value: Any) -> None:
    if not valid_lock_minutes(value):
        raise AdminSettingsError(
            f"review.lock_timeout_minutes must be a positive integer up to {MAX_LOCK_MINUTES} minutes."
        )


def _positive_int(value: Any, field_name: str) -> int:
    """Return a positive integer."""
    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise AdminSettingsError(f"{field_name} must be a positive integer.") from exc
    if number <= 0:
        raise AdminSettingsError(f"{field_name} must be a positive integer.")
    return number


def _threshold_map(value: Any, field_name: str) -> dict[str, float]:
    """Normalize a string-keyed map of confidence thresholds."""
    if value in (None, ""):
        return {}
    if not isinstance(value, dict):
        raise AdminSettingsError(f"{field_name} must be an object.")
    return {str(key): _float_between(item, field_name) for key, item in value.items() if str(key)}


def _string_list(value: Any) -> list[str]:
    """Normalize list-like settings into sorted unique strings."""
    if value in (None, ""):
        return []
    if isinstance(value, str):
        items = [item.strip() for item in value.split(",")]
    elif isinstance(value, (list, tuple, set)):
        items = [str(item).strip() for item in value]
    else:
        raise AdminSettingsError("Expected a list of strings.")
    return sorted({item for item in items if item})


def _normalize_categories(value: Any) -> list[dict[str, str]]:
    """Normalize Split category definitions."""
    if value in (None, ""):
        return []
    if not isinstance(value, list):
        raise AdminSettingsError("categories must be a list.")
    categories: list[dict[str, str]] = []
    for index, item in enumerate(value):
        if isinstance(item, str):
            name = item.strip()
            description = ""
        elif isinstance(item, dict):
            name = str(item.get("name") or "").strip()
            description = str(item.get("description") or "").strip()
        else:
            raise AdminSettingsError(f"categories[{index}] must be an object or string.")
        if not name:
            raise AdminSettingsError(f"categories[{index}].name is required.")
        categories.append({"name": name, "description": description})
    return categories


def _default_for_setting(schema: dict[str, Any]) -> Any:
    """Return a sensible default for an editable setting schema."""
    if "default" in schema:
        return schema["default"]
    setting_type = schema["type"]
    if setting_type == "bool":
        return False
    if setting_type == "positive_int":
        return 1
    return ""


def _get_nested(config: dict[str, Any], key_path: str, default: Any = None) -> Any:
    """Read a dotted key path from a nested mapping."""
    value: Any = config
    for part in key_path.split("."):
        if not isinstance(value, dict):
            return default
        value = value.get(part, default)
    return value


def _set_nested(config: dict[str, Any], key_path: str, value: Any) -> None:
    """Set a dotted key path on a nested mapping."""
    target = config
    parts = key_path.split(".")
    for part in parts[:-1]:
        next_value = target.setdefault(part, {})
        if not isinstance(next_value, dict):
            next_value = {}
            target[part] = next_value
        target = next_value
    target[parts[-1]] = value


def _settings_groups(settings: dict[str, Any]) -> list[dict[str, Any]]:
    """Group editable settings for the admin settings API/UI."""
    groups: dict[str, list[dict[str, Any]]] = {}
    for key, schema in EDITABLE_SETTINGS.items():
        group = schema["group"]
        groups.setdefault(group, []).append(
            {
                "key": key,
                "label": schema["label"],
                "type": schema["type"],
                "value": settings.get(key),
            }
        )
    return [
        {
            "name": group,
            "settings": rows,
        }
        for group, rows in groups.items()
    ]


def _audit_event_payload(row: dict[str, Any]) -> dict[str, Any]:
    """Parse one audit row for API consumers."""
    event = json_loads(row.get("event_json"), {})
    if not isinstance(event, dict):
        event = {"value": event}
    return {
        "id": row.get("id"),
        "batch_id": row.get("batch_id"),
        "document_id": row.get("document_id"),
        "review_item_id": row.get("review_item_id"),
        "user": row.get("user"),
        "event_type": row.get("event_type"),
        "created_at": row.get("created_at"),
        "event": event,
        "before": event.get("before"),
        "after": event.get("after"),
        "metadata": event.get("metadata") if isinstance(event.get("metadata"), dict) else {},
    }


def _summary_for_findings(findings: Any) -> dict[str, int]:
    """Build validation summary counts from finding payloads."""
    if not isinstance(findings, list):
        return {"errors": 0, "warnings": 0}
    return {
        "errors": sum(1 for finding in findings if isinstance(finding, dict) and finding.get("severity") == "error"),
        "warnings": sum(
            1 for finding in findings if isinstance(finding, dict) and finding.get("severity") == "warning"
        ),
    }
