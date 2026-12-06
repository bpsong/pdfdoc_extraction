# Nano and Ollama invoice extraction

Each pipeline extracted five invoice headers and five fields per item row. Both ran on the original invoice page selections. Full rows require all five values at the correct row index. An extra row adds five errors to the line-cell score. Complete invoices require every field and the exact row count.

| Corpus | OCR backend | Headers | Line cells | All fields | Full rows | Complete invoices | Median s/invoice |
|---|---|---:|---:|---:|---:|---:|---:|
| fts | tesseract | 83/100 (83.0%) | 280/340 (82.4%) | 363/440 (82.5%) | 38/67 (56.7%) | 4/20 | 38.5 |
| fts | ocria-nano | 94/100 (94.0%) | 300/340 (88.2%) | 394/440 (89.5%) | 37/67 (55.2%) | 4/20 | 40.3 |
| superstore | tesseract | 100/100 (100.0%) | 100/100 (100.0%) | 200/200 (100.0%) | 20/20 (100.0%) | 20/20 | 18.0 |
| superstore | ocria-nano | 100/100 (100.0%) | 100/100 (100.0%) | 200/200 (100.0%) | 20/20 (100.0%) | 20/20 | 17.7 |
| All | tesseract | 183/200 (91.5%) | 380/440 (86.4%) | 563/640 (88.0%) | 58/87 (66.7%) | 24/40 | 21.5 |
| All | ocria-nano | 194/200 (97.0%) | 400/440 (90.9%) | 594/640 (92.8%) | 57/87 (65.5%) | 24/40 | 23.9 |

## Correct expected values by field

| Field | FTS Tesseract | FTS Nano | Superstore Tesseract | Superstore Nano |
|---|---:|---:|---:|---:|
| customer_name | 15/20 (75.0%) | 18/20 (90.0%) | 20/20 (100.0%) | 20/20 (100.0%) |
| supplier_name | 19/20 (95.0%) | 17/20 (85.0%) | 20/20 (100.0%) | 20/20 (100.0%) |
| invoice_date | 18/20 (90.0%) | 19/20 (95.0%) | 20/20 (100.0%) | 20/20 (100.0%) |
| invoice_number | 13/20 (65.0%) | 20/20 (100.0%) | 20/20 (100.0%) | 20/20 (100.0%) |
| invoice_total | 18/20 (90.0%) | 20/20 (100.0%) | 20/20 (100.0%) | 20/20 (100.0%) |
| description | 45/67 (67.2%) | 42/67 (62.7%) | 20/20 (100.0%) | 20/20 (100.0%) |
| unit_of_measure | 60/67 (89.6%) | 65/67 (97.0%) | 20/20 (100.0%) | 20/20 (100.0%) |
| quantity | 58/67 (86.6%) | 59/67 (88.1%) | 20/20 (100.0%) | 20/20 (100.0%) |
| unit_price | 56/67 (83.6%) | 67/67 (100.0%) | 20/20 (100.0%) | 20/20 (100.0%) |
| line_total | 61/67 (91.0%) | 67/67 (100.0%) | 20/20 (100.0%) | 20/20 (100.0%) |

## Row counts and evidence

- tesseract returned 1 missing and 1 extra rows. Value and location matched on 74/82 (90.2%) of the present fields with hand-marked reference regions.
- ocria-nano returned 0 missing and 1 extra rows. Value and location matched on 73/82 (89.0%) of the present fields with hand-marked reference regions.

## Paired invoice outcomes

- fts: Nano had fewer field errors on 10 invoices, the same number on 6, and more on 4.
- superstore: Nano had fewer field errors on 0 invoices, the same number on 20, and more on 0.

Shared Ollama model digest: `4b53c3daca59e7d7e35038d2feda3e8fee704a61e9a8184a37968817e5037e4f`.

[Method and reproduction](README.md)
