# Local OCR backend comparison

This experiment runs LiteParse 2.21.4 twice on each invoice page selection. It explicitly selects Tesseract or OCRia-nano 1.0.0. It uses the 40 independently checked invoices in the existing private `experimentd/samples_expanded.local.json` manifest. See the [corpus selection and reference provenance](../../docs/history/validation/expanded-local-invoice-comparison-2026-10-04.md).

## Inputs and controls

- FTS contributes 20 invoices (21 pages) with no embedded text on the selected pages. The benchmark copies just those pages from the original PDFs, preserving scan quality.
- Superstore contributes 20 single-page invoices with embedded text. Each runs once as supplied and once as a lossless, 300-DPI image-only PDF. The original PDF text supplies an independent full-page transcription for the raster run. These are clean simulated scans.
- Both engines receive identical PDFs and use the same parser version, 300 DPI, one worker per engine, word boxes enabled, and fatal OCR errors. Tesseract uses the English language pack. Both have access to the same installed Nano package. The engine order alternates by invoice.
- Parse time measures a single call per input per engine, including PDF parsing and OCR when needed. It excludes raster preparation, scoring, and any downstream Ollama extraction. Use the timing as indicative.

## Scoring

**Header values found** counts four hand-checked values per invoice: invoice number, customer name, supplier name, and invoice total. Identifiers and names must occur as complete contiguous tokens after case and punctuation normalization. Totals use decimal equality. A value appearing elsewhere on the same invoice can earn credit.

**Description words found** counts expected line-item words with multiplicity, allowing changes in reading order. A matching word anywhere on the invoice can contribute. This measures available text for downstream extraction. It does not grade assignment to the right row.

**Full-page word F1** uses all words in the native Superstore text layer. It pools matched occurrences across invoices and calculates twice the matched count divided by expected plus recognized word counts. Missing and extra words both lower the score. It ignores case, most punctuation, and reading order. The FTS references contain selected fields and descriptions, so full-page F1 is available only for Superstore.

## Reproduce on Windows

Run from the repository root with the private reference manifest and its source PDFs present. The repository environment supplies PyMuPDF. Tesseract must be on PATH with English trained data in its adjacent tessdata folder. The initial setup downloads the parser and models into the experiment's ignored output directory.

```powershell
.\.venv\Scripts\python.exe -m pip install --no-deps --target experimentd\output\ocr_compare_runtime liteparse==2.21.4
$env:PYTHONPATH = (Resolve-Path experimentd\output\ocr_compare_runtime).Path
$env:LOCALAPPDATA = (Resolve-Path experimentd\output).Path
$env:XDG_CACHE_HOME = $env:LOCALAPPDATA
.\.venv\Scripts\python.exe -c "from liteparse import models; print(models.pull('ocria-nano@1.0.0'))"
```

Use a fresh PowerShell session for running the comparison. The script sets the isolated paths for itself and its parser subprocesses.

```powershell
.\.venv\Scripts\python.exe experimentd\ocr_comparison\compare.py
.\.venv\Scripts\python.exe experimentd\ocr_comparison\summarize.py
.\.venv\Scripts\python.exe -m pytest -q experimentd\ocr_comparison\test_scoring.py
```

Per-invoice scoring flags and timings stay under the ignored `experimentd/output/ocr_backend_comparison/` directory. Temporary PDF copies are removed at the end of the run.
