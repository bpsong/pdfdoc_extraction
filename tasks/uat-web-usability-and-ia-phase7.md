# Phase 7 — End-to-end verification

23 December 2026 · Windows · Python 3.13.3 · Chromium

[Checklist](tasks-web-usability-and-ia.md#phase-7--verify-the-complete-experience) · [A7 requirements](prd-web-usability-and-ia.md#a7--end-to-end-acceptance) · [Phase 0](uat-web-usability-and-ia-phase0.md) · [Local screenshot index](../output/playwright/web-usability-ia/phase-7/index.md)

**A7 passed.** Both journeys completed at both zoom levels. All 19 audit steps passed the three-width comparison after the fixes recorded below.

## Role journeys

**Operator.** At 100% and 200%, signed in with four document destinations, selected the pinned v1 pipeline, submitted a long-named PDF, reopened the batch through Recent Batches and claimed the review. The original amount was 70. Saved 72, reopened the draft, changed it to 75 and completed the review. The worker resumed on the same pipeline version. Extraction Results showed the correction and the exported CSV contained 75.

Repeated with a two-page manual split. Simulated loss of the upload response after server acceptance. Receipt recovery returned to the correct batch and cleared the receipt. Four submissions across the two zoom levels created exactly four batches. Saved and reopened the boundary after page one. The first child needed review and the second failed deliberately. The first child completed and exported 75 while the second retained its failure.

**Admin.** At both zoom levels, used keyboard navigation from Manual Split through the catalog detail to Pipelines and the linked review form. Validated Consumer-A and inspected the line_items advisory. Publishing Shared v2 left both existing consumers on v1. Explicitly selected v2 for Consumer-A and published its new pipeline version. Consumer-B and historical references retained v1. The existing document, open review and folder assignment stayed unchanged until a separate Use latest confirmation changed only the test folder.

Configuration Checks identified the blocked active global fallback independently of the named pipeline. Verified the settings jump, both password cards with empty inputs, and the folder update in the audit log. After signing out with a saved admin queue filter, signed in as operator. The filter was empty, the eight admin links were absent and each direct admin page returned HTTP 403.

## Visual comparison

The [index](../output/playwright/web-usability-ia/phase-7/index.md) pairs the same numbered case with its Phase 0 screenshot at 1366 × 768, 390 × 844 and 1920 × 1080. It links 57 original views, 256 fresh replay images including negative states, and 49 journey images. The original baseline retains its other variants. The replay column identifies the local test directory for each row. Each row passed its applicable checks.

| Step | PRD | Replay | Observed change or preserved result |
| --- | --- | --- | --- |
| 01 | A4.1 | p4 | Sign in label and account descriptions agree. Keyboard focus is visible. |
| 02 | A4.2 | p4 | Three options, selected version, file summary and start button fit together at laptop size. Invalid files and uncertain transfers retain recovery paths. |
| 03 | A4.3 | p4 | Recent Batches comes first. Two names are visible at laptop size. History and batch links reach different views. |
| 04 | A2.1, A2.4, A4.1 | p2, p4 | Mixed sample retains 79% progress. One failed and one waiting document have separate actions. A failed row at 100% still says failed. History return works. |
| 05 | A2.2, A4.3 | p2, p4 | Two children have distinct outcomes. The source identifies the extraction destination and unavailable downloads are explained. |
| 06 | A4.4 | p4 | Narrow cards keep ownership, reason and action with the filename. Filtered misses, empty work and return from review remain distinct. |
| 07 | A1.1–A1.4 | p1 | Draft and claim state are separate. Slow and rejected saves, exit choices, persistent Approved feedback, nested Quantity focus and correction were exercised. |
| 08 | A2.3 | p2 | Failure detail leads with the task and recovery guidance. Segment context, technical detail and original versus corrected values are accessible. |
| 09 | A2.1, A2.4, A4.3 | p2, p4 | Completed batch has no current work. Shared alert clearing explains scope and leaves records intact. |
| 10 | A4.1 | p4 | Grouped admin navigation exposes twelve destinations. Collapsed navigation retains labels and current location. |
| 11 | A6.1 | p6 | Global history and named counts are distinct. Edit settings focuses the section with its save action. Long paths wrap. |
| 12 | A5.1, A5.2 | p5 | Identity, revision, save state and editing actions precede maintenance. Review coverage remains advisory. |
| 13 | A5.3 | p5 | Form identity and historical usage remain visible. Selective additions, undo, preview, publication and return to the linked gate retain context. |
| 14 | A5.2 | p5 | One summary groups the table and four columns. All five differences remain inspectable. Blocking errors prevent publication. |
| 15 | A5.4 | p5 | Enabled, stale, paused and unscanned examples distinguish intake, scan, health and assigned version. Narrow drawers remain usable. |
| 16 | A3.3 | p3 | Manual Split receives keyboard focus and opens purpose-first details. The editor link leaves task selection to the admin. |
| 17 | A3.1, A3.2 | p3 | Source, counts and first finding fit together. Global fallback, pending, unavailable and warning states remain distinguishable. |
| 18 | A6.2 | p6 | Each account names its password action and affected sessions. No passwords were entered on this screen. |
| 19 | A6.3 | p6 | Same-minute updates show distinct targets. Details retain event codes and redaction. Unknown targets have a fallback. |

### Measurements and deviations

- Used native scrollbars. The nested Quantity error at 390 pixels focused row 1. The stacked editor measured 251 pixels across and the document used 375 of 375 available pixels. At laptop and large widths the Approved error kept focus in a side-by-side editor with 577 and 764 usable pixels respectively.
- Chromium tab zoom was set and read back at 200% in a disposable profile. The 1366 × 768 viewport became 683 × 384 CSS pixels at device pixel ratio 2. The invoice review used 675 of 675 available pixels. After the PDF loaded, a hit test at the center of the edited field reached the field.
- No page-level horizontal overflow appeared in the recorded measurements. PDF and wide data regions can scroll locally. The bell badge intentionally extends beyond the button. Long names may truncate in compact summaries and wrap in detail views. Short screens require vertical scrolling.
- [Thirteen light-theme contrast samples](../output/playwright/web-usability-ia/phase-7/contrast.json) measured at least 5.38 to 1 for text and 6.86 to 1 for focus outlines. An incomplete submission produced the expected HTTP 409 on completion. The initial console fixture flagged it. The final harness checks that this is the only failed response in that review and that Approved receives focus. These targeted checks do not establish full accessibility conformance.

## Findings resolved during verification

- **Phase 1.** On short screens the sticky heading could cover the active field. A sidebar transition could temporarily widen the completed review beyond the 375 available pixels. Limited stickiness by height and disabled the narrow sidebar transition. Checked both rules and plain forms with reserved scrollbar space.
- **Phase 2.** Real split processing mirrored child status on the source and counted a second review. The queue now counts actionable children once, identifies the successful source split and directs users to child documents. Added mixed and all-failed coverage. Workflow status and persistence are unchanged.
- **Phases 4 and 5.** The handoff test now signs out after loading and distinguishes confidence from the review reason. The wrapping test inspects the current editor action bar. Restored review guide verification metadata and aligned release assertions with the two updated feature graphs.
- The shared stylesheet uses `journeys-1`. Processing Overview and Split Results use `split-summary-1`. The CSS build reported an outdated Browserslist dataset warning. No dependency updates were required.

## Verification commands

Run from the repository root. The local harnesses, logs and images under `output/playwright/web-usability-ia/phase-7/` are ignored by Git and require this workspace. Replays use the earlier local fixtures. Geometry is stored beside the captures or in each replay's metrics files. Journey logs are `operator7.txt` and `admin3.txt`.

```powershell
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump processing-overview split-summary-1
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump split-results split-summary-1
npm run build:css
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v test\tools\test_documentation_structure.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_operator_page_modules.py test/visual/test_processing_alerts.py test/visual/test_ui_performance_assets.py test/integration/test_upload_pipeline_selection_ui.py test/integration/test_new_ui_routes.py test/integration/test_manual_split.py test/visual/test_schema_review_visual.py::test_phase14_processing_identity_split_failure_review_and_reflow test/tools/test_documentation_structure.py test/visual/test_journey_lookup.py test/visual/test_review_validation_visual.py test/visual/test_document_work_visual.py test/visual/test_operator_feedback_visual.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_schema_review_visual.py::test_admin_panel_styles_match_and_wrap_without_clipping
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_review_validation_visual.py::test_review_header_fits_when_scrollbar_reserves_viewport_space
.\.venv\Scripts\python.exe -m pytest -vs --tb=short output/playwright/web-usability-ia/phase-7/test_operator.py
.\.venv\Scripts\python.exe -m pytest -vs --tb=short output/playwright/web-usability-ia/phase-7/test_admin.py
.\.venv\Scripts\python.exe -m pytest -vs --tb=short output/playwright/web-usability-ia/phase-7/test_contrast.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short output/playwright/web-usability-ia/phase-7/p1/test_p1.py output/playwright/web-usability-ia/phase-7/p2/test_p2.py output/playwright/web-usability-ia/phase-7/p3/test_p3.py output/playwright/web-usability-ia/phase-7/p4/test_p4.py output/playwright/web-usability-ia/phase-7/p5/test_p5.py output/playwright/web-usability-ia/phase-7/p6/test_p6.py
.\.venv\Scripts\python.exe output/playwright/web-usability-ia/phase-7/index.py
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
.\.venv\Scripts\python.exe -m pytest -v
git diff --check
git status --short
```

The focused run passed 126 tests. The editor action test passed separately and both header variants passed. Documentation checks passed 17 tests. All 16 asset graphs validated. Pyright reported zero errors and warnings. Both operator runs shared one passing test, both admin cases passed, all six replay tests passed and the contrast check passed. These totals overlap with the repository suite.

The first full run reported 2,294 passed, six failed and six skipped. Failures covered guide metadata, account handoff, release expectations, two header cases and editor actions. All six passed focused reruns.

The final full run passed **2,301 tests with six skips and no failures** in 13 minutes 45 seconds. The skips covered the real Nano OCR scan, two live LlamaCloud tests and three permission-dependent filesystem checks on Windows. AnyIO emitted one pytest deprecation warning for CallSpec2. See `full-final.txt` locally. Git diff checks passed with line-ending notices. The workspace already contained changes from earlier work. No changes were staged or committed.

## Scope

Used temporary SQLite databases, generated PDFs, an offline OCR adapter and controlled orchestration. The worker processed local submissions and resumed reviews. The manual fixture uses a historical pipeline snapshot without a current diagram. Blank PDF pages are intentional. Replays use controlled responses for transient errors, delayed saves, empty states and scanner variations. No customer data, active configuration, operational folders or external services were used. Windows packaged editor smoke testing applies separately to a package candidate.
