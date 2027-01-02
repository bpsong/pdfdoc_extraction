from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from fastapi import FastAPI
from fastapi.testclient import TestClient

import modules.api_router as api_router
from modules.services.startup_migration_service import initialize_database
from test.helpers_sqlite import TempConfig, initialize_test_users


def _base_config(tmp_path: Path) -> dict[str, Any]:
    export_dir = tmp_path / "exports"
    split_dir = tmp_path / "split"
    export_dir.mkdir(exist_ok=True)
    split_dir.mkdir(exist_ok=True)
    return {
        "auth": {"roles_enabled": True, "default_admin_users": ["admin"]},
        "authentication": {"username": "admin"},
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
    initialize_test_users(config)
    return config


def _client(monkeypatch, config: TempConfig, *, username: str = "admin") -> TestClient:
    app = FastAPI()
    app.include_router(api_router.build_router())

    def fake_get_dependencies():
        return config, None, None, None, None

    monkeypatch.setattr(api_router, "get_dependencies", fake_get_dependencies)
    app.dependency_overrides[api_router.get_current_user] = lambda: username
    return TestClient(app)


def test_legacy_timeout_concurrent_repair(monkeypatch: Any, tmp_path: Path) -> None:
    config = _config(tmp_path)
    config._values["review"]["lock_timeout_minutes"] = 9007199254740993
    endpoint = "/api/admin/settings"
    assert _client(monkeypatch, config, username="operator").get(endpoint).status_code == 403
    admin = _client(monkeypatch, config)
    snapshot = admin.get(endpoint).json()
    key = "review.lock_timeout_minutes"
    assert snapshot["settings"][key] == "9007199254740993"
    assert snapshot["active_timeout"] == 60 and snapshot["timeout_fallback"]
    expected = {key: snapshot["settings"][key]}
    assert admin.put(endpoint, json={"settings": {key: 45}, "expected": expected}).status_code == 200
    stale = admin.put(endpoint, json={"settings": {key: 30}, "expected": expected})
    assert stale.status_code == 409
    assert stale.json()["detail"]["settings"][key] == 45
    assert admin.get(endpoint).json()["settings"][key] == 45


def test_admin_summary_and_settings_api(monkeypatch, tmp_path: Path) -> None:
    config = _config(tmp_path)
    client = _client(monkeypatch, config)

    summary = client.get("/api/admin/summary")
    assert summary.status_code == 200
    assert summary.json()["pipeline"]["active"]["enabled_steps"] == 4

    endpoint = "/api/admin/settings"
    original = client.get(endpoint).json()["settings"]
    patch = {"ui.page_size": 40, "review.default_queue_name": "priority"}
    expected = {key: original[key] for key in patch}
    body = {"settings": patch, "expected": expected}
    operator = _client(monkeypatch, config, username="operator")
    assert operator.put(endpoint, json=body).status_code == 403
    assert client.put(endpoint, json={"settings": patch}).status_code == 400
    client.cookies.set("access_token", "browser-token")
    client.cookies.set("csrf_token", "csrf-test-token")
    assert client.put(endpoint, json=body).status_code == 403
    client.headers["X-CSRF-Token"] = "csrf-test-token"
    for key in ("secret_key", "ui.unknown"):
        rejected = client.put(endpoint, json={"settings": {key: "private-sample"}, "expected": {key: ""}})
        assert rejected.status_code == 400
        assert "private-sample" not in rejected.text
    for key in ("ui.page_size", "review.lock_timeout_minutes"):
        for edits in ({key: 87.5}, {key: 12.9, "review.default_queue_name": "priority"}):
            response = client.put(endpoint, json={
                "settings": edits, "expected": {k: original[k] for k in edits},
            })
            assert response.status_code == 400
            assert key in response.json()["detail"]
    for limit in (525601, 9999999999):
        response = client.put(endpoint, json={
            "settings": {"review.lock_timeout_minutes": limit, "ui.page_size": 10},
            "expected": {"review.lock_timeout_minutes": 60, "ui.page_size": original["ui.page_size"]},
        })
        assert response.status_code == 400
        assert "525600" in response.json()["detail"]
    for invalid in (None, {}, {**expected, "extra": 0}, {**expected, "ui.page_size": True}):
        assert client.put(endpoint, json={"settings": patch, "expected": invalid}).status_code == 400
    assert client.get(endpoint).json()["settings"] == original
    settings = client.put(
        endpoint, json={"settings": patch, "expected": expected},
    )
    assert settings.status_code == 200
    assert settings.json()["settings"]["ui.page_size"] == 40
    stale = client.put(endpoint, json={"settings": {**patch, "ui.page_size": 55}, "expected": expected})
    assert stale.status_code == 409
    assert stale.json()["detail"]["settings"] == settings.json()["settings"]
    assert client.get(endpoint).json()["settings"] == settings.json()["settings"]
