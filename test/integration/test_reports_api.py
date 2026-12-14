from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

import modules.api_router as api_router
from modules.db.connection import connect
from modules.services.startup_migration_service import initialize_database
from modules.db.repositories import BatchRepository, DocumentRepository, ReviewRepository, TaskRunRepository
from modules.services.batch_service import BatchService
from modules.services.fan_in_service import FanInService
from test.helpers_sqlite import TempConfig


def _config(tmp_path: Path) -> TempConfig:
    config = TempConfig(
        tmp_path / "app.sqlite3",
        {"auth": {"roles_enabled": True}, "authentication": {"username": "admin"}},
    )
    initialize_database(config)
    return config


def _client(monkeypatch, config: TempConfig) -> TestClient:
    app = FastAPI()
    app.include_router(api_router.build_router())

    def fake_get_dependencies():
        return config, None, None, None, None

    monkeypatch.setattr(api_router, "get_dependencies", fake_get_dependencies)
    app.dependency_overrides[api_router.get_current_user] = lambda: "operator"
    return TestClient(app)


def _seed_report_data(config: TempConfig, tmp_path: Path) -> None:
    for filename in ("invoice-a.pdf", "invoice-b.pdf"):
        (tmp_path / filename).write_bytes(b"%PDF-1.4")

    with connect(config) as conn:
        created = BatchService(conn).create_ingestion_batch_with_documents(
            source="web",
            files=[
                {
                    "file_path": str(tmp_path / "invoice-a.pdf"),
                    "original_filename": "invoice-a.pdf",
                    "status": "processing",
                },
                {
                    "file_path": str(tmp_path / "invoice-b.pdf"),
                    "original_filename": "invoice-b.pdf",
                    "status": "processing",
                },
            ],
        )
        documents = created["documents"]
        docs = DocumentRepository(conn)
        docs.update_status(documents[0]["id"], "completed")
        docs.update_status(documents[1]["id"], "failed")
        BatchRepository(conn).recompute_counts(created["batch"]["id"])

        review = ReviewRepository(conn).create_review_item(
            batch_id=created["batch"]["id"],
            document_id=documents[0]["id"],
            queue_name="default",
            reason="low_confidence",
            scope="low_confidence_fields",
        )
        ReviewRepository(conn).complete(review["id"], assigned_to="operator")

        conn.execute(
            """
            INSERT INTO task_runs(
                id, batch_id, document_id, task_key, task_index, module_name, class_name,
                status, started_at, ended_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "task-run-1",
                created["batch"]["id"],
                documents[0]["id"],
                "extract",
                0,
                "standard_step.extraction.extract_pdf",
                "ExtractPdfTask",
                "completed",
                "2026-06-03T00:00:00+00:00",
                "2026-06-03T00:02:00+00:00",
            ),
        )
        conn.commit()


def test_reports_summary_uses_sqlite_state(monkeypatch, tmp_path: Path) -> None:
    config = _config(tmp_path)
    _seed_report_data(config, tmp_path)
    client = _client(monkeypatch, config)

    response = client.get("/api/reports/summary")

    assert response.status_code == 200
    payload: dict[str, Any] = response.json()
    assert payload["summary"]["total_batches"] == 1
    assert payload["summary"]["total_documents"] == 2
    assert payload["summary"]["documents_completed"] == 1
    assert payload["summary"]["documents_failed"] == 1
    assert payload["summary"]["documents_reviewed"] == 1
    assert payload["summary"]["average_processing_seconds"] == 120
    assert payload["summary"]["average_processing_display"] == "2.0m"
    assert payload["batch_sources"] == [{"source": "web", "count": 1}]
    assert {row["status"]: row["count"] for row in payload["document_statuses"]} == {
        "completed": 1,
        "failed": 1,
    }
    assert payload["review"]["total"] == 1
    batch = payload["recent_batches"][0]
    assert batch["total_documents"] == 2
    assert batch["original_filename"] == "2 files"
    assert batch["source_filename"] in {"invoice-a.pdf", "invoice-b.pdf"}
    assert batch["progress_percent"] == 100


def test_reports_match_processing_for_split_review_and_resume(monkeypatch, tmp_path: Path) -> None:
    config = _config(tmp_path)
    client = _client(monkeypatch, config)
    snapshot = {
        "version": 1,
        "steps": [
            {"key": key, "category": key, "position": index}
            for index, key in enumerate(("split", "extract", "review", "storage"))
        ],
    }
    with connect(config) as conn:
        created = BatchService(conn).create_ingestion_batch_with_documents(
            source="watch_folder", files=[{"file_path": str(tmp_path / "pair.pdf")}],
            metadata={"pipeline_snapshot": snapshot}, status="processing",
        )
        batch_id = created["batch"]["id"]
        root = created["documents"][0]["id"]
        docs = DocumentRepository(conn)
        runs = TaskRunRepository(conn)

        def start(document_id: str, key: str, index: int) -> str:
            return runs.create_started(
                batch_id=batch_id, document_id=document_id, task_key=key,
                task_index=index, module_name="testing", class_name="Task",
            )["id"]

        runs.mark_completed(start(root, "split", 0))
        for number, status in enumerate(("completed", "review_required")):
            child = docs.create_child(
                batch_id=batch_id, parent_document_id=root,
                file_path=str(tmp_path / f"part-{number}.pdf"), status=status,
            )
        child_id = child["id"]
        runs.mark_completed(start(child_id, "extract", 1))
        runs.mark_paused(start(child_id, "review", 2))
        fan_in = FanInService(conn)

        def check(status: str, expected: int) -> None:
            fan_in.recompute_batch(batch_id)
            report = client.get("/api/reports/summary").json()["recent_batches"][0]
            state = client.get(f"/api/batches/{batch_id}/processing-state").json()
            assert report["status"] == state["batch"]["status"] == status
            assert report["progress_percent"] == state["progress_percent"] == expected
            assert "task_runs_by_document" not in report

        check("review_required", 87)
        docs.update_status(child_id, "resuming")
        start(child_id, "storage", 3)
        check("processing", 92)
        docs.update_status(child_id, "failed")
        check("completed_with_errors", 100)
