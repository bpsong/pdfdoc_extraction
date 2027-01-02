# Phase 19 acceptance review · 31 December 2026

[Requirements](prd-web-usability-and-ia.md#a19--review-accuracy-and-error-recovery) · [Checklist](tasks-web-usability-and-ia.md#phase-19--review-accuracy-and-error-recovery) · [Phase 18](uat-web-usability-and-ia-phase18.md)

**Local acceptance passed for all five findings.** The production changes are in the three
browser features and the dashboard template. No changes to processing,
storage, review ownership, timeout enforcement, permissions or API contracts
were needed. All writes used synthetic documents and disposable settings.

## Decisions

| Finding | Evidence before repair | Acceptance evidence |
| --- | --- | --- |
| OP-21 · A19.1 | Both replacements showed two identical counts. | Both original identifiers and both resulting positions are visible. Removing ABC leaves XYZ first. Removing XYZ leaves ABC first. The second SKU is explicitly empty. |
| SH-03 · A19.2 | The second Next skipped from 1–10 to 21–23 after a failed read. | Both roles requested offsets 0, 10 (503), 10, 20. Recovery with Next or Retry returned the middle page. Previous followed the same rule in reverse. Each traversal included all 23 IDs once. |
| AD-19 · A19.3 | Cancel showed saved 60 after another tab saved 45. Re-entering 60 silently restored 45. | Cancel and Escape keep the local 30, active 60, saved 45 and restart guidance. Re-entering 60 requires an explicit choice. Choosing a value sends no update. |
| SH-04 · A19.4 | Retry left focus on the body with the prior range still announced. | Enter and Space returned focus to Rows per page, then Tab reached the enabled button and Shift+Tab returned to the selector. Each successful recovery announced 11–13 of 13 or 1–10 of 13 once. |
| AD-20 · A19.5 | A failed initial read left Loading settings and 0 keys indefinitely. | The overview remains available. The settings panel says Unavailable, offers Retry, leaves Save disabled and marks the active timeout unconfirmed. Both local Retry and Refresh recover the values and key count. |

### Review and queue checks

The identifier comparisons use the editor schema and escaped text. Duplicate,
missing and long identifiers, undisplayed properties, ordinary cell changes,
tags and clearing a list were exercised. Preview sent only the comparison
request. Draft request, stored draft, reopened fields, completion request
and final rows agreed, including quantity 2 and unit price 4.50. The editor
formats the price to two places. The stored numeric value is 4.5.

Repeated failures retained Retry. A delayed response left focus in Search
when the user moved there. A superseded request did not announce its range.
Tests also covered rapid Next, sort and page-size changes in flight, a
shrinking last page, return from review and account isolation.

At 390 px the first pass reproduced a temporary toast covering Next.
The failed page and reason now appear together beside Retry. Immediate
hit testing found Retry, Next and Rows per page reachable in both roles.
After recovery the appropriate boundary button was disabled. This change
is limited to failed pagination and retry requests.

### Settings checks

After Keep my edit, the other tab saved 40. A new comparison preceded
any update. Use saved value preserved the separate page-size edit.
The final explicit save expected timeout 40 and the original page size,
and submitted only timeout 60 and page size 42. Refresh, cancellation and
choices alone produced no PUT, settings audit event or configuration version.

An initial HTTP 503 and a network interruption were tested separately.
The local guidance persisted beyond 4.5 seconds. Another failure left
Retry focused. A successful local retry focused the first setting.
Dashboard Refresh retained focus on Refresh. Each action made one settings
read. No recovery write, settings audit event or version was observed.
A later failed refresh preserved existing edits.

## Visual comparison

The local evidence index is `output/playwright/web-usability-ia/phase-19/index.md`.
Its linked PNGs, focus and geometry JSON, scripts and console logs stay local.
There are 21 matched states at each of 1366 × 768, 390 × 844, 1920 × 1080
and actual Chromium 200% zoom from 1366 × 768 (683 CSS pixels wide).
The 84 before and 84 after views cover steps 06, 07 and 11. Before the
local settings Retry existed, the equivalent recovery used dashboard Refresh.

- At the three normal sizes, step 06 has references for Phases 0, 7, 14,
  17 and 18. Steps 07 and 11 have references for 0 and every phase from
  7 through 18.
- At 200%, step 06 has equivalent captures for 17 and 18. Steps 07 and
  11 have equivalents for 9–18. The index marks absent comparisons.
  The Phase 18 audit images and matched Phase 19 before views establish
  the exact failure cases. Older screens provide layout comparisons.
- The keyboard sequence used an escaped long SKU, waited for the PDF canvas,
  checked Close at its screen coordinates, tabbed to it and returned to
  Preview Diff without manual scrolling. The four sizes passed. The narrow
  editor retained its own horizontal table scroll. No page-wide overflow
  appeared in the matched captures.

## Role journeys and regression status

Both Phase 7 journeys passed at 100% and 200% with 48 captures. The
operator uploaded a single invoice and a split document. The saved split
boundary survived reload. The mixed case showed one deliberately failed
child and one awaiting review. For each successful document, extraction
returned 70, the draft reopened at 72 and the completed value and CSV
were 75. The processing runs retained the selected pipeline version.

The administrator published a second form version, then published a
named pipeline using it. Existing consumers stayed pinned. Only the
explicitly upgraded watch folder changed assignment. The expected
global fallback warning remained separate. The audit recorded the folder
update. After sign-out, the operator saw four navigation links, no admin
search context and HTTP 403 from all eight admin destinations.

### Verification notes

The initial failing runs reproduced each defect. One selector also
matched the conflict dialog and was narrowed to the exact field name.
The first focused run expected 4.5 instead of the formatted 4.50, leaving
two reviews open and changing the next test's queue count. The corrected
group passed all 39 cases. The second group passed 25. The eight new
recovery cases and the combined 14 integrity and recovery cases passed.

The first admin journey replay stopped at the account switch because the
local script looked for login data in a test that now calls a shared helper.
Pointing the script to that fixture restored the replay. All three journey
cases passed on the rerun. A mobile measurement also needed to allow for
Retry leaving the DOM after success. Both roles then passed the hit tests.

Pyright flagged an optional test request payload. The corrected run had
zero errors and warnings. All 16 release graphs passed. The CSS build
left the committed output unchanged and reported an outdated Browserslist
database. No dependencies were changed.

The admin and API group passed all 134 cases. The additional group passed
all 93. The full suite finished in 29 minutes with **2,432 passed, 6 skipped,
1 warning and no failures**. The skips covered real Nano OCR, two live
LlamaCloud checks and three filesystem permission tests. The warning is
AnyIO's use of a deprecated pytest alias. While the full run was underway,
the final mobile assertions and test helper changes were covered separately
in the additional group. The full browser run also exercised the final UI.
All 17 documentation tests passed. The link check found no missing
targets or anchors in the guides, planning files or local evidence index.
`git diff --check` passed with line-ending notices. The pre-existing
worktree changes were preserved and nothing was staged.

**Release decision.** No open Phase 19 blocker in local testing. Deploy
the three templates and their `recovery-19` browser modules together.
The visual evidence is Chromium only. Live OCR providers, production data,
other browser engines and physical assistive technologies were outside
these checks. Focus and live-region assertions verify browser behavior
without establishing what a particular screen reader speaks.

## Commands

Run from the repository root with the repository virtual environment.
The three focused groups and the additional group cover the shared Phase 11
selection with overlapping targets run once per group. Counts overlap the
full suite and must not be added to it.

```powershell
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_review_recovery.py test/visual/test_review_integrity.py::test_retained_line_preview
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_review_recovery.py::test_cancel_timeout test/visual/test_schema_review_visual.py::test_list_preview_positions
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump human-review recovery-19
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump admin-dashboard recovery-19
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump review-queue recovery-19
npm run build:css
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_review_integrity.py::test_retained_line_preview[0-True] test/visual/test_schema_review_visual.py::test_list_preview_positions
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_review_integrity.py test/visual/test_review_recovery.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_review_recovery.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_review_integrity.py test/visual/test_schema_review_visual.py test/visual/test_review_validation_visual.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_document_work_visual.py test/visual/test_review_effective_settings.py test/visual/test_operator_feedback_visual.py test/integration/test_review_ui_api.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_pending_work_visual.py test/visual/test_admin_governance_visual.py test/services/test_admin_settings_service.py test/integration/test_pipeline_dry_run.py test/integration/test_new_ui_routes.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_review_recovery.py test/visual/test_schema_review_visual.py::test_operator_visual_login_hides_and_blocks_admin_surfaces test/visual/test_lookup_review_visual.py test/services/test_admin_settings_edge_cases.py test/integration/test_api_edge_paths.py test/visual/test_admin_editor_usability.py test/visual/test_ui_performance_assets.py test/visual/test_human_review_modules.py test/visual/test_operator_page_modules.py test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
.\.venv\Scripts\python.exe -m pytest -q test/tools/test_documentation_structure.py
git diff --check
git status --short
```

The following commands use local evidence helpers. Before captures ran
against the original build. After captures used the updated build. The
browser extension changes actual tab zoom. The local journey uses
synthetic provider responses with the application worker and SQLite.

```powershell
$d='output/playwright/web-usability-ia/phase-19'
.\.venv\Scripts\python.exe -u -c "import runpy;runpy.run_path('$d/capture.py')" before op
.\.venv\Scripts\python.exe -u -c "import runpy;runpy.run_path('$d/capture.py')" before queue
.\.venv\Scripts\python.exe -u -c "import runpy;runpy.run_path('$d/capture.py')" before admin
.\.venv\Scripts\python.exe -u -c "import runpy;runpy.run_path('$d/capture.py')" after op
.\.venv\Scripts\python.exe -u -c "import runpy;runpy.run_path('$d/capture.py')" after queue
.\.venv\Scripts\python.exe -u -c "import runpy;runpy.run_path('$d/capture.py')" after admin
.\.venv\Scripts\python.exe -u -c "import runpy;runpy.run_path('$d/mobile.py')" after queue
.\.venv\Scripts\python.exe -u -c "import runpy;runpy.run_path('$d/sticky.py')" keyboard op
.\.venv\Scripts\python.exe -m pytest -v --tb=short $d/test_operator.py $d/test_admin.py
.\.venv\Scripts\python.exe $d/compare.py
.\.venv\Scripts\python.exe $d/links.py
```
