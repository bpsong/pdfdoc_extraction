# Replace Tesseract with Nano in the production LiteParse task

Proposed implementation plan · 2026-11-30

## Decision and evidence

Make OCRia-nano-1 the OCR backend for newly configured `liteparse_extract` steps. Migrate active pipelines by publishing new versions. Keep Tesseract available for existing versions and rollback. Use the existing production adapter for the implementation. The experiment supplies comparative evidence and private acceptance data.

The first 20 FTS invoices favored Nano for individual fields (89.5% versus 82.5%), with four completely correct invoices for each backend. On nine additional invoices, Nano recovered all nine invoice numbers versus five for Tesseract. Two long invoices exceeded the experiment’s original Ollama budgets for both engines. With the same larger-budget retry, Nano got 236/265 fields and 31/44 entire rows correct, versus 213/265 and 20/44 for Tesseract. The nine invoices came from the same FTS collection. The production adapter builds its own prompt and payload, so validate its results separately. Detailed experiment reports are available in the local `experimentd/nano_extraction` workspace.

## Phase 1 — Establish a compatible runtime

- [x] Inventory the repository's default database in read-only mode and qualify the local Windows worker account. Nine LiteParse publications belong to active templates. All nine resolve to Tesseract with English OCR enabled. Saved context budgets range from 32,768 to 49,152 tokens, with output budgets from 4,096 to 12,000. No enabled watch folder is bound to these publications.
- [ ] Confirm the actual pilot deployment's service account, active publications, and watch-folder bindings at cutover. No pilot deployment has been selected.
- [x] In a staging installation, test the exact experiment combination of LiteParse 2.21.4 and the `ocria-nano@1.0.0` model package. Provision the weights and matching ONNX Runtime in a persistent location readable by the worker and its parser subprocess. Document the model license and the connected and offline installation procedures.
- [x] Pair the dependency upgrade in `requirements.txt` with an explicit Tesseract selection for existing OCR-enabled steps. The newer library can change its implicit backend when Nano weights are installed. Ship backend-aware execution before exposing Nano in published definitions.

**Exit check.** From the actual worker account, parse a synthetic scan with each engine and a native-text PDF with OCR disabled. Repeat after restarting the supervisor. Confirm that ordinary processing works offline, installation is a separate operation, and adding weights alone does not switch an existing pipeline. The local staging supervisor and worker reached ready state in two successive starts. Separate parser probes ran offline under the same account for both OCR engines with Nano installed, and for native text with an empty model cache.

## Phase 2 — Implement backend selection in the production task

- [x] Add an `ocr_backend` task parameter accepting `tesseract` and `ocria-nano` in `standard_step/extraction/liteparse_adapter.py`. An omitted key resolves to Tesseract for historical definitions and portable files. Reject unsupported values. With `ocr_enabled: false`, use embedded text and skip OCR provisioning checks. Verify this path with Nano weights absent.
- [x] Pass the backend explicitly to LiteParse. Preserve page selection, configured DPI, fatal page-error handling, parser subprocess timeout, and word coordinates in original PDF points. Keep `ocr_language` effective for Tesseract. Document Nano’s automatic script selection and how saved Tesseract language values survive an edit.
- [x] For a Nano-enabled step, check that the approved package is complete and usable. A missing model or native runtime should produce an actionable task failure through the existing `TaskError` and `register_error` path. A failed Nano run must never silently run Tesseract.
- [x] Record the configured backend, OCR-enabled flag, parser version and applicable model package version in existing extraction metadata. Distinguish the configured engine from evidence that a particular page actually needed OCR. Preserve `liteparse_ollama` provider identity, typed field and table output, nullable confidence, `liteparse_unscored` review routing, and diagnostic-only citations.

**Exit check.** Exercise both engines, an old definition without the key, OCR disabled, missing assets, a failed page and parser timeout. Verify the same extraction/review contract in SQLite and downstream JSON/CSV. Review completion resumes at the next task. The existing metadata field accommodates provenance without a schema migration. Automated coverage uses synthetic PDF pages and mocked Ollama responses. The paired FTS production qualification remains Phase 4.

## Phase 3 — Make new drafts and imports predictable

