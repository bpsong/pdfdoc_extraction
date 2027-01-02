# Phase 15 acceptance review · 28 December 2026

[Requirements](prd-web-usability-and-ia.md#a15--numeric-editing-continuity-and-display-integrity) · [Checklist](tasks-web-usability-and-ia.md#phase-15--numeric-editing-continuity-and-display-integrity) · [Phase 14 results](uat-web-usability-and-ia-phase14.md)

**Local acceptance passed.** OP-14, OP-15, AD-12 and SH-01 are closed.
A15.1–A15.5 passed for both roles. The OP-14 release block is lifted.
Follow the Phase 11 rollout guidance below.

## A15.1 · OP-14 · Price accuracy

The original editor displayed 4.76 after a Source change and saved 4.759.
The updated editor keeps 4.759 visible and names Unit price, the row and
the two-place limit. Browser tests also exercised 4.754 and 5.999.
No rejected draft, preview, completion or business revalidation reached
the server. Valid 4.750 became 4.75 in the preview, draft, reopened
control and completion request. The preview now compares numeric cells
by row position and column. The earlier item counts alone concealed
changes when row counts matched. A test also checks that a three-place
field permits 4.759.

## A15.2 · OP-15 · Unfinished review entries

Previously switching Source turned 3e into a blank and the next draft
stored null. Source preferences now update visibility without rebuilding
the native inputs. Tests changed all three modes, canceled navigation,
finished the exponent to save 30 and separately saved an intentional
blank. When the browser withholds unfinished text, a row action first
asks the operator to complete or clear the entry. A pending reply kept
the live input. After an unverified response, keyboard recovery identified
an unfinished number. It cannot reconstruct digits withheld by the browser.

## A15.3 · AD-12 · Settings comparison

Two tabs compared a local 3e and a deliberate blank with a saved page
size of 42. Both previously appeared as empty quotation marks. The dialog
now distinguishes the two cases. Escape and Keep my edit preserved the
unfinished control. Use saved value adopted the remote value. None of
those actions submitted a PUT. The [admin guide](../docs/admin/accounts-and-settings.md#change-application-settings)
shows this comparison.

## A15.4 · SH-01 · Conversion precision

The editor previously accepted 3.0000000000000001 as 3 and the dashboard
stored 87 for 87.000000000000001. Neither input now passes validation.
The comparison ignores insignificant zeros and accounts for exponents
before accepting the browser's numeric representation. An apparent return
to the saved integer remains protected. Rejected settings left page size
25 with no new versions or audit events. The other tab's update to 42
created exactly one version and one event. A separate test saved 8.70e1
as 87.

## A15.5 · Visual and journey evidence

The [local evidence index](../output/playwright/web-usability-ia/phase-15/index.md)
links the synthetic views and identifies the earlier comparison states.
Steps 07 and 11 use Phase 0 and 7–14 references at 1366 × 768, 390 × 844
and 1920 × 1080, with available Phase 9–14 zoom references. Chromium
used native scrollbars at actual 200% zoom from 1366 × 768, an effective
width of 683 CSS pixels. Phase 15 supplied the matched precision and
unfinished states. No measured page-wide overflow. The line-item table
and long preview scroll within their panels. At 200% zoom, reaching the final
price requires scrolling. The preview panel has a keyboard focus target
and an accessible name. End reaches the last price and Close returns focus.

The index covers 144 current captures (44 before, 52 after and 48 journey
views), 54 earlier standard-size comparisons and 18 zoom references.

The operator journey saved and reopened 72, completed at 75 and verified
the single export for each reviewed document. It covered split results
with a failed child and a child awaiting review. Admin checks covered
keyboard catalog access, separate global and named checks, publication,
preserved assignments until an explicit folder edit, accounts and audit.
The operator was denied access to all eight admin destinations.

## Test record

Focused counts overlap the full suite.

| Check | Result |
| --- | --- |
| Initial regressions | All four failed before implementation |
| First fix | Three passed. Preview still showed only row counts |
| Numeric browser checks and business validation | 10 passed after preview correction |
| Modules and routes | 53 passed |
| Settings and API | 32 passed |
| Journeys | 3 passed at 100% and 200% |
| Final keyboard and preview checks | 11 passed |
| Review and API | 109 passed |
| Editors, assets and documentation | 46 passed |
| Matched visual checks | 4 passed after changes, then both operator checks passed again after keyboard changes |
| Final full suite | 2,389 passed, 6 skipped, 1 warning in 24m 07s. No failures or teardown errors |
| Static and documentation checks | Pyright reported zero errors and warnings. CSS built, 16 asset graphs validated, 17 documentation tests passed, local links and whitespace checked |

The first full run had 2,388 passes and six skips. Chromium reported
two `ERR_NETWORK_CHANGED` resource failures during admin form setup in
`test_reuse_checks_survive_form_edits_only_for_same_task`. The initial
title stayed blank and the console check also failed at teardown. The
test passed in the editor group and on its own. The full command was
repeated separately on the final changes.

The six skips cover real Nano OCR, two live LlamaCloud checks and three
filesystem permission cases. The warning concerns AnyIO's use of the
deprecated pytest CallSpec2 alias.

The initial admin capture needed a fresh read in tab B because the original
bug had already changed the page size in tab A. The corrected setup
reproduced both comparisons at both zoom levels. The CSS build reported
outdated Browserslist data.

## Verification commands

From the repository root. The version bumps record implementation steps.
The original four-case subset ran before implementation and again before
the row preview was expanded.

```powershell
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_pending_work_visual.py -k "precision or unfinished or price_display"
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump human-review precision-1
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump admin-dashboard precision-1
npm run build:css
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_pending_work_visual.py test/visual/test_review_validation_visual.py -k "precision or unfinished or price_display or integer"
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_pending_work_visual.py test/visual/test_review_validation_visual.py test/visual/test_schema_review_visual.py -k "precision or unfinished or price_display or integer or review_late_preview"
.\.venv\Scripts\python.exe -m pytest -q test/visual/test_human_review_modules.py test/visual/test_operator_page_modules.py test/integration/test_new_ui_routes.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_pending_work_visual.py test/visual/test_schema_review_visual.py test/visual/test_lookup_review_visual.py test/integration/test_review_ui_api.py test/visual/test_review_validation_visual.py
.\.venv\Scripts\python.exe -m pytest -v test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api test/integration/test_api_edge_paths.py test/visual/test_admin_governance_visual.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_admin_editor_usability.py test/visual/test_ui_performance_assets.py test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_admin_editor_usability.py::test_reuse_checks_survive_form_edits_only_for_same_task
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
git diff --check
git status --short
.\.venv\Scripts\python.exe -m pytest -q test/tools/test_documentation_structure.py
```

Local captures used ignored Phase 15 helpers adapted from Phase 14.
The before commands ran on the original tree.

```powershell
$d = 'output/playwright/web-usability-ia/phase-15'
$env:SIDE='before'; .\.venv\Scripts\python.exe -m pytest -vs --tb=short $d/test_capture.py
$env:SIDE='before'; .\.venv\Scripts\python.exe -m pytest -vs --tb=short $d/test_capture.py -k admin
$env:SIDE='after'; .\.venv\Scripts\python.exe -m pytest -vs --tb=short $d/test_capture.py
$env:SIDE='after'; .\.venv\Scripts\python.exe -m pytest -vs --tb=short $d/test_capture.py -k operator
.\.venv\Scripts\python.exe -m pytest -v --tb=short $d/test_operator.py $d/test_admin.py
.\.venv\Scripts\python.exe $d/sheet.py
.\.venv\Scripts\python.exe $d/links.py
```

## Limits and rollout

The checks used disposable SQLite state, synthetic documents and local
Chromium. No production gateway, live provider, other engine or screen
reader speech was tested. Numeric checks operate on browser input strings.
They cannot restore digits already lost by another client or previously
rounded in storage. API payload shapes and business rules remain unchanged.
The existing [Phase 11 rollout guidance](uat-web-usability-and-ia-phase11.md#deployment-considerations)
and [Phase 13 timing limitations](uat-web-usability-and-ia-phase13.md#limits-and-rollout)
still apply. No deployment was performed.
