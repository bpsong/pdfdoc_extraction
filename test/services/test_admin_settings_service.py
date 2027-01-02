from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from modules.db.connection import connect
from modules.services.startup_migration_service import initialize_database
from modules.db.repositories import AuditRepository, ConfigVersionRepository
from modules.services.admin_settings_service import (
    AdminAuditService,
    AdminSettingsError,
    AdminSettingsService,
    AdminSummaryService,
)
from test.helpers_sqlite import TempConfig


def _base_config(tmp_path: Path) -> dict[str, Any]:
    export_dir = tmp_path / "exports"
    split_dir = tmp_path / "split"
    export_dir.mkdir(exist_ok=True)
    split_dir.mkdir(exist_ok=True)
    return {
        "ui": {"app_name": "DocFlow AI", "page_size": 25},
        "validation": {
            "config_validation_enabled": True,
            "allow_ui_config_save": False,
            "strict_mode_default": False,
        },
        "review": {"lock_timeout_minutes": 60, "default_queue_name": "default_review"},
        "tasks": {
            "split": {
                "module": "standard_step.split.llamacloud_split",
                "class": "LlamaCloudSplitTask",
                "params": {
                    "enabled": True,
                    "adapter": "mock",
                    "categories": [{"name": "invoice"}],
                    "split_dir": str(split_dir),
                },
            },
            "extract": {
                "module": "standard_step.extraction.extract_pdf",
                "class": "ExtractPdfTask",
                "params": {"fields": {"supplier": {"alias": "Supplier", "type": "str"}}},
            },
            "review": {
                "module": "standard_step.review.review_gate",
                "class": "ReviewGateTask",
                "params": {"confidence_threshold": 0.9},
            },
            "store_json": {
                "module": "standard_step.storage.store_metadata_as_json",
                "class": "StoreMetadataAsJson",
                "params": {"data_dir": str(export_dir), "filename": "{supplier}"},
            },
        },
        "pipeline": ["split", "extract", "review", "store_json"],
    }


def _config(tmp_path: Path) -> TempConfig:
    config = TempConfig(tmp_path / "app.sqlite3", _base_config(tmp_path))
    config._config_path.write_text(yaml.safe_dump(config.get_all(), sort_keys=False), encoding="utf-8")
    initialize_database(config)
    return config


@pytest.mark.parametrize("override", [False, True])
@pytest.mark.parametrize("legacy", [0, -1, 1.5, 9999999999, 9007199254740993])
def test_invalid_timeout_requires_explicit_repair(tmp_path: Path, legacy: int | float, override: bool) -> None:
    config = _config(tmp_path)
    key = "review.lock_timeout_minutes"
    config._values["review"]["lock_timeout_minutes"] = legacy
    config._config_path.write_text(yaml.safe_dump(config.get_all()), encoding="utf-8")
    original = config._config_path.read_bytes()
    with connect(config) as conn:
        service = AdminSettingsService(config, conn)
        if override:
            service.settings.set("admin.non_secret_settings", {key: legacy})
            conn.commit()
        changes = conn.total_changes
        with pytest.raises(AdminSettingsError):
            service.update_admin_settings({"settings": {"ui.page_size": 42}, "expected": {"ui.page_size": 25}})
        with pytest.raises(AdminSettingsError):
            service.update_review_gate_rules({"always_review": True})
        assert conn.total_changes == changes
        assert config._config_path.read_bytes() == original
        snapshot = service.get_admin_settings()
        assert snapshot["settings"][key] == str(legacy)
        assert snapshot["settings"]["ui.page_size"] == 25
        assert snapshot["active_timeout"] == 60 and snapshot["timeout_fallback"]
        patch = {"settings": {key: 45}, "expected": {key: str(legacy)}}
        result = service.update_admin_settings(patch, user="admin")
        assert result["settings"][key] == 45
        assert yaml.safe_load(config._config_path.read_bytes())["review"]["lock_timeout_minutes"] == 45
        assert service.settings.get("admin.non_secret_settings", {})[key] == 45