- [x] In the production pipeline editor, write `ocr_backend: ocria-nano` explicitly when an administrator **adds a new LiteParse step**. Display an existing omitted value as Tesseract. Opening, saving, cloning, importing or publishing a legacy definition preserves its OCR behavior. An explicit administrator change opts it into Nano.
- [x] Offer both backends in the LiteParse step editor. Show the Tesseract language control when Tesseract and local OCR are enabled. Explain what the OCR switch does for native-text PDFs. Verify normal draft editing, advanced parameters and import/export round trips.
- [x] Offer Singapore language presets for Tesseract, with English as the default and a custom option for other installed codes. The browser test covers preset selection, custom entry and preserving the selected language across backend switches. [Worker language packs](../docs/it-support/installation-and-provider-setup.md#tesseract-language-packs)
- [x] Align the editor, publish validation and `tools/config_check/parameter_validator.py` on the two allowed values. Static validation is independent of the web server’s model cache. Model asset checks run during extraction on the worker host.

**Exit check.** Publish one legacy draft and one new Nano draft through the UI. Export, reimport and inspect their effective settings. Submit a document against each exact version and verify backend attribution. Keep the existing task key, module/class registration and pipeline extraction cardinality.

The Chromium regression completed both publications, a legacy clone, both
portable bundle round trips and two exact-version uploads. The processing worker
recorded each configured backend using synthetic parser and Ollama results.
The same test verified that an invalid backend entered in Advanced params JSON
blocked publication. The frontend release checker validated all 16 feature graphs.

```powershell
.\.venv\Scripts\python.exe -m pytest -q test\visual\test_liteparse_pipeline_editor.py test\visual\test_pipeline_controller_modules.py test\integration\test_versioned_admin_pages.py test\integration\test_new_ui_routes.py --tb=short
.\.venv\Scripts\python.exe -m pytest -q test\extraction\test_liteparse_extract.py test\integration\test_liteparse_pipeline.py test\tools\config_check --basetemp=tmp\pytest-liteparse-phase3-checks --tb=short
.\.venv\Scripts\python.exe -m pytest -q test\tools\test_documentation_structure.py --tb=short
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
npm run build:css
```

### Regression review before Phase 4

- [x] Stop extraction when Nano yields zero usable words on an image-bearing selected page. The task reports the source page before calling Ollama. The regression covers a 90° scan selected alone and alongside a readable cover. A blank PDF page without images remains allowed, and the test checks the original page numbers and cover evidence coordinates.
- [x] Require a non-empty `ocr_language` only when Tesseract OCR is enabled. The editor keeps saved values on backend changes and displays an explicitly empty value when Tesseract needs it.
- [x] Show Nano provisioning guidance only when Nano and local OCR are enabled.

The review compared LiteParse 2.15.1 and 2.21.4 on eight synthetic PDFs.
Both Tesseract runs produced the same page text and word boxes to 0.1 PDF
point on these fixtures. Before the fix, Nano yielded zero words on the
sideways scan and the task accepted a partial result. After the fix, a real
Nano run raised a page-specific task error before any Ollama request. Tesseract
and embedded-text controls passed. The focused tests passed 521 cases with
three skips. Verification commands for the fixes were:

```powershell
.\.venv\Scripts\python.exe -m pytest -q test\extraction\test_liteparse_extract.py test\tools\config_check test\tools\test_documentation_structure.py --basetemp=tmp\pytest-nano-regression-core --tb=short
.\.venv\Scripts\python.exe -m pytest -q test\visual\test_liteparse_pipeline_editor.py test\visual\test_pipeline_controller_modules.py test\integration\test_liteparse_pipeline.py test\integration\test_new_ui_routes.py test\integration\test_versioned_admin_pages.py --tb=short
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
```

## Phase 4 — Qualify the actual task on FTS scans

The isolated qualification run submitted the original PDFs
through the browser and uses SQLite publications for each exact page
selection and backend. The processing worker runs the production LiteParse
adapter, review gate, and storage tasks. The harness uses the repository's
offline Prefect test wrapper and the actual local OCR and Ollama engines.
The model digest is
`4b53c3daca59e7d7e35038d2feda3e8fee704a61e9a8184a37968817e5037e4f`.
Both native-text controls passed with OCR disabled. A review correction
reached the registered JSON and CSV outputs in each control. The invoice
comparison uses 32,768 context and 4,096 output tokens at 300 DPI. A separate
pair for each of the two densest invoices tests 8,192 output tokens.
Both dense invoices passed the adapter's local preflight guards with both
backends and both output budgets.
The trial database and per-document ledger are under the ignored
`tmp/liteparse-phase4/attempt2` directory.
The commands below refer to the local qualification harness and its saved trials.

The initial run finished by 11:38 a.m. Singapore time on 2026-12-02.
At the 4,096-token default, Nano scored 495/700 fields versus 472/700
for Tesseract. Both completed 28/29 invoices. Both hit the output limit
on the same 17-row holdout. Nano completed that invoice at 8,192 tokens.
The Tesseract diagnostic ended with a local Ollama connection or timeout
error after 59 seconds. The operator stopped the first retry for a PC
shutdown. The retry after restart uses the same Ollama model digest and
settings in the separate `tmp/liteparse-phase4/retry-holdout04-after-restart`
trial. The initial 64 run records remain in the original ledger.
The resumed Tesseract run completed in 457 seconds. The highest sampled
GPU usage during that run was 6,995 MiB of 8,192 MiB on the staging host.
With the retry, both backends completed both dense invoices at 8,192
tokens. Nano scored 149/170 fields and 14/32 exact rows. Tesseract scored
131/170 fields and 7/32 exact rows. The 8,192-token results qualify that
explicit setting for this staging configuration and test set.

| Cohort at 4,096 output tokens | Backend | Header fields | Invoice numbers | Invoice totals | Line cells | Exact rows | Missing / extra rows | Exact invoices | Failed invoices | Median worker time |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | Tesseract | 66/100 | 13/20 | 18/20 | 281/335 | 39/67 | 3 / 0 | 0/20 | 0/20 | 85.75 s |
| Original | Nano | 75/100 | 20/20 | 20/20 | 279/335 | 32/67 | 4 / 0 | 0/20 | 0/20 | 87.13 s |
| Holdout | Tesseract | 24/45 | 4/9 | 7/9 | 101/220 | 10/44 | 20 / 0 | 0/9 | 1/9 | 66.91 s |
| Holdout | Nano | 29/45 | 8/9 | 7/9 | 112/220 | 17/44 | 19 / 0 | 0/9 | 1/9 | 69.38 s |
| Combined | Tesseract | 90/145 | 17/29 | 25/29 | 382/555 | 49/111 | 23 / 0 | 0/29 | 1/29 | 73.65 s |
| Combined | Nano | 104/145 | 28/29 | 27/29 | 391/555 | 49/111 | 23 / 0 | 0/29 | 1/29 | 76.74 s |

The scorer compares normalized text, exact numeric values and rows in
source order. Each backend's citations met the reviewed box criterion for
12 of 15 annotated header values. The pooled results meet the field,
invoice-number, invoice-total and failure criteria for a reviewed pilot.
Exact-row accuracy dropped on the original cohort and increased on the
holdout. Keep review in the pilot because neither arm produced a fully
correct invoice under the configured field and row criteria.

```powershell
$env:PYTHONPATH=(Get-Location).Path
.\.venv\Scripts\python.exe tmp\liteparse-phase4.py report attempt2 retry-holdout04-after-restart
```

The runner takes a new trial directory name. In the same shell, point it to the
staged Nano model and the installed Tesseract language data:

```powershell
$env:LITEPARSE_MODEL_DIR=(Resolve-Path tmp/liteparse-phase12/cache/liteparse/models).Path
$env:TESSDATA_PREFIX=Join-Path (Split-Path (Get-Command tesseract).Source) 'tessdata'
$env:PREFECT_LOGGING_TO_API_ENABLED='false'
.\.venv\Scripts\python.exe tmp\liteparse-phase4.py next-trial
```

- [x] Run two pipeline versions in an isolated staging database using the production task, Upload & Process, Review Gate, and output storage. Vary only the OCR backend. Use the same Qwen digest, field schema, model options, selected pages, DPI and source PDFs. Keep invoice data and raw outputs local.
- [x] Replay the 20 original and nine holdout invoices, reporting each cohort separately. Score headers, invoice numbers and totals, row cells, exact rows, missing/extra rows, complete invoices, failures and elapsed time. Inspect evidence coordinates on reviewed pages. Include a native-text control and a reviewed correction that reaches the exported file.
- [x] Exercise dense invoices at **32,768 context / 4,096 output tokens**, the production defaults and the saved staging pilot settings, and at **32,768 / 8,192**. Checked the adapter’s character and estimated context guards, Ollama truncation and runtime failures, and sampled GPU memory during the final diagnostic. Deployment-specific settings can be verified when a live pilot is selected.

**Proposed release gate.** Promote Nano when the production-path comparison improves pooled FTS field accuracy, preserves or improves invoice-number and invoice-total accuracy, and introduces no additional failed invoices at matched budgets. Review exact-row and complete-invoice results separately before enabling a pipeline whose output must be correct row by row. Investigate any lost evidence, incorrect page mapping or change in review routing before promotion.

## Phase 5 — Roll out and retain a working rollback

- [x] Rehearse a representative FTS cutover in staging. Publish the Nano and Tesseract definitions, enable Nano for browser uploads, and rebind one staging watch folder to the exact Nano publication.
- [x] Rehearse rollback in staging. Return the watch-folder binding and browser upload selection to Tesseract. Complete the in-flight Nano review after rollback and verify the corrected exports use its pinned Nano publication.
- [x] Document independent upload controls for the pilot, exact watch-folder rebindings, worker provisioning and the distinction between OCR errors and Ollama budget failures. [Pilot and rollback procedure](../it-support/deployment-and-upgrades.md#pilot-and-roll-back-liteparse-ocr)
- [x] Confirm the live workspace worker, publish the Nano version, enable the dedicated watch-folder binding, and complete a synthetic invoice through Human Review and JSON export.
- [ ] Observe real incoming pilot invoices. Compare failures, truncation, processing time and review corrections before promoting other pipelines. Keep both OCR installations and the backend-aware runtime available while pinned work can run or resume.

**Staging exit check passed.** Browser and watch intake each used Nano after
cutover and Tesseract after rollback. All four documents went to review.
Completing each review wrote the corrected invoice number to its registered
JSON and CSV exports. The in-flight Nano watch document kept its version and
resumed downstream of extraction. The four attempts took 55.0, 56.4, 58.8
and 58.4 seconds respectively, with no extraction failure or truncation.
The isolated trial database and checks are under
`tmp/liteparse-phase5/staging-cutover-01`.

The live pilot uses `liteparse-invoice-review-json` v2. The only change
from v1 is `ocr_backend: ocria-nano`. The dedicated
`watch_fts_liteparse_nano` folder was added through the Watch Folders page,
enabled on v2, and verified healthy after a coordinator scan. The worker
account has the pinned Nano package, the synthetic OCR probe passed, and
local Ollama reported the configured model. The original FTS folder uses
`fts-glm-ocr-review-json` v5. The published v1 provides the Tesseract
rollback target for the dedicated folder.

The live synthetic scan `SYNTHETIC-NANO-WATCH-SMOKE-20261202.pdf` ran through
the new folder on v2. Nano 1.0.0 extracted all five expected header fields.
The line quantity was 6 instead of 2 and the unit price was missing. After
those two fields were corrected in Human Review, the workflow completed
and the registered JSON contained quantity 2, unit price 6, and line total
12. Actual incoming invoices remain to be observed during the pilot.

With the same loopback, repository path, and model environment as Phase 4:

```powershell
.\.venv\Scripts\python.exe tmp\liteparse-phase5.py staging-cutover-01
```

## Verification during implementation

The post-pilot audit restored type validation for saved OCR languages.
Blank text remains valid when Tesseract OCR is inactive. The workspace
inventory found no non-text settings in 15 LiteParse publications and drafts.
The opt-in Nano test verifies real text and word boxes from a synthetic scan.
The workflow integration test still verifies that review completion does not
rerun extraction. [Opt-in test command](../docs/reference/tasks/liteparse-extraction.md#verification)

After the Phase 4 retry and during the Phase 5 staging rehearsal, the full
regression suite passed 2,180 tests with five skips. Pyright reported zero
errors or warnings. All 16 frontend feature graphs passed the release check.

```powershell
.\.venv\Scripts\python.exe -m pytest -q --tb=short
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
```

Phases 1 and 2 passed 465 focused tests with three skips. Pyright reported
zero errors or warnings. The full suite passed 2,173 tests with five skips.
Its one failing API path test expected the pytest temporary directory to be
outside the repository. It passed when rerun with the default Windows
temporary directory and loopback access.

Start with `test/extraction/test_liteparse_extract.py`, `test/integration/test_liteparse_pipeline.py`, `test/tools/config_check/`, and `test/visual/test_liteparse_pipeline_editor.py`. Add regression cases for the compatibility and failure paths above. Run the frontend release checker for the editor changes and rebuild CSS if utility classes change. Before rollout, run the full pytest suite and repository Pyright check, then run the worker-account smoke tests and paired staging qualification separately.

The primary implementation surfaces are the [production adapter](../standard_step/extraction/liteparse_adapter.py), [task persistence and error handling](../standard_step/extraction/liteparse_extract.py), [pipeline editor](../web/static/js/pipeline_config.js), [task editor controls](../web/static/js/pipeline-config/task-editors.js), and [config-check validator](../tools/config_check/parameter_validator.py).
