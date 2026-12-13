from pathlib import Path
from unittest.mock import Mock

from modules.db.connection import connect, json_loads
from modules.services.startup_migration_service import initialize_database
from modules.db.repositories import AuditRepository, DocumentRepository
from modules.services.batch_service import BatchService
from modules.services.fan_in_service import FanInService
from test.helpers_sqlite import TempConfig


def _create_batch_with_children(tmp_path: Path, child_count: int = 2) -> tuple[TempConfig, dict, list[dict]]:
    config = TempConfig(tmp_path / "app.sqlite3")
    initialize_database(config)
    source_pdf = tmp_path / "bundle.pdf"
    source_pdf.write_bytes(b"%PDF-1.4")

    with connect(config) as conn:
        created = BatchService(conn).create_ingestion_batch(
            source="web",
            file_path=str(source_pdf),
            original_filename="bundle.pdf",
        )
        documents = DocumentRepository(conn)
        documents.update_status(created["document"]["id"], "split_completed")
        children = [
            documents.create_child(
                batch_id=created["batch"]["id"],
                parent_document_id=created["document"]["id"],
                file_path=str(tmp_path / f"child_{index}.pdf"),
                status="queued",
            )
            for index in range(child_count)
        ]
    return config, created, children


def test_queued_child_review_refreshes_root_and_batch_only_after_last_approval(tmp_path: Path) -> None:
    config, created, children = _create_batch_with_children(tmp_path)
    with connect(config) as conn:
        documents = DocumentRepository(conn)
        service = FanInService(conn)
        for child in children:
            documents.update_status(child["id"], "review_required")
        for child, expected in zip(children, ("review_required", "processing"), strict=True):
            documents.update_status(child["id"], "resuming")
            service.refresh_queued_review(child)
            root = documents.get(created["document"]["id"])
            batch = BatchService(conn).get_batch(created["batch"]["id"])
            assert root and root["status"] == expected
            assert batch and batch["status"] == expected
            saved_child = documents.get(child["id"])
            assert saved_child and saved_child["status"] == "resuming"


def test_fan_in_completes_root_and_batch_after_all_leaves_complete(tmp_path):
    config, created, children = _create_batch_with_children(tmp_path)

    with connect(config) as conn:
        service = FanInService(conn)
        first = service.finalize_leaf(
            {
                "id": children[0]["id"],
                "document_id": children[0]["id"],
                "batch_id": created["batch"]["id"],
            }
        )
        documents = DocumentRepository(conn)
        root_after_first = documents.get(created["document"]["id"])
        batch_after_first = BatchService(conn).get_batch(created["batch"]["id"])

        second = service.finalize_leaf(
            {
                "id": children[1]["id"],
                "document_id": children[1]["id"],
                "batch_id": created["batch"]["id"],
            }
        )
        root_after_second = documents.get(created["document"]["id"])
        batch_after_second = BatchService(conn).get_batch(created["batch"]["id"])

    assert first and first.root_status == "processing"
    assert root_after_first and root_after_first["status"] == "processing"
    assert batch_after_first and batch_after_first["status"] == "processing"
    assert batch_after_first["total_documents"] == 2
    assert batch_after_first["completed_documents"] == 1

    assert second and second.root_status == "completed"
    assert root_after_second and root_after_second["status"] == "completed"
    assert batch_after_second and batch_after_second["status"] == "completed"
    assert batch_after_second["total_documents"] == 2
    assert batch_after_second["completed_documents"] == 2
    assert batch_after_second["failed_documents"] == 0


