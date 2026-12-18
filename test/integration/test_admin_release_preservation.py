"""Release checks using real workflow services with offline extraction."""

import csv
from copy import deepcopy
import json
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from modules.db.connection import managed_connect
from modules.db.repositories import DocumentRepository, TaskRunRepository
from modules.services.pipeline_definition_service import PipelineDefinitionService
from modules.services.processing_worker import ProcessingWorker
from test.helpers_business_validation_workflow import offline_invoice_workflows
from test.helpers_sqlite import TempConfig
from test.integration.test_lookup_pipeline import _add_gate, _definition, _publish
from test.integration.test_lookup_review import VALUES, _action, _api, _pause, config


def test_required_lookup_and_optional_skip_preserve_exports(
    config: TempConfig, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A required missing match cannot be skipped, even with a valid optional skip."""
    definition = _definition(tmp_path)
    tasks = definition["tasks"]
    tasks["lookup"]["params"]["on_no_match"] = "review"
    optional = tasks["billing"] = deepcopy(tasks["lookup"])
    optional["params"].update(reference_file="optional.csv", required=False)
    optional["params"]["returns"][0]["field"] = "billing_id"
    (tmp_path / "register.csv").write_text("Tax,Name,Code\n00123,Acme,00042\n", encoding="utf-8")
    (tmp_path / "optional.csv").write_text("Tax,Name,Code\n", encoding="utf-8")
    tasks["csv"] = {
        "module": "standard_step.storage.store_metadata_as_csv",
        "class": "StoreMetadataAsCsv",
        "params": {"data_dir": str(tmp_path / "exports"), "filename": "{id}"},
    }
    _add_gate(config, definition)
    definition["pipeline"] = ["extract", "lookup", "billing", "gate", "output", "csv"]
    version = _publish(config, definition)
    document_id, review_id = _pause(config, tmp_path, version, {**VALUES, "tax": "missing"})
    url = f"/api/review/items/{review_id}"
    with TestClient(_api(config, monkeypatch)) as client, offline_invoice_workflows():
        assert client.post(url + "/claim", json={}).status_code == 200
        detail = client.get(url).json()
        request = {"expected_revision": detail["review_revision"]}
        held = client.post(url + "/revalidate", json=request).json()["lookup_review"]
        lookups = {item["task_key"]: item for item in held["lookups"]}
        assert held["blocked"] and lookups["lookup"]["outcome"] == "no_match"
        assert not lookups["lookup"]["can_skip"] and lookups["billing"]["can_skip"]
        skips = {key: _action(item["evaluation_token"], None) for key, item in lookups.items()}
        assert client.post(url + "/complete", json={**request, "lookup_actions": skips}).status_code == 422
        assert client.post(url + "/complete", json=request).status_code == 422
        assert not list((tmp_path / "exports").glob("*"))
        fixed = {**request, "corrections": {"tax": VALUES["tax"]}}
        preview = client.post(url + "/revalidate", json=fixed).json()["lookup_review"]
        assert preview["blocked"]
        optional_token = next(item["evaluation_token"] for item in preview["lookups"]
                              if item["task_key"] == "billing")
        skip = _action(optional_token, None)
        assert client.post(url + "/complete", json={
            **fixed, "lookup_actions": {"billing": {**skip, "reason": ""}},
        }).status_code == 422
        accepted = {**fixed, "lookup_actions": {"billing": skip}}
        final = client.post(url + "/revalidate", json=accepted).json()["lookup_review"]
        assert not final["blocked"]
        accepted["lookup_preview_token"] = final["preview_token"]
        result = client.post(url + "/complete", json=accepted)
        assert result.status_code == 200 and result.json()["resume_triggered"]
        assert client.post(url + "/complete", json=accepted).status_code == 409
        worker = ProcessingWorker(config)
        # The manual initial run leaves its original queued job before the resume job.
        assert worker.run_once() and worker.run_once()
        assert not worker.run_once()
    expected = {**VALUES, "supplier_id": "00042"}
    json_path, = (tmp_path / "exports").glob("*.json")
    csv_path, = (tmp_path / "exports").glob("*.csv")
    assert json.loads(json_path.read_text(encoding="utf-8")) == expected
    with csv_path.open(encoding="utf-8-sig", newline="") as handle:
        assert list(csv.DictReader(handle)) == [expected]
    with managed_connect(config) as conn:
        execution = PipelineDefinitionService(conn, config).load_for_document(document_id)
        assert execution.version_id == version["id"]
        files = DocumentRepository(conn).list_files(document_id)
        assert sorted(f["file_type"] for f in files if f["file_type"].startswith("export_")) == [
            "export_csv", "export_json",
        ]
        runs = TaskRunRepository(conn).list_by_document(document_id)
        assert [run["task_key"] for run in runs].count("output") == 1
        assert [run["task_key"] for run in runs].count("csv") == 1