def test_admin_settings_service_updates_allowed_settings_and_audits(tmp_path: Path) -> None:
    config = _config(tmp_path)

    with connect(config) as conn:
        service = AdminSettingsService(config, conn)
        before = service.get_admin_settings()

        result = service.update_admin_settings(
            {
                "expected": {key: before["settings"][key] for key in (
                    "ui.app_name", "ui.page_size", "review.lock_timeout_minutes"
                )},
                "settings": {
                    "ui.app_name": "Invoice Ops",
                    "ui.page_size": 50,
                    "review.lock_timeout_minutes": 30,
                }
            },
            user="admin",
        )
        active = ConfigVersionRepository(conn).get_active("admin_settings", "default")
        events = AuditRepository(conn).list_admin_events()

    written = yaml.safe_load(config._config_path.read_text(encoding="utf-8"))

    assert before["settings"]["ui.app_name"] == "DocFlow AI"
    assert result["settings"]["ui.app_name"] == "Invoice Ops"
    assert result["settings"]["ui.page_size"] == 50
    assert config.get("review.lock_timeout_minutes") == 30
    assert written["ui"]["app_name"] == "Invoice Ops"
    assert active is not None
    assert "admin_settings_updated" in {event["event_type"] for event in events}


def test_admin_settings_service_rejects_secret_and_unknown_settings(tmp_path: Path) -> None:
    config = _config(tmp_path)

    with connect(config) as conn:
        service = AdminSettingsService(config, conn)
        with pytest.raises(AdminSettingsError):
            service.update_admin_settings({"settings": {"api_key": "secret"}}, user="admin")
        with pytest.raises(AdminSettingsError):
            service.update_admin_settings({"settings": {"ui.admin_enabled": False}}, user="admin")


@pytest.mark.parametrize("key", ["ui.page_size", "review.lock_timeout_minutes"])
def test_integer_settings_reject_fraction(tmp_path: Path, key: str) -> None:
    """An invalid key cannot commit even the valid part of a patch."""
    config = _config(tmp_path)
    with connect(config) as conn:
        service = AdminSettingsService(config, conn)
        before = service.get_admin_settings()["settings"]
        events = AuditRepository(conn).list_admin_events()
        count = "SELECT COUNT(*) FROM config_versions"
        versions = conn.execute(count).fetchone()[0]
        for value in (12.9, True, "87.5"):
            patch = {key: value, "review.default_queue_name": "priority"}
            with pytest.raises(AdminSettingsError, match=key):
                service.update_admin_settings(
                    {"settings": patch, "expected": {k: before[k] for k in patch}}, user="admin",
                )
        assert service.get_admin_settings()["settings"] == before
        assert AuditRepository(conn).list_admin_events() == events
        assert conn.execute(count).fetchone()[0] == versions


def test_admin_audit_service_filters_admin_events_only(tmp_path: Path) -> None:
    config = _config(tmp_path)

    with connect(config) as conn:
        audits = AuditRepository(conn)
        audits.append(event_type="document_paused", event={"metadata": {"reason": "review"}})
        admin_event = audits.append(event_type="admin_pipeline_published", event={"after": {"ok": True}}, user="admin")

        result = AdminAuditService(conn).list_events(user="admin")

    assert result["total"] == 1
    assert result["events"][0]["id"] == admin_event["id"]
    assert result["events"][0]["event_type"] == "admin_pipeline_published"


def test_admin_audit_service_paginates_and_sorts(tmp_path: Path) -> None:
    config = _config(tmp_path)

    with connect(config) as conn:
        audits = AuditRepository(conn)
        audits.append(event_type="admin_zeta", event={}, user="z-user")
        audits.append(event_type="admin_alpha", event={}, user="a-user")
        result = AdminAuditService(conn).list_events(
            limit=1, offset=1, sort_by="event_type", sort_dir="asc"
        )

    assert result["total"] == 2
    assert result["events"][0]["event_type"] == "admin_zeta"
    assert result["sort_by"] == "event_type"
    assert result["sort_dir"] == "asc"


