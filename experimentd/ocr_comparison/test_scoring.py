"""Regression checks for the benchmark's content-free scoring rules."""

from collections import Counter

from compare import description_coverage, score_fields, tokens


def test_header_matching_preserves_identifier_boundaries() -> None:
    fields = {
        key: {"value": value}
        for key, value in (
            ("invoice_number", "0012"), ("supplier_name", "A & B Ltd"),
            ("customer_name", "Test Co"), ("invoice_total", "1,234.50")
        )
    }
    actual = score_fields({"fields": fields}, "10012 A B LTD Test Company 1234.5")
    assert actual == {
        "invoice_number": False, "supplier_name": True,
        "customer_name": False, "invoice_total": True,
    }


def test_repeated_description_words_need_separate_occurrences() -> None:
    sample = {"line_items": [{"description": {"value": "Blue pen pen"}}]}
    assert description_coverage(sample, Counter(tokens("Pen BLUE"))) == (2, 3)
