from pathlib import Path

import pytest

from pypdf import PdfReader, PdfWriter

from modules.db.connection import connect, json_loads
from modules.services.startup_migration_service import initialize_database
from modules.db.repositories import DocumentRepository
from modules.services.batch_service import BatchService
from modules.services.fan_in_service import FanInService
from standard_step.housekeeping.cleanup_task import CleanupTask
from standard_step.split.llamacloud_split import LlamaCloudSplitTask, create_split_pdf
from standard_step.split.llamacloud_split_adapter import SplitResult, SplitSegment
from test.helpers_sqlite import TempConfig
from test.services.test_ingestion_assignment_service import publish_pipeline


def _write_pdf(path: Path, page_count: int) -> None:
    writer = PdfWriter()
    for _ in range(page_count):
        writer.add_blank_page(width=72, height=72)
    with path.open("wb") as file_obj:
        writer.write(file_obj)


class FakeSplitAdapter:
    def __init__(self):
        self.calls = 0

    def split_pdf(self, file_path, categories):
        self.calls += 1
        return SplitResult(
            provider_job_id="spl-1",
            status="completed",
            segments=[
                SplitSegment(
                    category="invoice",
                    confidence="high",
                    pages=[1, 2],
                    page_start=1,
                    page_end=2,
                    metadata={"raw_segment": {"pages": [1, 2]}},
                ),
                SplitSegment(
                    category="delivery_order",
                    confidence="medium",
                    pages=[3, 4],
                    page_start=3,
                    page_end=4,
                    metadata={"raw_segment": {"pages": [3, 4]}},
                ),
            ],
            raw_response={"id": "spl-1"},
        )


class LowConfidenceSplitAdapter:
    def split_pdf(self, file_path, categories):
        return SplitResult(
            provider_job_id="spl-low",
            status="completed",
            segments=[
                SplitSegment(
                    category="invoice",
                    confidence="low",
                    pages=[1],
                    page_start=1,
                    page_end=1,
                    metadata={"raw_segment": {"pages": [1]}},
                ),
            ],
            raw_response={"id": "spl-low"},
        )


class UnknownCategorySplitAdapter:
    def split_pdf(self, file_path, categories):
        return SplitResult(
            provider_job_id="spl-other",
            status="completed",
            segments=[
                SplitSegment(
                    category="other",
                    confidence="high",
                    pages=[1],
                    page_start=1,
                    page_end=1,
                    metadata={"raw_segment": {"pages": [1]}},
                ),
            ],
            raw_response={"id": "spl-other"},
        )


def test_create_split_pdf_copies_requested_pages(tmp_path):
    source = tmp_path / "source.pdf"
    output = tmp_path / "child.pdf"
    _write_pdf(source, 4)

    create_split_pdf(str(source), str(output), [2, 4])

    assert output.exists()
    assert len(PdfReader(str(output)).pages) == 2