def test_admin_summary_counts_versions_without_loading_bodies(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = _config(tmp_path)
    with connect(config) as conn:
        for version_id, status in (
            ("version-draft", "draft"),
            ("version-published", "published"),
            ("version-archived", "archived"),
        ):
            conn.execute(
                """INSERT INTO config_versions(
                    id, config_type, name, status, content_text, content_hash, created_at
                ) VALUES (?, 'pipeline', 'synthetic', ?, ?, 'synthetic', '2026-01-01')""",
                (version_id, status, "S" * 65536),
            )

        def fail_full_list(*args: Any, **kwargs: Any) -> None:
            raise AssertionError("Admin summary must not load version bodies")

        monkeypatch.setattr(ConfigVersionRepository, "list_versions", fail_full_list)
        result = AdminSummaryService(config, conn).summary()

    assert result["config_versions"] == {
        "total": 3,
        "drafts": 1,
        "published": 1,
    }


def test_settings_simultaneous_writers(tmp_path: Path) -> None:
    """Two independent writers starting from 25 cannot both replace it."""
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    config = _config(tmp_path)
    start = Barrier(2)

    def save(value: int) -> int | None:
        with connect(config) as conn:
            service = AdminSettingsService(config, conn)
            start.wait(timeout=10)
            try:
                service.update_admin_settings({
                    "settings": {"ui.page_size": value}, "expected": {"ui.page_size": 25}
                })
            except AdminSettingsError as error:
                assert "changed" in str(error)
                return None
            return value

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(save, (87, 43)))
    assert results.count(None) == 1
    winner = next(v for v in results if v is not None)
    with connect(config) as conn:
        service = AdminSettingsService(config, conn)
        assert service.get_admin_settings()["settings"]["ui.page_size"] == winner
        assert config.get("ui.page_size") == winner
        assert yaml.safe_load(config._config_path.read_text())["ui"]["page_size"] == winner
        service.update_admin_settings({"settings": {"ui.page_size": winner}, "expected": {"ui.page_size": 25}})
        with pytest.raises(AdminSettingsError, match="changed"):
            service.update_admin_settings({
                "settings": {"ui.page_size": 77, "review.lock_timeout_minutes": 43},
                "expected": {"ui.page_size": 25, "review.lock_timeout_minutes": 60},
            })
        assert service.get_admin_settings()["settings"]["review.lock_timeout_minutes"] == 60
        assert len(service.versions.list_versions("admin_settings")) == 1
        events = AuditRepository(conn).list_admin_events()
        assert sum(e["event_type"] == "admin_settings_updated" for e in events) == 1
        service.update_admin_settings({
            "settings": {"review.lock_timeout_minutes": 43}, "expected": {"review.lock_timeout_minutes": 60},
        })
        assert service.get_admin_settings()["settings"]["ui.page_size"] == winner


@pytest.mark.parametrize("failure", ["audit", "file"])
def test_settings_rollback(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: str) -> None:
    config = _config(tmp_path)
    original = config._config_path.read_bytes()

    def fail(*args: Any, **kwargs: Any) -> None:
        raise OSError("synthetic failure")

    with connect(config) as conn:
        service = AdminSettingsService(config, conn)
        if failure == "audit":
            monkeypatch.setattr(service.audit, "append_event", fail)
        else:
            monkeypatch.setattr(service, "_write_active_config", fail)
        with pytest.raises(OSError, match="synthetic"):
            service.update_admin_settings({"settings": {"ui.page_size": 87}, "expected": {"ui.page_size": 25}})
        assert service.get_admin_settings()["settings"]["ui.page_size"] == 25
        assert config.get("ui.page_size") == 25
        assert config._config_path.read_bytes() == original
        assert not service.versions.list_versions("admin_settings")
        assert not any(e["event_type"] == "admin_settings_updated" for e in AuditRepository(conn).list_admin_events())


def test_commit_failure_preserves_active_settings(tmp_path: Path) -> None:
    """A failed SQLite commit must not leave a new deployment file behind."""
    import sqlite3

    config = _config(tmp_path)
    original = config._config_path.read_bytes()

    def reject_commit(code: int, statement: str | None, *_: object) -> int:
        if code == sqlite3.SQLITE_TRANSACTION and statement == "COMMIT":
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    with connect(config) as conn:
        service = AdminSettingsService(config, conn)
        conn.set_authorizer(reject_commit)
        with pytest.raises(sqlite3.DatabaseError):
            service.update_admin_settings({"settings": {"ui.page_size": 87}, "expected": {"ui.page_size": 25}})
        conn.set_authorizer(None)
        assert service.get_admin_settings()["settings"]["ui.page_size"] == 25
        assert not service.versions.list_versions("admin_settings")
        assert config.get("ui.page_size") == 25
        assert config._config_path.read_bytes() == original


@pytest.mark.parametrize("failure", ["replace", "commit"])
def test_gate_rollback(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: str) -> None:
    import sqlite3

    config = _config(tmp_path)
    original = config._config_path.read_bytes()

    def reject_commit(code: int, statement: str | None, *_: object) -> int:
        if code == sqlite3.SQLITE_TRANSACTION and statement == "COMMIT":
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    def reject_replace(*_: object) -> None:
        raise OSError("synthetic replacement failure")

    with connect(config) as conn:
        service = AdminSettingsService(config, conn)
        if failure == "commit":
            conn.set_authorizer(reject_commit)
        else:
            monkeypatch.setattr(Path, "replace", reject_replace)
        with pytest.raises(sqlite3.DatabaseError if failure == "commit" else OSError):
            service.update_review_gate_rules({
                "settings": {"confidence_threshold": 0.96, "lock_timeout_minutes": 45},
                "expected": {"lock_timeout_minutes": 60},
            })
        conn.set_authorizer(None)
        assert service.get_review_gate_rules()["settings"]["confidence_threshold"] == 0.9
        assert service.get_admin_settings()["settings"]["review.lock_timeout_minutes"] == 60
        assert config.get("review.lock_timeout_minutes") == 60
        assert config._config_path.read_bytes() == original
        assert not service.versions.list_versions("review_gate_rules")
        assert not any(e["event_type"] == "admin_review_gate_rules_updated"
                       for e in AuditRepository(conn).list_admin_events())


