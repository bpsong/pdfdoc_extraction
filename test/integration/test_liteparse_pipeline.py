"""Versioned local extraction, review pause/resume and registered outputs."""

import csv
from importlib.metadata import version as distribution_version
from pathlib import Path
import json
from types import SimpleNamespace
from typing import Any

import pytest

from modules.db.connection import connect, json_loads
from modules.db.repositories import (
    DocumentRepository, ExtractionRepository, ReviewRepository, TaskRunRepository,
)
from modules.services.pipeline_template_service import PipelineTemplateService
from modules.services.review_schema_version_service import ReviewSchemaVersionService
from modules.services.startup_migration_service import initialize_database
from modules.workflow_manager import WorkflowManager
from standard_step.extraction.liteparse_adapter import DEFAULTS, LiteParseOllamaAdapter
from test.helpers_sqlite import TempConfig
from test.integration.test_glm_ocr_pipeline import (
    _NoopCleanupTask, _complete_review, _ingest_upload,
)
from test.workflow.test_workflow_task_run_tracking import _patch_prefect


FIELDS = {
    "reference": {"alias": "Reference", "type": "str"},
    "entries": {"alias": "Entries", "type": "List[Any]", "is_table": True,
                "item_fields": {"quantity": {"alias": "Quantity", "type": "float"}}},
}
SCHEMA = {"fields": {
    "reference": {"type": "string", "required": True},
    "entries": {"type": "array", "required": True, "items": {
        "type": "object", "properties": {"quantity": {"type": "number"}},
    }},
}}