@pytest.mark.parametrize(("invoice_pages", "delivery_pages"), [
    ([1, 2], [3, 4]),
    ([4, 1, 2], [3]),
])
def test_llamacloud_split_task_creates_children_and_artifacts(
    tmp_path: Path, invoice_pages: list[int], delivery_pages: list[int],
) -> None:
    source = tmp_path / "bundle.pdf"
    split_dir = tmp_path / "split"
    writer = PdfWriter()
    for page_number in range(1, 5):
        writer.add_blank_page(width=100 + page_number, height=72)
    with source.open("wb") as stream:
        writer.write(stream)

    class Adapter:
        def split_pdf(self, file_path: str, categories: list[dict[str, str]]) -> SplitResult:
            return SplitResult("synthetic-job", "completed", [
                SplitSegment("invoice", "high", invoice_pages, min(invoice_pages), max(invoice_pages), {}),
                SplitSegment("delivery_order", "medium", delivery_pages, min(delivery_pages), max(delivery_pages), {}),
            ], {})
    config = TempConfig(
        tmp_path / "app.sqlite3",
        {"pipeline_secrets": {"test-api": "runtime-secret"}},
    )
    initialize_database(config)
    with connect(config) as conn:
        template, version = publish_pipeline(conn, key="split-test")
        created = BatchService(conn).create_ingestion_batch(
            source="web",
            file_path=str(source),
            original_filename="bundle.pdf",
            pipeline_template_id=template["id"],
            pipeline_version_id=version["id"],
            pipeline_assignment_source="upload",
        )

    task = LlamaCloudSplitTask(
        config_manager=config,
        enabled=True,
        adapter=Adapter(),
        categories=[{"name": "invoice"}, {"name": "delivery_order"}],
        split_dir=str(split_dir),
    )
    context = {
        "id": created["document"]["id"],
        "batch_id": created["batch"]["id"],
        "document_id": created["document"]["id"],
        "file_path": str(source),
        "original_filename": "bundle.pdf",
        "source": "web",
        "current_task_key": "split_documents",
        "current_task_index": 0,
    }

    result = task.run(context)

    assert result["pipeline_state"] == "fan_out"
    assert result["fan_out_start_task_index"] == 1
    assert len(result["split_children"]) == 2

    with connect(config) as conn:
        documents = DocumentRepository(conn)
        parent = documents.get(created["document"]["id"])
        children = documents.list_children(created["document"]["id"])
        children.sort(key=lambda child: child["page_start"])
        parent_files = documents.list_files(created["document"]["id"])
        child_files = [documents.list_files(child["id"])[0] for child in children]

    assert parent is not None
    assert parent["status"] == "split_completed"
    assert any(file_record["file_type"] == "source_original" for file_record in parent_files)
    expected_pages = [invoice_pages, delivery_pages]
    assert [child["page_start"] for child in children] == [min(pages) for pages in expected_pages]
    assert [child["page_end"] for child in children] == [max(pages) for pages in expected_pages]
    assert [child["split_category"] for child in children] == ["invoice", "delivery_order"]
    assert all(child["pipeline_template_id"] == template["id"] for child in children)
    assert all(child["pipeline_version_id"] == version["id"] for child in children)
    assert all(file_record["file_type"] == "split_pdf" for file_record in child_files)
    assert all(Path(file_record["file_path"]).exists() for file_record in child_files)
    for child, artifact, pages in zip(children, child_files, expected_pages, strict=True):
        path = Path(artifact["file_path"])
        assert str(path.resolve()) == artifact["file_path"] == child["file_path"]
        assert [int(page.mediabox.width) for page in PdfReader(path).pages] == [
            100 + number for number in pages
        ]
        assert json_loads(artifact["metadata_json"])["split_pages"] == pages
        assert json_loads(child["metadata_json"])["split_pages"] == pages

    child_metadata = json_loads(children[0]["metadata_json"], {})
    assert child_metadata["root_document_id"] == created["document"]["id"]
    assert child_metadata["task_key"] == "split_documents"
    assert child_metadata["source_original_filename"] == "bundle.pdf"
    assert all(
        json_loads(file_record["metadata_json"], {}).get("task_key") == "split_documents"
        for file_record in child_files
    )


def test_llamacloud_split_task_retry_reuses_existing_assigned_children(tmp_path):
    source = tmp_path / "bundle.pdf"
    split_dir = tmp_path / "split"
    _write_pdf(source, 4)
    config = TempConfig(
        tmp_path / "app.sqlite3",
        {"pipeline_secrets": {"test-api": "runtime-secret"}},
    )
    initialize_database(config)
    with connect(config) as conn:
        template, version = publish_pipeline(conn, key="split-retry")
        created = BatchService(conn).create_ingestion_batch(
            source="web",
            file_path=str(source),
            original_filename="bundle.pdf",
            pipeline_template_id=template["id"],
            pipeline_version_id=version["id"],
            pipeline_assignment_source="upload",
        )

    adapter = FakeSplitAdapter()
    task = LlamaCloudSplitTask(
        config_manager=config,
        enabled=True,
        adapter=adapter,
        categories=[{"name": "invoice"}, {"name": "delivery_order"}],
        split_dir=str(split_dir),
    )
    context = {
        "id": created["document"]["id"],
        "batch_id": created["batch"]["id"],
        "document_id": created["document"]["id"],
        "file_path": str(source),
        "original_filename": "bundle.pdf",
        "source": "web",
        "current_task_key": "split_documents",
        "current_task_index": 0,
    }

    first = task.run(dict(context))
    retried = task.run(dict(context))

    assert adapter.calls == 1
    assert retried["split_children"] == first["split_children"]
    assert retried["data"]["split_result"]["reused"] is True
    with connect(config) as conn:
        children = DocumentRepository(conn).list_children(
            created["document"]["id"]
        )
        child_files = [
            DocumentRepository(conn).list_files(child["id"]) for child in children
        ]
    assert len(children) == 2
    assert all(child["pipeline_template_id"] == template["id"] for child in children)
    assert all(child["pipeline_version_id"] == version["id"] for child in children)
    assert all(len(files) == 1 and files[0]["file_type"] == "split_pdf" for files in child_files)


