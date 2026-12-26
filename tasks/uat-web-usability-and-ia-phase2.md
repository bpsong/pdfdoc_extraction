# Phase 2 — Processing outcomes and shared alerts

23 December 2026 · [Checklist](tasks-web-usability-and-ia.md) · [Phase 0 findings](uat-web-usability-and-ia-phase0.md)

**A2.1–A2.4 passed.** The 79% batch now names both outstanding decisions
above the stages. The operator can inspect the failed segment or open the
review queue. Clearing the shared bell leaves both actions in place.

## Comparison

[Phase 0 images](../output/playwright/web-usability-ia/phase-0/index.md) · [Phase 2 images](../output/playwright/web-usability-ia/phase-2/index.md)

| Case | Baseline | Verified result |
| --- | --- | --- |
| 04 · A2.1 | Failure notice alone above the stages. The row with a failure was at 100%. | 04-batch through 04c-review show one currently failed and one awaiting review. The failed row pairs 100% with Failed and Open Failure. The waiting child remains at 38%. Names and source pages replace repeated batch identifiers. |
| 09 · A2.1 | Completed history showed Pending twice. | 09-completed and 09a-history show No current step and No step history available. Module tests distinguish real pending work, queued review continuation and a completed document with an earlier failed attempt. |
| 05 · A2.2 | Success and Successful Children suggested that all remaining work was done. | 05-split and 05b-children show Split succeeded, 1 child without a recorded failure and 1 failed child. Review required remains visible. The source action names its extraction target. Download All remains disabled with a visible explanation. |
| 05c · A2.2 | Additional coverage for originals and edge cases | The single original continues alongside a separate four-child source. Tests cover zero children, empty results, manual review, skipped splits, single-page PDFs and non-contiguous pages. |
| 08 · A2.3 | The page needed 499 CSS pixels in a 375-pixel client. The task key dominated the detail. | 08-failures through 08c-segment fit 375 / 375. The package, phase14-child-failed.pdf and pages 3–4 match the batch. Extract Invoice Fields comes from the task key. Check batch status precedes resubmission guidance. Technical details retain the key, class, file evidence and task output. |
| 09b · A2.3 | Extracted and final values were distinct but required horizontal scrolling on a phone. | The phone layout stacks labelled values. Invoice amount shows 70 extracted and 75 final with Corrected. The unchanged supplier shows Reviewed. Original confidence remains visible. |
| 09c–09e · A2.4 | A global control appeared inside a single batch. | Clear failure alerts for everyone sits by the bell with its scope and retention text. An operator cleared the synthetic alert. Both operator and admin sessions went from 1 to 0 and back to 1 after a new synthetic failure. |

The two-session test compared complete authorized responses for processing
state, split results, the failure list and individual failure detail before
and after clearing. All four were equal, including percentages, status and
task history. The existing notification watermark and audit event still apply.
No real notification, workflow or provider was used.

## Visual and keyboard checks

Chromium 159.0.8154.6 with native scrollbars, temporary SQLite fixtures and
the operator account. Reviewed 15 states at 1366 × 768, 390 × 844 and
1920 × 1080. All 45 images opened at their expected dimensions. Document
scroll width matched client width throughout. The synthetic PDF is deliberately
blank. Raw extraction data is masked. The bell badge sits outside its button
by design and was checked visually.

Enter opens failure detail and moves focus to its heading. The technical
disclosure and shared clear button also work with Enter. The original
extraction link retains keyboard focus. Calculated contrast on the light
theme was 8.31 to 1 for the clear button text, 7.58 to 1 for its scope and
8.83 to 1 for the guidance panel. This is a targeted Chromium check.
The combined 200% zoom journeys remain in Phase 7.

## Verification commands

Run from the repository root. The last browser capture uses local ignored
fixtures and scripts. The repository regression tests run independently.

```powershell
foreach ($name in 'processing-overview','split-results','failures') { .\.venv\Scripts\python.exe -m tools.frontend_release_check bump $name outcomes-1 }
npm run build:css
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v test\visual\test_operator_feedback_visual.py test\visual\test_single_document_split_visual.py test\visual\test_manual_split_ui.py test\visual\test_pdf_viewer_regressions.py
.\.venv\Scripts\python.exe -m pytest -v test\integration\test_dynamic_processing_pipeline_api.py test\integration\test_single_document_split_results.py test\integration\test_failures_api.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_processing_alerts.py test/visual/test_operator_page_modules.py test/visual/test_ui_performance_assets.py test/integration/test_new_ui_routes.py test/integration/test_upload_pipeline_selection_ui.py test/visual/test_schema_review_visual.py::test_failure_detail_visual_uses_shared_pdfjs_viewer test/visual/test_schema_review_visual.py::test_phase14_processing_identity_split_failure_review_and_reflow
.\.venv\Scripts\python.exe -m pytest -q --tb=short test/visual/test_operator_feedback_visual.py::test_review_completion_vocabulary_and_independent_panes test/visual/test_operator_feedback_visual.py::test_failure_segment_and_recovery
.\.venv\Scripts\python.exe -m pytest -q --tb=short test/visual/test_operator_feedback_visual.py::test_failure_segment_and_recovery test/visual/test_operator_feedback_visual.py::test_batch_failure_guidance test/visual/test_processing_alerts.py
.\.venv\Scripts\python.exe -m pytest -v -s --tb=short output/playwright/web-usability-ia/phase-2/test_outcomes.py
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
git diff --check -- web test docs/operator
```

The three main runs passed 18, 9 and 54 tests, respectively, for **81 distinct
repository tests**. The final comparison and keyboard reruns passed two and
three of those tests. The local screenshot walkthrough also passed. CSS built
without a vendor file change. All 16 frontend release graphs passed. Pyright
reported zero errors and warnings. The whitespace check passed. Git reported
line ending notices, pytest reported the existing AnyIO deprecation and the CSS
build flagged outdated Browserslist data. The full pytest suite was not run.