@pytest.mark.parametrize("backend", [None, "ocria-nano"])
@pytest.mark.parametrize("review_required", [True, False])
def test_versioned_generic_task_persists_reviews_resumes_and_exports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, review_required: bool,
    backend: str | None,
) -> None:
    config = TempConfig(tmp_path / "test.sqlite3", {
        "watch_folder": {"processing_dir": str(tmp_path / "processing")},
    })
    initialize_database(config)
    _patch_prefect(monkeypatch)
    monkeypatch.setattr("modules.workflow_loader.CleanupTask", _NoopCleanupTask)
    output = tmp_path / "json"
    with connect(config) as conn:
        forms = ReviewSchemaVersionService(conn)
        form = forms.create_template(schema_key="local-review", name="Local review",
                                     initial_schema=SCHEMA, user="admin")
        form_version = forms.publish(form["template"]["id"], expected_revision=1,
                                     user="admin")["version"]
        forms.update_template(form["template"]["id"], status="active", user="admin")
        tasks = {
            "local": {"module": "standard_step.extraction.liteparse_extract",
                      "class": "LiteParseExtractTask", "params": {"fields": FIELDS}},
            "review": {"module": "standard_step.review.review_gate",
                       "class": "ReviewGateTask", "params": {
                           "schema_version_id": form_version["id"],
                           "require_review_when_missing_confidence": True,
                           "review_scope": "document", "resume_policy": "next_task",
                       }},
            "json": {"module": "standard_step.storage.store_metadata_as_json",
                     "class": "StoreMetadataAsJson", "params": {
                         "data_dir": str(output), "filename": "{id}",
                         "extraction": {"fields": FIELDS},
                     }},
            "csv": {"module": "standard_step.storage.store_metadata_as_csv",
                    "class": "StoreMetadataAsCsv", "params": {
                        "data_dir": str(output), "filename": "{id}",
                        "extraction": {"fields": FIELDS},
                    }},
        }
        if backend is not None:
            tasks["local"]["params"]["ocr_backend"] = backend
        if not review_required:
            tasks.pop("review")
        pipelines = PipelineTemplateService(conn)
        template = pipelines.create_template(
            template_key="local-generic", name="Local generic",
            initial_definition={"schema_version": 1, "tasks": tasks,
                                "pipeline": list(tasks)}, user="admin",
        )
        version = pipelines.publish(template["template"]["id"],
                                    expected_revision=1, user="admin")["version"]
        pipelines.update_template(template["template"]["id"], status="active", user="admin")

    calls = []

    def parse(adapter: LiteParseOllamaAdapter, pdf: Path) -> Any:
        calls.append(adapter.options["ocr_backend"])
        item = SimpleNamespace(text="0007 2.5", words=[], x=10, y=20, width=80, height=11)
        page = SimpleNamespace(page_num=1, width=600, height=800, text=item.text,
                               text_items=[item], complexity=None)
        return SimpleNamespace(pages=[page], page_errors=[], total_pages=1)

    def request(adapter: LiteParseOllamaAdapter, route: str, payload: Any = None) -> dict:
        if route == "/api/tags":
            return {"models": [{"name": DEFAULTS["model"], "details": {"format": "gguf"}}]}
        data = {"reference": {"value": "0007", "source_ids": ["p1_e0"]},
                "entries": [{"quantity": {"value": 2.5, "source_ids": ["p1_e0"]}}]}
        return {"done": True, "done_reason": "stop", "message": {"content": json.dumps(data)}}

    monkeypatch.setattr(LiteParseOllamaAdapter, "_parse", parse)
    monkeypatch.setattr(LiteParseOllamaAdapter, "_request", request)
    pdf = tmp_path / "manifest.pdf"
    pdf.write_bytes(b"%PDF-1.4\n% synthetic")
    batch = _ingest_upload(config, version["id"], pdf)
    document = batch["documents"][0]
    assert WorkflowManager(config).trigger_workflow_for_file(
        str(pdf), document["id"], pdf.name, "web",
        batch_id=batch["batch"]["id"], document_id=document["id"],
    )
    with connect(config) as conn:
        result = ExtractionRepository(conn).get_latest_result(document["id"])
        fields = ExtractionRepository(conn).get_fields(document["id"])
        review = ReviewRepository(conn).find_open_for_document(document["id"])
        files = DocumentRepository(conn).list_files(document["id"])
    assert result is not None
    assert result["provider"] == "liteparse_ollama"
    metadata = json_loads(result["metadata_json"])
    assert metadata["ocr_backend"] == (backend or "tesseract")
    assert metadata["ocr_enabled"] is True
    assert metadata["liteparse_version"] == distribution_version("liteparse")
    assert metadata.get("ocr_model_version") == ("1.0.0" if backend else None)
    assert all(field["confidence"] is None for field in fields)
    assert json_loads(result["data_json"], {})["entries"] == [{"quantity": 2.5}]
    if review_required:
        assert review is not None
        assert all(field["requires_review"] for field in fields)
        assert not any(file["file_type"] in {"export_json", "export_csv"} for file in files)
        _, completed = _complete_review(config, document["id"], {"reference": "REVIEWED"})
        assert completed["resume_triggered"] is True
    else:
        assert review is None
    with connect(config) as conn:
        files = DocumentRepository(conn).list_files(document["id"])
        runs = TaskRunRepository(conn).list_by_document(document["id"])
        final = DocumentRepository(conn).get(document["id"])
    artifact = next(file for file in files if file["file_type"] == "export_json")
    exported = json.loads(Path(artifact["file_path"]).read_text(encoding="utf-8"))
    assert exported == {"Reference": "REVIEWED" if review_required else "0007",
                        "Entries": [{"quantity": 2.5}]}
    csv_artifact = next(file for file in files if file["file_type"] == "export_csv")
    with Path(csv_artifact["file_path"]).open(encoding="utf-8-sig", newline="") as handle:
        assert list(csv.DictReader(handle)) == [
            {"Reference": "REVIEWED" if review_required else "0007", "item_Quantity": "2.5"},
        ]
    # Review resumes at storage. Rerunning extraction would risk losing corrections.
    assert calls == [backend or "tesseract"]
    assert final is not None
    assert final["status"] == "completed"
    assert all(run["pipeline_version_id"] == version["id"] for run in runs)