def test_llamacloud_split_task_fails_on_low_confidence_without_children(tmp_path):
    source = tmp_path / "bundle.pdf"
    split_dir = tmp_path / "split"
    _write_pdf(source, 1)
    config = TempConfig(tmp_path / "app.sqlite3")
    initialize_database(config)
    with connect(config) as conn:
        created = BatchService(conn).create_ingestion_batch(
            source="web",
            file_path=str(source),
            original_filename="bundle.pdf",
        )

    task = LlamaCloudSplitTask(
        config_manager=config,
        enabled=True,
        adapter=LowConfidenceSplitAdapter(),
        categories=[{"name": "invoice"}],
        split_dir=str(split_dir),
    )
    context = {
        "id": created["document"]["id"],
        "batch_id": created["batch"]["id"],
        "document_id": created["document"]["id"],
        "file_path": str(source),
        "original_filename": "bundle.pdf",
        "current_task_index": 0,
    }

    result = task.run(context)

    assert "low" in result["error"]
    assert result["fatal_failure"]["failure_type"] == "split_policy_failed"
    assert result["fatal_failure"]["provider_job_id"] == "spl-low"
    with connect(config) as conn:
        assert DocumentRepository(conn).list_children(created["document"]["id"]) == []


def test_llamacloud_split_task_fails_on_unknown_category_without_children(tmp_path):
    source = tmp_path / "bundle.pdf"
    split_dir = tmp_path / "split"
    _write_pdf(source, 1)
    config = TempConfig(tmp_path / "app.sqlite3")
    initialize_database(config)
    with connect(config) as conn:
        created = BatchService(conn).create_ingestion_batch(
            source="web",
            file_path=str(source),
            original_filename="bundle.pdf",
        )

    task = LlamaCloudSplitTask(
        config_manager=config,
        enabled=True,
        adapter=UnknownCategorySplitAdapter(),
        categories=[{"name": "invoice"}],
        split_dir=str(split_dir),
    )
    context = {
        "id": created["document"]["id"],
        "batch_id": created["batch"]["id"],
        "document_id": created["document"]["id"],
        "file_path": str(source),
        "original_filename": "bundle.pdf",
        "current_task_index": 0,
    }

    result = task.run(context)

    assert "category 'other'" in result["error"]
    assert result["fatal_failure"]["segments"][0]["category"] == "other"
    with connect(config) as conn:
        assert DocumentRepository(conn).list_children(created["document"]["id"]) == []


def test_llamacloud_split_task_rolls_back_partial_children(tmp_path, monkeypatch):
    source = tmp_path / "bundle.pdf"
    split_dir = tmp_path / "split"
    _write_pdf(source, 4)
    config = TempConfig(tmp_path / "app.sqlite3")
    initialize_database(config)
    with connect(config) as conn:
        created = BatchService(conn).create_ingestion_batch(
            source="web",
            file_path=str(source),
            original_filename="bundle.pdf",
        )

    calls = 0

    def fail_second_child(source_path, output_path, pages):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("simulated split write failure")
        create_split_pdf(source_path, output_path, pages)

    monkeypatch.setattr("standard_step.split.llamacloud_split.create_split_pdf", fail_second_child)
    task = LlamaCloudSplitTask(
        config_manager=config,
        enabled=True,
        adapter=FakeSplitAdapter(),
        categories=[{"name": "invoice"}, {"name": "delivery_order"}],
        split_dir=str(split_dir),
    )
    context = {
        "id": created["document"]["id"],
        "batch_id": created["batch"]["id"],
        "document_id": created["document"]["id"],
        "file_path": str(source),
        "original_filename": "bundle.pdf",
        "current_task_key": "split_documents",
        "current_task_index": 0,
    }

    result = task.run(context)

    assert result["error_step"] == "split_documents"
    with connect(config) as conn:
        documents = DocumentRepository(conn)
        assert documents.list_children(created["document"]["id"]) == []
        finalized = FanInService(conn).finalize_leaf(result)
        parent = documents.get(created["document"]["id"])

    assert finalized is not None
    assert parent is not None and parent["status"] == "failed"
    assert not list(split_dir.glob("*.pdf"))


def test_cleanup_preserves_registered_split_pdf(tmp_path):
    split_pdf = tmp_path / "split.pdf"
    _write_pdf(split_pdf, 1)
    config = TempConfig(tmp_path / "app.sqlite3")
    initialize_database(config)
    with connect(config) as conn:
        created = BatchService(conn).create_ingestion_batch(
            source="web",
            file_path=str(tmp_path / "source.pdf"),
            original_filename="source.pdf",
        )
        documents = DocumentRepository(conn)
        child = documents.create_child(
            batch_id=created["batch"]["id"],
            parent_document_id=created["document"]["id"],
            file_path=str(split_pdf),
        )
        documents.add_file(
            document_id=child["id"],
            file_type="split_pdf",
            file_path=str(split_pdf),
        )

    cleanup = CleanupTask(config_manager=config, processing_dir=tmp_path)
    cleanup.run({"document_id": child["id"], "file_path": str(split_pdf), "id": child["id"]})

    assert split_pdf.exists()


