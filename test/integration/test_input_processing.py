import io
import os
from typing import Any, cast

import pytest

from modules.file_processor import FileProcessor
from modules.workflow_manager import WorkflowManager


class DummyConfig:
    """Provide the flat configuration values used by FileProcessor tests."""

    def __init__(self, values: dict[str, Any]) -> None:
        self._values = values

    def get(self, key: str, default: Any = None) -> Any:
        return self._values.get(key, default)


class DummyWorkflowManager:
    def __init__(self):
        self.calls = []

    def trigger_workflow_for_file(self, *, file_path: str, unique_id: str, original_filename: str, source: str) -> Any:
        self.calls.append({
            "file_path": file_path,
            "unique_id": unique_id,
            "original_filename": original_filename,
            "source": source,
        })
        return None


class FakeUploadFile:
    """
    Minimal FastAPI-like UploadFile double: exposes .filename and .file with read().
    """
    def __init__(self, filename: str, content: bytes):
        self.filename = filename
        self.file = io.BytesIO(content)


@pytest.fixture
def tmp_dirs(tmp_path):
    upload_dir = tmp_path / "web_upload"
    processing_dir = tmp_path / "processing"
    upload_dir.mkdir()
    processing_dir.mkdir()
    return str(upload_dir), str(processing_dir)


@pytest.fixture
def config():
    def _cfg(upload_dir, processing_dir, validate_header=True):
        return DummyConfig({
            "web.upload_dir": upload_dir,
            "watch_folder.processing_dir": processing_dir,
            "watch_folder.validate_pdf_header": validate_header,
        })
    return _cfg


# --------------------------
# Input Handler Tests
# --------------------------

def test_process_web_upload_success_pdf_header_valid(monkeypatch, tmp_dirs, config):
    upload_dir, processing_dir = tmp_dirs

    # Prepare config to validate header
    cfg = config(upload_dir, processing_dir, validate_header=True)

    # Prepare FileProcessor with a no-op retry function and dummy workflow
    wf = DummyWorkflowManager()

    fp = FileProcessor(config_manager=cfg, retry_operation_func=lambda f, *a, **k: f(*a, **k), workflow_manager=cast(WorkflowManager, wf))
    # Isolate file validation/moving from the assigned-ingestion boundary.
    # Real SQLite assignment and worker execution are tested in test_sqlite_ingestion.
    monkeypatch.setattr(fp, "process_file", lambda **kwargs: wf.trigger_workflow_for_file(
        file_path=kwargs["filepath"], unique_id=kwargs["unique_id"],
        original_filename=kwargs["original_filename"], source=kwargs["source"],
    ))

    # Create a valid PDF header
    content = b"%PDF-1.4\n%..."  # starts with %PDF-
    upload = FakeUploadFile("source.pdf", content)

    unique_id = fp.process_web_upload(upload_file=upload, source="web")

    # Verify file moved into processing with UUID.pdf
    files = os.listdir(processing_dir)
    assert len(files) == 1
    assert files[0].endswith(".pdf")
    moved_path = os.path.join(processing_dir, files[0])

    # Check workflow triggered with source=web
    assert len(wf.calls) == 1
    call = wf.calls[0]
    assert call["unique_id"] == unique_id
    assert call["original_filename"] == "source.pdf"
    assert call["source"] == "web"
    assert call["file_path"] == moved_path

    # Verify content persisted (starts with %PDF-)
    with open(moved_path, "rb") as f:
        assert f.read(5) == b"%PDF-"


def test_process_web_upload_invalid_header_removes_temp_and_raises(monkeypatch, tmp_dirs, config):
    upload_dir, processing_dir = tmp_dirs
    cfg = config(upload_dir, processing_dir, validate_header=True)

    wf = DummyWorkflowManager()

    fp = FileProcessor(config_manager=cfg, retry_operation_func=lambda f, *a, **k: f(*a, **k), workflow_manager=cast(WorkflowManager, wf))
    # Isolate file validation/moving from the assigned-ingestion boundary.
    # Real SQLite assignment and worker execution are tested in test_sqlite_ingestion.
    monkeypatch.setattr(fp, "process_file", lambda **kwargs: wf.trigger_workflow_for_file(
        file_path=kwargs["filepath"], unique_id=kwargs["unique_id"],
        original_filename=kwargs["original_filename"], source=kwargs["source"],
    ))

    # Not a valid PDF header
    bad_content = b"NOTPDF"
    upload = FakeUploadFile("bad.pdf", bad_content)

    with pytest.raises(ValueError) as ei:
        fp.process_web_upload(upload_file=upload, source="web")
    assert "Invalid PDF header" in str(ei.value)

    # Ensure no file lingered in processing
    assert os.listdir(processing_dir) == []

    # Ensure no workflow call
    assert wf.calls == []

    # Ensure temp file in upload_dir removed
    assert os.listdir(upload_dir) == []


def test_process_web_upload_header_validation_disabled(monkeypatch, tmp_dirs, config):
    upload_dir, processing_dir = tmp_dirs
    cfg = config(upload_dir, processing_dir, validate_header=False)

    wf = DummyWorkflowManager()

    fp = FileProcessor(config_manager=cfg, retry_operation_func=lambda f, *a, **k: f(*a, **k), workflow_manager=cast(WorkflowManager, wf))
    # Isolate file validation/moving from the assigned-ingestion boundary.
    # Real SQLite assignment and worker execution are tested in test_sqlite_ingestion.
    monkeypatch.setattr(fp, "process_file", lambda **kwargs: wf.trigger_workflow_for_file(
        file_path=kwargs["filepath"], unique_id=kwargs["unique_id"],
        original_filename=kwargs["original_filename"], source=kwargs["source"],
    ))

    # Invalid header but validation disabled
    content = b"NO_PDF_HEADER"
    upload = FakeUploadFile("any.pdf", content)

    unique_id = fp.process_web_upload(upload_file=upload, source="web")

    # File exists in processing
    files = os.listdir(processing_dir)
    assert len(files) == 1
    assert files[0].endswith(".pdf")
    moved_path = os.path.join(processing_dir, files[0])

    # Workflow still triggered.
    assert len(wf.calls) == 1
    call = wf.calls[0]
    assert call["unique_id"] == unique_id
    assert call["original_filename"] == "any.pdf"
    assert call["source"] == "web"
    assert call["file_path"] == moved_path


def test_process_web_upload_supports_bytes_like_input(monkeypatch, tmp_dirs, config):
    upload_dir, processing_dir = tmp_dirs
    cfg = config(upload_dir, processing_dir, validate_header=True)

    wf = DummyWorkflowManager()

    fp = FileProcessor(config_manager=cfg, retry_operation_func=lambda f, *a, **k: f(*a, **k), workflow_manager=cast(WorkflowManager, wf))
    # Isolate file validation/moving from the assigned-ingestion boundary.
    # Real SQLite assignment and worker execution are tested in test_sqlite_ingestion.
    monkeypatch.setattr(fp, "process_file", lambda **kwargs: wf.trigger_workflow_for_file(
        file_path=kwargs["filepath"], unique_id=kwargs["unique_id"],
        original_filename=kwargs["original_filename"], source=kwargs["source"],
    ))

    # Provide raw bytes that are a valid PDF header
    content = b"%PDF-1.7..."
    unique_id = fp.process_web_upload(upload_file=io.BytesIO(content), source="web")

    files = os.listdir(processing_dir)
    assert len(files) == 1
    moved_path = os.path.join(processing_dir, files[0])

    assert len(wf.calls) == 1
    with open(moved_path, "rb") as f:
        assert f.read(5) == b"%PDF-"