def test_overlapping_settings_writers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Pause the gate read and prove a second connection cannot commit between read and merge."""
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    gate_read, attempted, resume = Event(), Event(), Event()
    config = _config(tmp_path)
    key = "review.lock_timeout_minutes"

    def update_gate() -> None:
        with connect(config) as conn:
            service = AdminSettingsService(config, conn)
            read = service.get_review_gate_rules

            def pause() -> dict[str, Any]:
                result = read()
                assert conn.in_transaction
                gate_read.set()
                assert resume.wait(10)
                return result

            monkeypatch.setattr(service, "get_review_gate_rules", pause)
            service.update_review_gate_rules({"confidence_threshold": 0.96}, user="admin")

    def update_dashboard() -> None:
        with connect(config) as conn:
            conn.set_trace_callback(lambda sql: attempted.set() if sql.startswith("BEGIN IMMEDIATE") else None)
            AdminSettingsService(config, conn).update_admin_settings({
                "settings": {key: 45, "ui.page_size": 41}, "expected": {key: 60, "ui.page_size": 25},
            }, user="admin")

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(update_gate)
        assert gate_read.wait(10)
        second = pool.submit(update_dashboard)
        try:
            assert attempted.wait(5)
            assert not second.done()
        finally:
            resume.set()
        first.result()
        second.result()

    with connect(config) as conn:
        service = AdminSettingsService(config, conn)
        assert service.get_admin_settings()["settings"][key] == 45
        assert service.get_review_gate_rules()["settings"]["lock_timeout_minutes"] == 45
        assert service.settings.get("admin.review_gate_rules", {})["lock_timeout_minutes"] == 45
        assert config.get(key) == 45
        saved = yaml.safe_load(config._config_path.read_bytes())
        assert saved["review"]["lock_timeout_minutes"] == 45
        assert saved["tasks"]["review"]["params"]["confidence_threshold"] == 0.96
        assert saved["ui"]["page_size"] == 41
        for kind in ("admin_settings", "review_gate_rules"):
            assert len(service.versions.list_versions(kind)) == 1
            event = "admin_settings_updated" if kind == "admin_settings" else "admin_review_gate_rules_updated"
            assert sum(e["event_type"] == event for e in AuditRepository(conn).list_admin_events()) == 1


def test_gate_timeout_restart(tmp_path: Path) -> None:
    from datetime import datetime, timedelta

    from modules.services.review_service import ReviewService
    from test.helpers_business_validation import seed_business_review

    class Snapshot(TempConfig):
        @property
        def config(self) -> dict[str, Any]:
            return self.get_all()

    config = _config(tmp_path)
    startup = Snapshot(tmp_path / "app.sqlite3", config.get_all())
    seeded = seed_business_review(startup, tmp_path)
    item = seeded["task"].run(seeded["context"])["review_item_id"]
    key = "review.lock_timeout_minutes"
    with connect(startup) as conn:
        reviews = ReviewService(conn, startup)
        reviews.claim(item, "operator")
        original = reviews.reviews.get_lock(item)
        assert original
        settings = AdminSettingsService(startup, conn)
        settings.update_admin_settings({"settings": {key: 45}, "expected": {key: 60}})
        settings.update_review_gate_rules({"confidence_threshold": 0.96})
        assert settings.get_admin_settings()["active_timeout"] == 60
        assert settings.get_review_gate_rules()["settings"]["lock_timeout_minutes"] == 45
        restarted = Snapshot(tmp_path / "app.sqlite3", yaml.safe_load(config._config_path.read_bytes()))
        current = ReviewService(conn, restarted)
        assert current.reviews.get_lock(item) == original
        current.release(item, "operator")
        current.claim(item, "operator")
        new = current.reviews.get_lock(item)
        assert new
        for lock, minutes in ((original, 60), (new, 45)):
            duration = datetime.fromisoformat(lock["expires_at"]) - datetime.fromisoformat(lock["locked_at"])
            assert duration == timedelta(minutes=minutes)