@pytest.mark.parametrize("pages,child_count", [([1], 0), ([1, 2, 3], 0), ([1, 3], 1), ([3, 2, 1], 1), ([1, 2, 2, 3], 1)])
def test_single_document_continuation_requires_exact_source_pages(tmp_path: Path, pages: list[int], child_count: int) -> None:
    count = 1 if pages == [1] else 3
    source = tmp_path / "invoice.pdf"
    _write_pdf(source, count)
    config = TempConfig(tmp_path / "app.sqlite3")
    initialize_database(config)
    with connect(config) as conn:
        template, version = publish_pipeline(conn, key="single-test")
        created = BatchService(conn).create_ingestion_batch(
            source="web", file_path=str(source), original_filename=source.name,
            pipeline_template_id=template["id"], pipeline_version_id=version["id"],
            pipeline_assignment_source="upload",
        )

    class Adapter:
        calls = 0

        def split_pdf(self, file_path: str, categories: list[dict[str, object]]) -> SplitResult:
            self.calls += 1
            return SplitResult("single-job", "completed", [
                SplitSegment("invoice", "high", pages, min(pages), max(pages), {})
            ], {})

    adapter = Adapter()
    task = LlamaCloudSplitTask(config, enabled=True, adapter=adapter,
                              categories=[{"name": "invoice"}], split_dir=str(tmp_path / "split"))
    context = {"id": created["document"]["id"], "document_id": created["document"]["id"],
               "batch_id": created["batch"]["id"], "file_path": str(source),
               "original_filename": source.name, "current_task_key": "split", "current_task_index": 0,
               "metadata": {"inherited_context": {"region": "test"}}, "continued_failures": []}
    result = task.run(context.copy())
    assert "error" not in result or not result["error"]
    with connect(config) as conn:
        documents = DocumentRepository(conn)
        root = documents.get(context["document_id"])
        children = documents.list_children(context["document_id"])
        files = documents.list_files(context["document_id"])
    assert len(children) == child_count
    if child_count:
        assert result["pipeline_state"] == "fan_out"
        assert len(PdfReader(children[0]["file_path"]).pages) == len(pages)
        return
    assert result.get("pipeline_state") != "fan_out"
    assert "split_children" not in result
    assert "fan_out_start_task_index" not in result
    assert result["document_id"] == context["document_id"]
    assert result["file_path"] == str(source)
    assert root is not None
    assert result["split_category"] == root["document_type"] == "invoice"
    assert result["split_confidence"] == root["split_confidence"] == "high"
    assert result["split_pages"] == pages
    assert root["status"] != "split_completed"
    assert root["pipeline_version_id"] == version["id"]
    assert result["metadata"]["inherited_context"] == {"region": "test"}
    assert result["continued_failures"] == []
    assert [record["file_type"] for record in files] == ["source_original"]
    assert not list((tmp_path / "split").glob("*.pdf"))
    retried = task.run(context.copy())
    assert retried["data"]["split_result"]["reused"] is True
    assert adapter.calls == 1
    with connect(config) as conn:
        assert conn.execute("SELECT COUNT(*) FROM audit_events WHERE event_type = 'split_not_needed'").fetchone()[0] == 1
    other_context = context.copy()
    other_context["current_task_key"] = "second_split"
    task.run(other_context)
    assert adapter.calls == 2
    assert task.run(context.copy())["data"]["split_result"]["reused"] is True
    assert adapter.calls == 2
    from standard_step.archiver.archive_pdf import ArchivePdfTask

    archive_dir = tmp_path / "archive"
    archive_dir.mkdir()
    archive_context = {**result, "current_task_key": "archive"}
    archived = ArchivePdfTask(config, archive_dir=str(archive_dir)).run(archive_context)
    assert not archived.get("error")
    CleanupTask(config, processing_dir=str(tmp_path)).run(archived)
    assert source.is_file()
    with connect(config) as conn:
        registered = DocumentRepository(conn).list_files(context["document_id"])
    archived_files = [record for record in registered if record["file_type"] == "source_archive"]
    assert len(archived_files) == 1
    assert len(PdfReader(archived_files[0]["file_path"]).pages) == count
    # Changing source bytes invalidates the saved provider decision.
    _write_pdf(source, count + 1)
    task.run(context.copy())
    assert adapter.calls == 3
