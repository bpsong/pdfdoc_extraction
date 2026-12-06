# Invoice field and row extraction with Nano and Ollama

The benchmark reads the original 20 FTS and 20 Superstore invoices from the private hand-checked reference set. It selects the invoice pages from each source PDF. Superstore PDFs retain their native text. OCR runs on the FTS scans. Both arms pass page layout text plus word IDs and coordinates to local Qwen. The model returns five header fields, an ordered table with five fields per row, and source IDs for each value. Parsed words resolve those citations back to page coordinates. The answer key is used only for scoring.

The Nano and Tesseract arms both use the isolated LiteParse 2.21.4 runtime at 300 DPI. Nano model package 1.0.0 is installed. Backend order alternates by invoice. Each extraction uses the same local GGUF model, schema, prompt, seed 42, temperature zero, 16384-token context and 4096-token output limit. Thinking is disabled. Model calls use a loopback HTTP endpoint with proxies and redirects disabled. End-to-end time includes parsing and inference. Warm model and prefix cache effects can affect timings.

The extraction prompt, schema, source-grounding logic and reference scorer were adapted from the original experiment at commit `66a17964c851b9bd0d5927318dbb8d85d6040828`. Text scoring ignores case, punctuation and layout whitespace. Numeric fields use decimal equality. Predicted rows are compared in printed order. The original six invoices have manually marked regions for evaluating location. [Sample selection](../../docs/history/validation/expanded-local-invoice-comparison-2026-10-04.md)

## Run from the repository root

Install the [isolated OCR runtime and model package](../ocr_comparison/README.md) and start local Ollama with `qwen3.5:9b-q4_K_M` installed. The existing private sample manifest, PDFs and historical run metadata are required. The runner checks source file hashes, page selections, prompt and inference options against the historical runs. It verifies matching settings and model digest before reusing a completed extraction. The report requires a complete paired result set.

```powershell
.\.venv\Scripts\python.exe experimentd\nano_extraction\run.py
.\.venv\Scripts\python.exe experimentd\nano_extraction\report.py
.\.venv\Scripts\python.exe -m pytest -q experimentd\nano_extraction\test_assignment.py
```

Private input text, requests, responses and extracted values stay in the ignored `experimentd/output/nano_invoice_extraction/` folder. Only aggregate scores go into the shareable [results](RESULTS.md). Production uses its own pinned LiteParse installation.

For a single PDF, use the command below with your path and page selection. Each run writes a fresh private directory and prints the path to the structured invoice JSON. Single-document runs do not require the benchmark references.

```powershell
.\.venv\Scripts\python.exe experimentd\nano_extraction\run.py --pdf path\to\invoice.pdf --pages 1
```
