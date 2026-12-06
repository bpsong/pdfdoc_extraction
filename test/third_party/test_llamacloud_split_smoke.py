"""Live LlamaCloud Split smoke test.

This test is intentionally gated by RUN_LLAMACLOUD_SPLIT_SMOKE=1 because it
uploads a real PDF to LlamaCloud and waits for a live Split job.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from pypdf import PdfReader

from standard_step.split.llamacloud_split_adapter import LlamaCloudSplitAdapter


@pytest.mark.skipif(
    os.getenv("RUN_LLAMACLOUD_SPLIT_SMOKE") != "1",
    reason="Set RUN_LLAMACLOUD_SPLIT_SMOKE=1 to run the live LlamaCloud Split smoke test.",
)
def test_llamacloud_split_live_smoke_returns_expected_invoice_segments() -> None:
    """Upload the sample merged invoice PDF and verify live Split JSON output."""
    api_key = os.getenv("LLAMA_CLOUD_API_KEY")
    sample_path = os.getenv("LLAMACLOUD_SPLIT_SMOKE_PDF")
    if not api_key or not sample_path:
        pytest.skip("Set LLAMA_CLOUD_API_KEY and LLAMACLOUD_SPLIT_SMOKE_PDF.")

    sample_pdf = Path(sample_path)
    if not sample_pdf.is_file():
        pytest.fail("LLAMACLOUD_SPLIT_SMOKE_PDF must point to a PDF file.")
    assert len(PdfReader(sample_pdf).pages) == 4

    adapter = LlamaCloudSplitAdapter(
        api_key=api_key,
        allow_uncategorized="forbid",
        polling_interval_seconds=2.0,
        timeout_seconds=180.0,
    )
    result = adapter.split_pdf(
        str(sample_pdf),
        [
            {
                "name": "invoice",
                "description": (
                    "A single invoice document. Split each separate invoice into its own "
                    "segment even when adjacent invoices share the same category."
                ),
            }
        ],
    )

    assert isinstance(result.raw_response, dict)
    assert result.status and result.status.lower() == "completed"
    assert len(result.segments) == 4
    assert [segment.pages for segment in result.segments] == [[1], [2], [3], [4]]