def test_fan_in_marks_aggregate_completed_with_errors_for_failed_leaf(tmp_path):
    config, created, children = _create_batch_with_children(tmp_path)

    with connect(config) as conn:
        service = FanInService(conn)
        service.finalize_leaf(
            {
                "id": children[0]["id"],
                "document_id": children[0]["id"],
                "batch_id": created["batch"]["id"],
            }
        )
        result = service.finalize_leaf(
            {
                "id": children[1]["id"],
                "document_id": children[1]["id"],
                "batch_id": created["batch"]["id"],
                "error": "export failed",
            }
        )
        documents = DocumentRepository(conn)
        root = documents.get(created["document"]["id"])
        failed_child = documents.get(children[1]["id"])
        batch = BatchService(conn).get_batch(created["batch"]["id"])

    assert result and result.root_status == "completed_with_errors"
    assert root and root["status"] == "completed_with_errors"
    assert failed_child and failed_child["status"] == "failed"
    assert batch and batch["status"] == "completed_with_errors"
    assert batch["total_documents"] == 2
    assert batch["completed_documents"] == 1
    assert batch["failed_documents"] == 1


def test_fan_in_preserves_review_required_leaf_as_non_terminal(tmp_path):
    config, created, children = _create_batch_with_children(tmp_path)

    with connect(config) as conn:
        documents = DocumentRepository(conn)
        documents.update_status(children[0]["id"], "review_required")
        result = FanInService(conn).finalize_leaf(
            {
                "id": children[0]["id"],
                "document_id": children[0]["id"],
                "batch_id": created["batch"]["id"],
                "pipeline_state": "paused",
            }
        )
        root = documents.get(created["document"]["id"])
        child = documents.get(children[0]["id"])
        batch = BatchService(conn).get_batch(created["batch"]["id"])

    assert result and result.root_status == "review_required"
    assert child and child["status"] == "review_required"
    assert root and root["status"] == "review_required"
    assert batch and batch["status"] == "review_required"
    assert batch["completed_documents"] == 0


def test_fan_in_recomputes_mixed_complete_failed_and_review_leaf_states(tmp_path):
    config, created, children = _create_batch_with_children(
        tmp_path,
        child_count=3,
    )

    with connect(config) as conn:
        documents = DocumentRepository(conn)
        service = FanInService(conn)
        service.finalize_leaf(
            {
                "document_id": children[0]["id"],
                "batch_id": created["batch"]["id"],
            }
        )
        service.finalize_leaf(
            {
                "document_id": children[1]["id"],
                "batch_id": created["batch"]["id"],
                "error": "synthetic failure",
            }
        )
        documents.update_status(children[2]["id"], "review_required")
        paused = service.finalize_leaf(
            {
                "document_id": children[2]["id"],
                "batch_id": created["batch"]["id"],
                "pipeline_state": "paused",
            }
        )
        root_while_paused = documents.get(created["document"]["id"])
        batch_while_paused = BatchService(conn).get_batch(created["batch"]["id"])

        documents.update_status(children[2]["id"], "review_completed")
        resumed = service.finalize_leaf(
            {
                "document_id": children[2]["id"],
                "batch_id": created["batch"]["id"],
            }
        )
        root_after_resume = documents.get(created["document"]["id"])
        batch_after_resume = BatchService(conn).get_batch(created["batch"]["id"])

    assert paused and paused.root_status == "review_required"
    assert root_while_paused and root_while_paused["status"] == "review_required"
    assert batch_while_paused and batch_while_paused["status"] == "review_required"
    assert resumed and resumed.root_status == "completed_with_errors"
    assert root_after_resume and root_after_resume["status"] == "completed_with_errors"
    assert batch_after_resume and batch_after_resume["status"] == "completed_with_errors"
    assert batch_after_resume["completed_documents"] == 2
    assert batch_after_resume["failed_documents"] == 1


def test_fan_in_handles_unsplit_root_as_leaf(tmp_path):
    config = TempConfig(tmp_path / "app.sqlite3")
    initialize_database(config)
    pdf_path = tmp_path / "invoice.pdf"
    pdf_path.write_bytes(b"%PDF-1.4")
    with connect(config) as conn:
        created = BatchService(conn).create_ingestion_batch(
            source="web",
            file_path=str(pdf_path),
            original_filename="invoice.pdf",
        )
        result = FanInService(conn).finalize_leaf(
            {
                "id": created["document"]["id"],
                "document_id": created["document"]["id"],
                "batch_id": created["batch"]["id"],
            }
        )
        document = DocumentRepository(conn).get(created["document"]["id"])
        batch = BatchService(conn).get_batch(created["batch"]["id"])

    assert result and result.root_document_id == created["document"]["id"]
    assert result.total_leaves == 1
    assert document and document["status"] == "completed"
    assert batch and batch["status"] == "completed"
    assert batch["total_documents"] == 1


