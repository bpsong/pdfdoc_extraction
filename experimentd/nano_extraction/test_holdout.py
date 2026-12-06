"""Ensure unusable holdout outputs count against the fixed reference denominator."""

import hashlib
import json
from pathlib import Path

import pytest

import holdout_report
from extract_invoice import HEADER_FIELDS, ITEM_FIELDS


def test_context_failure_counts_all_cells_as_errors(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(holdout_report, "HOLDOUT", tmp_path)
    ref = {"id": "example", "group": "fts", "pages": "2", "geometry_reviewed": False,
           "fields": {key: {"value": None} for key in HEADER_FIELDS},
           "line_items": [{key: {"value": None} for key in ITEM_FIELDS}]}
    manifest = json.dumps({"samples": [ref]}).encode()
    (tmp_path / "reference.json").write_bytes(manifest)
    run = tmp_path / "tesseract" / "example"
    run.mkdir(parents=True)
    (run / "parsed.json").write_text(json.dumps({"pages": [{"page": 2}]}))
    (run / "status.json").write_text(json.dumps({
        "state": "HTTPError", "reference_sha256": hashlib.sha256(manifest).hexdigest(),
    }))
    result = holdout_report.score(ref, "tesseract", False)
    assert result["failed"]
    assert len(result["checks"]) == 10
    assert not any(c["correct"] for c in result["checks"])
