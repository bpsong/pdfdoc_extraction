# Phase 18 acceptance review · 31 December 2026

[Acceptance criteria](prd-web-usability-and-ia.md#a18--settings-integrity-and-review-verification) · [Checklist](tasks-web-usability-and-ia.md#phase-18--settings-integrity-and-review-verification) · [Phase 17](uat-web-usability-and-ia-phase17.md)

**Local acceptance passed. AD-16 no longer blocks release.** The unrelated
save preserved the stored timeout and a new claim after restart lasted
60 minutes. All five findings passed. All restarts used a disposable server,
YAML file and SQLite database. No production resources were used.

## AD-16 and AD-18 · Unrelated saves and explicit repair

With legacy timeout 1.5, the original dashboard sent only `ui.page_size`
set to 42. The saved timeout became 1 and a new claim after restart lasted
one minute. The corrected dashboard blocks the save, preserves the page
size edit and identifies the invalid timeout. The service also rejects an
unrelated dashboard or review-gate update with an invalid stored timeout.
The file stays unchanged, no SQLite override appears and the lock after
restart lasts 60 minutes. This preserves the existing fallback until an
administrator deliberately repairs the value.

Tests exercised YAML with and without a stored override, zero, negative
values, fractions, 9999999999 and 9007199254740993. Zero had returned
HTTP 500. The larger integer had been rounded to 9007199254740992 and
the subsequent write returned 409. Both settings views now load. One
explicit correction from 9007199254740993 to 45 sent the exact original
text as its expectation, changed YAML and SQLite and created one version
and one audit event. A competing edit in a second tab still triggered a
conflict. Choosing the saved timeout kept the pending page size. An
operator could not read the admin settings endpoint.

## AD-17 · Runtime verification

Refresh now reads the effective duration and fallback flag from the
serving process. New claims returned HTTP 200. Durations below come from
the difference between SQLite lock expiry and acquisition timestamps.

| Action | Active minutes | Saved value | Fresh claim |
| --- | ---: | ---: | ---: |
| Block page-size-only save and restart | 60 | 1.5 invalid | 60 min |
| Save 30 while running at 60 | 60 | 30 | 60 min |
| Keep tab open through restart, then Refresh | 30 | 30 | Reminder cleared |
| Save 60 again in that same tab | 30 | 60 | 30 min |
| Correct oversized value to 45 before restart | 60 | 45 | 60 min |
| Restart after correction | 45 | 45 | 45 min |

The existing lock retained both timestamps. A separate 45-minute restart
check matched the open tab with a new tab. A failed refresh showed an
unconfirmed active value and preserved the local edit.

## OP-19 and OP-20 · Review decisions and keyboard operation

- Two rows had quantity 2 and unit price 4.50. Removing ABC showed XYZ
  in the resulting list. Removing XYZ showed ABC. The read-only SKU
  remained unchanged through draft, reload and completion. Preview sent
  only the comparison request. Repeated, blank, escaped and long values
  remained readable. Unlisted properties stayed out of the summary.
- With 13 matching rows and size 10, Enter and Space on Next and Previous
  moved focus to Rows per page when the button became unavailable.
  Tab reached the enabled page button. The live region reported 11–13
  and 1–10. A delayed result preserved focus on search. Superseded and
  failed requests did not announce a successful page change.
- A keyboard check without manual scrolling found a late PDF render could
  push the focused preview below the viewport at 200% zoom. The comparison
  now positions its content after rendering and checks visibility when
  the workspace resizes while it has focus. Hit tests confirmed that
  Close and the result were visible at all four sizes. Tab reached Close
  and Enter returned focus to Preview Diff.

## Visual evidence and role journeys

The [local evidence index](../output/playwright/web-usability-ia/phase-18/index.md)
contains 84 before and 84 after captures, 8 additional conflict and claim
views, 24 keyboard preview views and 48 journey views. Earlier screenshots
are local artifacts. The scenarios above and the checklist give the
reproduction steps when those artifacts are absent.

Compare steps 06, 07 and 11 at 1366 × 768, 390 × 844, 1920 × 1080 and
200% Chromium tab zoom from 1366 × 768 with native scrollbars. Steps 07
and 11 have desktop and narrow references from Phase 0 and 7–17. Queue
references exist for Phase 0, 7, 14 and 17. The index marks unavailable
equivalents, including missing zoom views. Matched Phase 18 views isolate
the changes. No page-wide horizontal overflow was measured. Wide invoice
rows retain local scrolling. Long identifiers wrapped in Preview Diff.

Both role journeys passed at 100% and 200%. The operator uploaded synthetic
PDFs, reviewed manual split results and mixed outcomes, corrected a total
from 70 to 75 and verified the final value and CSV export. The admin
checked task selection, reuse, publication, current version assignments,
global validation, account information and audit history. After account
switching the operator saw four destinations and could not access admin
pages. These tests exercise the existing processing path with local
synthetic providers.

## Test record

The full suite finished in 27 minutes 17 seconds with **2,422 passed,
6 skipped and 1 warning**. The skips covered real Nano OCR, two live
LlamaCloud checks and three filesystem permission cases. The warning
concerns the deprecated pytest CallSpec2 alias used by AnyIO. The suite
started before the additional preview focus and queue interception
assertions were finalized. The separate 81-case run exercised those
final assertions against the updated browser assets.

The initial 14 regression cases failed on the original build. The queue
case was rerun alone to confirm focus loss after two failed preview cases
left pending rows. The service and API group passed 49 tests. The first
browser group passed 13 tests and the expanded group passed 114 tests.
The longer browser and API group passed 171 of 172 cases. Its new queue
test read a list of intercepted requests before Playwright delivered the
second route. The revised test handles each response inside its route
callback. It passed alone and in the final focused rerun. Counts overlap.
Pyright initially flagged two optional request bodies
in the new tests. The corrected assertions passed Pyright with zero errors
and warnings. All 16 frontend release graphs passed. The final 81-case
group passed, including the expanded keyboard checks and documentation
tests. No Tailwind input, utility class or package changes required a CSS
rebuild.

## Verification commands

Run from the repository root. The capture and journey helpers are local
artifacts in the ignored evidence folder. Repository tests use the same
synthetic fixtures.

```powershell
$d='output/playwright/web-usability-ia/phase-18'
.\.venv\Scripts\python.exe -m pytest -q --tb=short test/services/test_admin_settings_service.py::test_invalid_timeout_requires_explicit_repair test/visual/test_review_integrity.py
.\.venv\Scripts\python.exe -m pytest -q --tb=short test/visual/test_review_integrity.py::test_queue_boundary_focus
.\.venv\Scripts\python.exe -u -c "import runpy;runpy.run_path('$d/capture.py')" before settings
.\.venv\Scripts\python.exe -u -c "import runpy;runpy.run_path('$d/capture.py')" before review
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump admin-dashboard integrity-1
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump review-queue integrity-1
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump human-review integrity-1
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/services/test_review_service.py test/services/test_review_service_branches.py test/integration/test_admin_review_split_settings_api.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api test/integration/test_review_ui_api.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_review_integrity.py test/visual/test_review_effective_settings.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/services/test_review_service.py test/services/test_review_service_branches.py test/integration/test_admin_review_split_settings_api.py test/integration/test_pipeline_dry_run.py test/integration/test_review_ui_api.py test/integration/test_new_ui_routes.py test/visual/test_review_integrity.py test/visual/test_schema_review_visual.py::test_list_preview_positions test/visual/test_ui_performance_assets.py test/visual/test_human_review_modules.py test/visual/test_operator_page_modules.py
.\.venv\Scripts\python.exe -u -c "import runpy;runpy.run_path('$d/capture.py')" after settings
.\.venv\Scripts\python.exe -u -c "import runpy;runpy.run_path('$d/capture.py')" after review
.\.venv\Scripts\python.exe -u -c "import runpy;runpy.run_path('$d/confirm.py')" extra
.\.venv\Scripts\python.exe -u -c "import runpy;runpy.run_path('$d/sticky.py')" final-focus
.\.venv\Scripts\python.exe -m pytest -v --tb=short $d/test_operator.py $d/test_admin.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_review_integrity.py test/visual/test_pending_work_visual.py test/visual/test_schema_review_visual.py test/visual/test_review_validation_visual.py test/visual/test_document_work_visual.py test/visual/test_operator_feedback_visual.py test/visual/test_review_effective_settings.py test/visual/test_lookup_review_visual.py test/visual/test_admin_editor_usability.py test/visual/test_admin_governance_visual.py test/integration/test_api_edge_paths.py
.\.venv\Scripts\python.exe -m pytest -q -x --tb=short test/visual/test_review_integrity.py::test_queue_boundary_focus
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_review_integrity.py test/visual/test_review_effective_settings.py test/visual/test_schema_review_visual.py::test_list_preview_positions test/visual/test_ui_performance_assets.py test/visual/test_human_review_modules.py test/integration/test_new_ui_routes.py test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe "$d/compare.py"
.\.venv\Scripts\python.exe "$d/links.py"
.\.venv\Scripts\python.exe -m pytest -q test/tools/test_documentation_structure.py
git diff --check
git status --short
```

## Limits

Local synthetic data and Chromium only. Live regions were checked in
the browser DOM. Screen-reader speech, other browser engines, live OCR
and cloud services and a production rollout were outside this run.