def test_fan_in_marks_unsplit_failed_root_failed(tmp_path):
    config = TempConfig(tmp_path / "app.sqlite3")
    initialize_database(config)
    pdf_path = tmp_path / "invoice.pdf"
    pdf_path.write_bytes(b"%PDF-1.4")
    with connect(config) as conn:
        created = BatchService(conn).create_ingestion_batch(
            source="web",
            file_path=str(pdf_path),
            original_filename="invoice.pdf",
        )
        result = FanInService(conn).finalize_leaf(
            {
                "id": created["document"]["id"],
                "document_id": created["document"]["id"],
                "batch_id": created["batch"]["id"],
                "error": "split failed",
            }
        )
        document = DocumentRepository(conn).get(created["document"]["id"])
        batch = BatchService(conn).get_batch(created["batch"]["id"])

    assert result and result.root_status == "failed"
    assert result.failed_leaves == 1
    assert document and document["status"] == "failed"
    assert batch and batch["status"] == "failed"
    assert batch["failed_documents"] == 1


def test_fan_in_audit_event_is_idempotent(tmp_path):
    config, created, children = _create_batch_with_children(tmp_path, child_count=1)

    with connect(config) as conn:
        service = FanInService(conn)
        context = {
            "id": children[0]["id"],
            "document_id": children[0]["id"],
            "batch_id": created["batch"]["id"],
        }
        service.finalize_leaf(context)
        service.finalize_leaf(context)
        audit_events = [
            event for event in AuditRepository(conn).list_for_document(created["document"]["id"])
            if event["event_type"] == "fan_in_completed"
        ]

    assert len(audit_events) == 1
    event_payload = json_loads(audit_events[0]["event_json"], {})
    assert event_payload["total_leaves"] == 1
    assert event_payload["completed_leaves"] == 1


def test_fan_in_defensive_context_and_metadata_paths():
    service = FanInService.__new__(FanInService)
    service.conn = Mock()
    service.documents = Mock()
    assert service.finalize_leaf({"pipeline_state": "fan_out"}) is None
    assert service.finalize_leaf({}) is None

    service._get_document = Mock(return_value=None)
    assert service.finalize_leaf({"document_id": "missing"}) is None
    service._get_document.return_value = {"id": "parent", "batch_id": "batch"}
    service._has_children = Mock(return_value=True)
    assert service.finalize_leaf({"document_id": "parent"}) is None

    service._has_children.return_value = False
    service._root_document = Mock(return_value=None)
    service._leaf_descendants = Mock(return_value=[])
    service._batch_leaves = Mock(return_value=[])
    service._update_document_status = Mock()
    service._update_batch_counts = Mock()
    service._append_fan_in_completed_once = Mock()
    result = service.finalize_leaf({"document_id": "parent"})
    assert result is not None and result.root_status == "completed"
    assert result.batch_status == "pending"

    service._root_document = FanInService._root_document.__get__(service, FanInService)
    cycle = {"id": "a", "parent_document_id": "x"}
    service._get_document = Mock(side_effect=[{"id": "x", "parent_document_id": "x"}])
    assert service._root_document(cycle)["id"] == "x"
    service._get_document = Mock(return_value=None)
    assert service._root_document(cycle)["id"] == "a"
    assert service._summarize_leaves([])["status"] == "pending"

    service._update_failure_metadata("doc", {})
    service._get_document.return_value = {"metadata_json": "[]"}
    service._update_failure_metadata("doc", {"error": "boom"})

    service._get_document.return_value = None
    service._update_failure_metadata("missing", {"error": "boom"})
# pyright: reportOptionalSubscript=false
