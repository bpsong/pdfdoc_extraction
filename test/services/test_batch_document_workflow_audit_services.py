from pathlib import Path

import pytest

from modules.db.connection import connect, json_loads
from modules.services.startup_migration_service import initialize_database
from modules.services.audit_service import AuditService
from modules.services.batch_service import BatchService
from modules.db.repositories import DocumentRepository, ExtractionRepository, ReviewRepository, TaskRunRepository
from modules.services.workflow_state_service import WorkflowStateService
from test.helpers_sqlite import TempConfig


def test_services_coordinate_core_business_operations(tmp_path):
    pdf_path = tmp_path / "invoice.pdf"
    pdf_path.write_bytes(b"%PDF-1.4")
    config = TempConfig(tmp_path / "app.sqlite3")
    initialize_database(config)

    with connect(config) as conn:
        batch_service = BatchService(conn)
        documents = DocumentRepository(conn)
        workflow_service = WorkflowStateService(conn, pipeline=["extract", "review_gate", "store"])
        audit_service = AuditService(conn)

        created = batch_service.create_ingestion_batch(
            source="watch_folder",
            file_path=str(pdf_path),
            original_filename="invoice.pdf",
            metadata={"source_path": str(pdf_path)},
        )
        batch = created["batch"]
        document = created["document"]

        child = documents.create_child(
            batch_id=batch["id"],
            parent_document_id=document["id"],
            file_path=str((tmp_path / "child.pdf").resolve()),
            page_start=1,
            page_end=1,
        )
        task_run = workflow_service.start_task(
            batch_id=batch["id"],
            document_id=document["id"],
            task_key="extract",
            task_index=0,
            module_name="module",
            class_name="Task",
            input_data={"id": document["id"]},
        )
        workflow_service.complete_task(task_run["id"], {"status": "ok"})
        workflow_service.pause_document(document["id"])
        audit = audit_service.append_event(
            event_type="document_paused",
            batch_id=batch["id"],
            document_id=document["id"],
            metadata={"reason": "review_required"},
        )

        details = {
            "document": documents.get(document["id"]),
            "files": documents.list_files(document["id"]),
            "task_runs": TaskRunRepository(conn).list_by_document(document["id"]),
            "status_history": workflow_service.status_history(document["id"]),
            "latest_extraction": ExtractionRepository(conn).get_latest_result(document["id"]),
            "fields": ExtractionRepository(conn).get_fields(document["id"]),
            "review_items": ReviewRepository(conn).list_queue(),
        }
        refreshed_batch = batch_service.recompute(batch["id"])
        is_paused = workflow_service.is_paused(document["id"])
        next_task = workflow_service.next_task_after_current(document["id"])
        document_audit = audit_service.list_for_document(document["id"])

    assert child["parent_document_id"] == document["id"]
    assert is_paused is True
    assert next_task == (1, "review_gate")
    assert details and details["task_runs"][0]["status"] == "completed"
    assert refreshed_batch and refreshed_batch["total_documents"] == 2
    assert any(event["id"] == audit["id"] for event in document_audit)
    assert any(event["event_type"] == "document.status_changed" for event in document_audit)


def test_paused_task_and_repeated_status_are_persisted_once(tmp_path: Path) -> None:
    config = TempConfig(tmp_path / "app.sqlite3")
    initialize_database(config)
    with connect(config) as conn:
        item = BatchService(conn).create_ingestion_batch(
            source="test", file_path=str(tmp_path / "invoice.pdf"), original_filename="invoice.pdf",
        )
        document_id = item["document"]["id"]
        state = WorkflowStateService(conn)
        run = state.start_task(
            batch_id=item["batch"]["id"], document_id=document_id,
            task_key="review", task_index=0, module_name="standard_step.review.review_gate",
            class_name="ReviewGateTask",
        )
        state.pause_task(run["id"], {"review_required": True})
        original = state.transition_document(document_id, "review_required", reason="review")
        repeated = state.transition_document(document_id, "review_required", reason="duplicate")
        assert repeated == original

    with connect(config) as conn:
        state = WorkflowStateService(conn)
        saved = state.task_runs.get(run["id"])
        assert saved is not None and saved["status"] == "paused"
        assert json_loads(saved["output_json"]) == {"review_required": True}
        assert len(state.status_history(document_id)) == 1


def test_internal_task_version_mismatch_leaves_document_without_new_run(tmp_path: Path) -> None:
    config = TempConfig(tmp_path / "app.sqlite3")
    initialize_database(config)
    with connect(config) as conn:
        item = BatchService(conn).create_ingestion_batch(
            source="test", file_path=str(tmp_path / "invoice.pdf"), original_filename="invoice.pdf",
        )
        document = item["document"]
        state = WorkflowStateService(conn, pipeline_version_id="unassigned-version")
        with pytest.raises(ValueError, match="does not match document assignment"):
            state.start_internal_task(
                batch_id=item["batch"]["id"], document_id=document["id"],
                task_key="cleanup_task", task_index=1,
                module_name="standard_step.housekeeping.cleanup_task", class_name="CleanupTask",
            )

        assert state.task_runs.list_by_document(document["id"]) == []
        assert state.documents.get(document["id"]) == document
