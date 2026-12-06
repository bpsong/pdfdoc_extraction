"""Exercise the row-assignment scorer and source citation resolver with synthetic inputs."""

from evaluate import score_sample, summarize
from extract_invoice import HEADER_FIELDS, ITEM_FIELDS, resolve_field
from report import exact_rows


def test_swapped_row_amounts_reduce_cell_and_full_row_accuracy() -> None:
    headers = {name: {"value": "A"} for name in HEADER_FIELDS}
    items = [{name: {"value": value} for name in ITEM_FIELDS} for value in ("1", "2")]
    ref = {"id": "sample", "group": "test", "fields": headers, "line_items": items,
           "geometry_reviewed": False}
    rows = [dict(row) for row in items]
    rows[0]["line_total"], rows[1]["line_total"] = rows[1]["line_total"], rows[0]["line_total"]
    scored = score_sample(ref, {**headers, "line_items": rows}, {"pages": []})
    assert summarize([scored])["line_item_accuracy"]["correct"] == 8
    assert exact_rows(scored) == 0


def test_missing_row_with_null_cell_gets_no_credit() -> None:
    row = {name: {"value": None} for name in ITEM_FIELDS}
    headers = {name: {"value": None} for name in HEADER_FIELDS}
    ref = {"id": "s", "group": "test", "fields": headers, "line_items": [row],
           "geometry_reviewed": False}
    scored = score_sample(ref, {**headers, "line_items": []}, {"pages": []})
    assert summarize([scored])["line_item_accuracy"]["correct"] == 0


def test_citation_requires_an_existing_source_id() -> None:
    field = resolve_field({"value": "A", "source_ids": ["missing"]}, {})
    assert field["grounding_status"] == "invalid_citation"
    assert field["boxes"] == []
