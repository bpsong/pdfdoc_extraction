# Tesseract and OCRia-nano on FTS and Superstore invoices

Run on Windows, November 29, 2026. Both backends completed all 60 paired inputs using LiteParse 2.21.4. The inputs represent 40 unique invoices. The 20 Superstore raster inputs reuse the original Superstore documents.

**Nano performed better on the real FTS scans.** It recovered all 20 invoice numbers, compared with 13 for Tesseract. It also recovered two more customer names and two more totals, while losing one supplier name. It recognized 16 more of the 599 expected description words. Its median parse took 0.68 seconds versus 1.15 seconds.

**Superstore results depended on the metric.** Both engines recovered every normalized word from the native PDFs. On the raster copies, Nano recovered one additional customer name. Tesseract had slightly higher full-page word F1 and found two more expected description words.

For FTS-like scans, Nano is the stronger candidate to evaluate in the structured extraction pipeline. These measurements grade the words available to the extractor. The paired benchmark does not establish whether Ollama assigns a recognized value to the correct field or row. [Method and reproduction](README.md)

## Measured results

| Documents | Engine | Four header values found | Description words found | Full-page word F1 | Median seconds/invoice |
|---|---|---:|---:|---:|---:|
| fts original | tesseract | 64/80 | 577/599 | — | 1.15 |
| fts original | ocria-nano | 74/80 | 593/599 | — | 0.68 |
| superstore original | tesseract | 80/80 | 198/198 | 100.00% | 0.20 |
| superstore original | ocria-nano | 80/80 | 198/198 | 100.00% | 0.25 |
| superstore raster | tesseract | 79/80 | 197/198 | 98.90% | 0.57 |
| superstore raster | ocria-nano | 80/80 | 195/198 | 98.56% | 0.50 |

- fts original, tesseract: invoice_number 13/20, customer_name 16/20, supplier_name 20/20, invoice_total 15/20
- fts original, ocria-nano: invoice_number 20/20, customer_name 18/20, supplier_name 19/20, invoice_total 17/20
- fts original, Nano header wins/ties/losses by invoice: 8/11/1
- superstore original, tesseract: invoice_number 20/20, customer_name 20/20, supplier_name 20/20, invoice_total 20/20
- superstore original, ocria-nano: invoice_number 20/20, customer_name 20/20, supplier_name 20/20, invoice_total 20/20
- superstore original, Nano header wins/ties/losses by invoice: 0/20/0
- superstore raster, tesseract: invoice_number 20/20, customer_name 19/20, supplier_name 20/20, invoice_total 20/20
- superstore raster, ocria-nano: invoice_number 20/20, customer_name 20/20, supplier_name 20/20, invoice_total 20/20
- superstore raster, Nano header wins/ties/losses by invoice: 1/19/0
