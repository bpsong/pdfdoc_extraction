# Independent FTS holdout

The references were transcribed from the source scans before running the engines. The same local Qwen model, original prompt, 300 DPI, context and output limits apply to both. The holdout includes a handwritten invoice and two long two-page invoices. Field counts include five penalties per extra row. Incomplete extractions receive zero credit.

| Cohort | Backend | Headers | Line cells | All fields | Exact rows | Exact invoices | Failed runs |
|---|---|---:|---:|---:|---:|---:|---:|
| Original | tesseract | 83/100 (83.0%) | 280/340 (82.4%) | 363/440 (82.5%) | 38/67 (56.7%) | 4/20 (20.0%) | 0 |
| Original | ocria-nano | 94/100 (94.0%) | 300/340 (88.2%) | 394/440 (89.5%) | 37/67 (55.2%) | 4/20 (20.0%) | 0 |
| Holdout | tesseract | 28/45 (62.2%) | 38/220 (17.3%) | 66/265 (24.9%) | 2/44 (4.5%) | 1/9 (11.1%) | 2 |
| Holdout | ocria-nano | 32/45 (71.1%) | 39/220 (17.7%) | 71/265 (26.8%) | 3/44 (6.8%) | 3/9 (33.3%) | 2 |
| Combined | tesseract | 111/145 (76.6%) | 318/560 (56.8%) | 429/705 (60.9%) | 40/111 (36.0%) | 5/29 (17.2%) | 2 |
| Combined | ocria-nano | 126/145 (86.9%) | 339/560 (60.5%) | 465/705 (66.0%) | 40/111 (36.0%) | 7/29 (24.1%) | 2 |

## Holdout per invoice

| Invoice | Expected rows | Tesseract correct/scored | Nano correct/scored |
|---|---:|---:|---:|
| holdout_01 | 3 | 1/20 (5.0%) | 3/20 (15.0%) |
| holdout_02 | 15 | 0/80 (0.0%) | 0/80 (0.0%) |
| holdout_03 | 1 | 10/10 (100.0%) | 10/10 (100.0%) |
| holdout_04 | 17 | 0/90 (0.0%) | 0/90 (0.0%) |
| holdout_05 | 1 | 9/10 (90.0%) | 9/10 (90.0%) |
| holdout_06 | 1 | 9/10 (90.0%) | 10/10 (100.0%) |
| holdout_07 | 1 | 8/10 (80.0%) | 8/10 (80.0%) |
| holdout_08 | 4 | 22/25 (88.0%) | 21/25 (84.0%) |
| holdout_09 | 1 | 7/10 (70.0%) | 10/10 (100.0%) |

## Larger-context diagnostic

For each pair where either standard run failed, both pipelines were rerun with 32768 context tokens and an 8192-token output limit. Other results are reused. This gives a separate estimate for a pipeline with a larger-context retry.

| Backend | Headers | Line cells | All fields | Exact rows | Exact invoices | Failed runs |
|---|---:|---:|---:|---:|---:|---:|
| tesseract | 36/45 (80.0%) | 177/220 (80.5%) | 213/265 (80.4%) | 20/44 (45.5%) | 1/9 (11.1%) | 0 |
| ocria-nano | 42/45 (93.3%) | 194/220 (88.2%) | 236/265 (89.1%) | 31/44 (70.5%) | 3/9 (33.3%) | 0 |

### Expected values by field with the larger-context retry

| Field | Tesseract | Nano |
|---|---:|---:|
| customer_name | 8/9 (88.9%) | 8/9 (88.9%) |
| supplier_name | 8/9 (88.9%) | 8/9 (88.9%) |
| invoice_date | 7/9 (77.8%) | 9/9 (100.0%) |
| invoice_number | 5/9 (55.6%) | 9/9 (100.0%) |
| invoice_total | 8/9 (88.9%) | 8/9 (88.9%) |
| description | 31/44 (70.5%) | 35/44 (79.5%) |
| unit_of_measure | 36/44 (81.8%) | 41/44 (93.2%) |
| quantity | 39/44 (88.6%) | 41/44 (93.2%) |
| unit_price | 31/44 (70.5%) | 37/44 (84.1%) |
| line_total | 40/44 (90.9%) | 40/44 (90.9%) |

## Paired outcomes by invoice

- Original holdout settings: Nano had fewer errors on 3, tied on 5, and had more errors on 1.
- With larger-context retry: Nano had fewer errors on 5, tied on 3, and had more errors on 1.

Source inventory: 49 main FTS PDF bundles (20 used previously), 15 stock-slip PDFs and a ZIP containing copies. The 29 unused main bundles contained nine distinct invoices. Other supplier pages were delivery documents. Three additional runtime scans matched original benchmark pages by rendered image hash. Synthetic examples are excluded. Each cohort is a convenience sample from one source collection.

Run from the repository root with the local experiment environment and private references:

```powershell
.\.venv\Scripts\python.exe experimentd/nano_extraction/holdout.py
.\.venv\Scripts\python.exe experimentd/nano_extraction/holdout.py --extended
.\.venv\Scripts\python.exe experimentd/nano_extraction/holdout_report.py
```
