# Phase 16 acceptance review · 29 December 2026

[Requirements](prd-web-usability-and-ia.md#a16--list-comparisons-and-integer-range-guidance) · [Checklist](tasks-web-usability-and-ia.md#phase-16--list-comparisons-and-integer-range-guidance) · [Phase 15 results](uat-web-usability-and-ia-phase15.md)

**Local acceptance passed.** OP-16 and SH-02 are closed. A16.1–A16.3
passed on the corrected build with no outstanding Phase 16 blockers.

## A16.1 · OP-16 · Preview Diff

With one tag on the invoice, changing urgent to standard previously showed
one item on both sides. The saved draft contained standard. The new
[operator example](../docs/operator/reviewing-extracted-data.md#check-repeating-lists-and-tables)
shows both the count and the changed position. The preview sent only a diff
request and kept the unsaved indicator. Reverting cleared the comparison.
The draft, reopened selector and completion agreed on standard.

List positions are compared in order. Removing the first item can change
several positions. The view makes no claim about which record moved.
Renderer tests cover duplicate values, option labels, replacements,
additions, removals, cleared lists, empty cells, escaped markup and
mixed numeric and text columns. Late responses and keyboard access to
the last comparison were checked separately.

## A16.2 · SH-02 · Whole-number limits

Quantity and Default Page Size previously prompted for a whole number
when given 9007199254740992. Both now give the safe upper bound of
9007199254740991. The same check covers Review lock timeout. The
[settings guide](../docs/admin/accounts-and-settings.md#change-application-settings)
shows the error. Existing field constraints and server rules still apply.

Tests covered both safe boundaries, values outside them, fractional
tails, exponents, ordinary invalid inputs and unfinished entries. Invalid
attempts focused the field, retained edits and sent no draft, comparison,
revalidation, completion or settings update. Quantity reopened at 3.
The page size remained 25 with no new version or audit event until the
explicit correction to 42 created one version and one event. A separate
test saved the page size and 30-minute timeout together.

## A16.3 · Visual comparisons and journeys

The [local evidence index](../output/playwright/web-usability-ia/phase-16/index.md)
contains 56 before and 56 after captures plus 48 journey views. Steps
07 and 11 have 60 standard-size references across Phase 0 and 7–15 and
21 additional zoom references from Phases 9–15. Earlier captures establish
layout and workflow context. The paired captures reproduce the new cases.

Chromium used native scrollbars at 1366 × 768, 390 × 844 and 1920 × 1080
and actual 200% tab zoom from 1366 × 768 (683 CSS pixels wide). No
page-wide overflow was measured. The line-item table scrolls horizontally
on narrow screens. Range errors stayed visible and the preview wrapped
a long unbroken value. The long-value layout case used a substituted
synthetic diff response only. The tag replacement and saves used the
application API. End reached the last comparison and Close returned focus.

Both journeys ran at 100% and 200%. The operator checks covered upload,
mixed outcomes, review, draft, completion and export. Admin checks covered
catalog navigation, named and global checks, publication, watch folder
assignments, accounts and audit. All eight admin destinations denied
operator access.

## Test record

Results overlap. The first three regression tests failed on the original
tree with the expected missing value comparison and incorrect guidance.
The 16 focused tests passed after implementation. The separate 390-pixel
error visibility test passed. The baseline capture ran four cases and
repeated two operator cases to include the long value. Four after cases,
three journey tests and two guide captures passed.

The Phase 16 group initially passed 113 of 114 checks. It caught a
capitalization change to Invoice Amount. The first full run also flagged
a changed Default Page Size summary for zero. Restoring both existing
messages left the range-specific guidance intact. All five targeted
rechecks passed. The four visual cases and three journey tests also
passed on the corrected build. The complementary group passed 131 tests.

Pyright first flagged a nullable request body in a new test. After an
explicit check it reported zero errors and warnings. All 16 asset graphs
validated, 17 documentation tests passed and the local links and
whitespace checks passed.

The first full run had 2,393 passes and one admin summary failure.
The complete rerun passed **2,394 tests** in 25m 23s with no failures.
Six tests were skipped on both runs (real Nano OCR, two live LlamaCloud
checks and three filesystem permission cases). The warning concerns
AnyIO's use of pytest's deprecated CallSpec2 alias.

## Verification commands

Run from the repository root. The capture helpers are local, ignored
files adapted from Phase 15. The before commands require the original
tree. The two regression groups cover the Phase 16 and Phase 11 test
files without running overlapping files twice.

```powershell
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_pending_work_visual.py -k "tag_preview or integer_range"
$env:SIDE='before'; .\.venv\Scripts\python.exe -m pytest -v -s --tb=short output/playwright/web-usability-ia/phase-16/test_capture.py
$env:SIDE='before'; .\.venv\Scripts\python.exe -m pytest -v -s --tb=short output/playwright/web-usability-ia/phase-16/test_capture.py -k operator
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump human-review lists-1
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump admin-dashboard lists-1
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_pending_work_visual.py test/visual/test_schema_review_visual.py test/visual/test_review_validation_visual.py -k "tag_preview or list_preview or integer or price_display or review_late_preview or unfinished"
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_pending_work_visual.py::test_integer_range_review
$env:SIDE='after'; .\.venv\Scripts\python.exe -m pytest -v -s --tb=short output/playwright/web-usability-ia/phase-16/test_capture.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short output/playwright/web-usability-ia/phase-16/test_operator.py output/playwright/web-usability-ia/phase-16/test_admin.py
$env:SIDE='after'; .\.venv\Scripts\python.exe -m pytest -v -s --tb=short output/playwright/web-usability-ia/phase-16/test_guides.py
.\.venv\Scripts\python.exe -m pytest -v undefined
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_lookup_review_visual.py test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api test/integration/test_api_edge_paths.py test/visual/test_admin_editor_usability.py test/visual/test_ui_performance_assets.py test/tools/test_documentation_structure.py test/visual/test_human_review_modules.py test/visual/test_operator_page_modules.py test/integration/test_new_ui_routes.py
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_admin_governance_visual.py test/visual/test_schema_review_visual.py::test_modular_review_editor_saves_reclaims_and_completes_synthetic_item test/visual/test_pending_work_visual.py::test_integer_range_settings test/visual/test_pending_work_visual.py::test_tag_preview
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -q test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe output/playwright/web-usability-ia/phase-16/sheet.py
.\.venv\Scripts\python.exe output/playwright/web-usability-ia/phase-16/links.py
git diff --check
git status --short
```

## Limits

Local Chromium, synthetic documents and disposable SQLite only. Other
browser engines, screen reader speech, live providers and production
infrastructure were outside this run. No deployment was performed.
No Tailwind inputs, utility classes or dependencies changed. The existing
[rollout guidance](uat-web-usability-and-ia-phase11.md#deployment-considerations)
applies to the updated review, dashboard and shared numeric modules.
