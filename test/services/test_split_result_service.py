"""Tests for resuming and presenting persisted split decisions."""

from copy import deepcopy
from dataclasses import FrozenInstanceError
from typing import Any

import pytest

from modules.db.connection import json_dumps
from modules.services.split_result_service import (
    apply_single_document_context, build_split_results, restore_single_document_context,
)
from modules.split_models import SplitResult, SplitSegment


@pytest.fixture
def decision() -> dict[str, Any]:
    return {
        "outcome": "single_document", "category": "invoice", "confidence": "high",
        "provider_job_id": "synthetic-job", "pages": [1, 4, 2, 5],
    }


def test_single_document_context_preserves_page_order_and_caller_state(
    decision: dict[str, Any],
) -> None:
    context = {
        "document_id": "root", "data": {"nanoid": "00042"}, "metadata": {"keep": True},
    }
    apply_single_document_context(context, decision)

    assert context == {
        "document_id": "root", "split_category": "invoice", "split_confidence": "high",
        "split_pages": [1, 4, 2, 5], "page_start": 1, "page_end": 5,
        "split_provider_job_id": "synthetic-job",
        "metadata": {"keep": True, "split": decision},
        "data": {"nanoid": "00042", "split_result": {
            "status": "single_document", "provider_job_id": "synthetic-job",
            "category": "invoice", "confidence": "high", "pages": [1, 4, 2, 5],
            "children": [], "reused": False,
        }},
    }


@pytest.mark.parametrize("outcome", ["single_document", "skipped", "manual_review_pending"])
def test_restore_only_reuses_single_document_decisions(
    decision: dict[str, Any], outcome: str,
) -> None:
    original: dict[str, Any] = {"document_id": "root", "data": {"nanoid": "00042"}}
    context = deepcopy(original)
    restore_single_document_context(context, {
        "metadata_json": json_dumps({"split_result": {**decision, "outcome": outcome}}),
    })

    if outcome == "single_document":
        assert context["data"]["split_result"]["reused"] is True
        assert context["split_pages"] == [1, 4, 2, 5]
    else:
        assert context == original


def test_results_include_skipped_root_and_manual_child_provenance() -> None:
    result = build_split_results([
        {"id": "skipped", "status": "processing", "metadata_json": json_dumps({
            "split_result": {"outcome": "skipped", "reason": "operator_no_split"},
        })},
        {"id": "split", "status": "split_completed"},
        {"id": "child", "parent_document_id": "split", "status": "failed",
         "metadata_json": json_dumps({"manual_split_decision_id": "decision", "split_pages": [2, 3]})},
    ])

    skipped, split = result["sources"]
    assert skipped["split_outcome"] == "skipped"
    assert skipped["skip_reason"] == "operator_no_split"
    assert skipped["extraction_document_id"] == "skipped"
    assert skipped["children"] == []
    assert split["split_outcome"] == "split_completed"
    assert split["extraction_document_id"] == "child"
    assert split["children"][0]["split_provider"] == "manual"
    assert split["children"][0]["pages"] == [2, 3]
    assert result["summary"] == {
        "total_files": 2, "documents_created": 1, "successful": 0,
        "failed": 1, "documents_continuing": 1,
    }


def test_split_models_preserve_page_order_and_disallow_field_reassignment() -> None:
    segment = SplitSegment("invoice", "high", [4, 1, 2], 1, 4, {})
    result = SplitResult("synthetic-job", "completed", [segment], {})
    assert result.segments[0].pages == [4, 1, 2]
    with pytest.raises(FrozenInstanceError):
        setattr(segment, "pages", [1, 2, 4])
    with pytest.raises(FrozenInstanceError):
        setattr(result, "segments", [])
