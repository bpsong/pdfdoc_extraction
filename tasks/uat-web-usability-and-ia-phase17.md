# Phase 17 acceptance review · 30 December 2026

[Requirements](prd-web-usability-and-ia.md#a17--settings-effectiveness-and-review-editing-accessibility) · [Checklist](tasks-web-usability-and-ia.md#phase-17--settings-effectiveness-and-review-editing-accessibility) · [Phase 16 results](uat-web-usability-and-ia-phase16.md)

**Local acceptance passed.** AD-13, AD-14, AD-15, OP-17 and OP-18
are closed. The restart and recovery checks lift the AD-13 release block.
No deployment or production restart was performed.

## AD-13 and AD-14 · Review availability and effective settings

The original restart probe returned HTTP 500 when the saved timeout was
9999999999 minutes. Seven new regression cases failed on the original
build. Two existing rejection cases, zero and negative values, passed.

The chosen limit is 525600 minutes (365 days). It bounds an unattended
claim to a year and keeps expiry arithmetic safely within the supported
date range. Setup with an invalid duration falls back to the existing
60-minute default. The administrator can correct an oversized saved value.
The browser rejects invalid entries locally. Both settings writers check
the duration before publishing changes. API and service tests exercised
mixed patches, fractions, unsupported integers and unchanged storage.
Claim tests also cover 1 minute, the maximum, renewal, ownership conflicts,
expired claims, release and atomic rollback.

The restart test kept the same temporary files and SQLite database across
four server starts. It measured the difference between locked_at and
expires_at on a new operator claim each time.

| State | Active minutes | Saved minutes | New lock | HTTP |
| --- | ---: | ---: | ---: | ---: |
| Saved 30 from 60 | 60 | 30 | 60 min | 200 |
| Restarted | 30 | 30 | 30 min | 200 |
| Started with legacy 9999999999, then saved 45 | 60 | 45 | 60 min | 200 |
| Restarted after correction | 45 | 45 | 45 min | 200 |

The first lock retained its original timestamps after restart. Reload,
a second tab, refresh and reversion confirmed when the reminder appears
and clears. See the [admin guide](../docs/admin/accounts-and-settings.md#change-application-settings).

## AD-15 · Review Queue

The original fresh queue used 25 even after saving 10. Both roles now
start with the saved preference. The filtered 13-document case showed
1–10 then 11–13 with matching request limits and offsets. Choosing 50
and returning from a review restored that selection and the search.
After completing the last three reviews at size 10, the queue returned
to 1–10 of 10. A custom size of 42 was selectable, 150 displayed the
existing cap of 100 and an unset preference yielded 25. New operator
sessions used 10 on all four server starts. Only the effective page
size is included in the operator page.

## OP-17 and OP-18 · List editing

Before implementation, adding or removing rows left focus on the page
body. Keyboard checks exercised Enter, Space, Tab and Shift+Tab on tags
and table rows, skipping the read-only SKU. Removal kept focus on the
next or previous entry and returned to Add when the list became empty.
The removal buttons include their list and current position.

Removing urgent from two tags left standard at position 1. The preview
now states the resulting order and identifies the vacated position.
Draft submission, reopening and completion agreed on standard. The
[operator guide](../docs/operator/reviewing-extracted-data.md#check-repeating-lists-and-tables)
shows the comparison. Positions do not establish row identity.

## Visual comparisons

The [local index](../output/playwright/web-usability-ia/phase-17/index.md)
contains 40 before and 44 after views, 48 journey views and 20 restart
views, plus detail captures. The second queue page was unavailable at
the original 25-row default. The visual queue had 14 rows including
existing fixture items. The separate filtered regression used exactly 13.

Steps 07 and 11 use Phase 0 and 7–16 references. Step 06 has comparable
queue views in Phases 0, 7 and 14. Missing historical equivalents are
marked in the index. Matched Phase 17 captures cover the new states.
Chromium used 1366 × 768, 390 × 844, 1920 × 1080 and actual 200% tab zoom
from 1366 × 768. No page-wide overflow was measured. The narrow table
uses local scrolling. End reached the last comparison and Close restored
focus. Blank zoom captures were discarded and replaced using Chromium's
native screenshot command. Both journeys passed at 100% and 200%,
including operator review and export, admin publication and assignments,
account switching, permissions and audit history.

## Test record

Counts overlap. Initial service testing exposed an internal negative
override used to simulate expiry. The correction bounds configured
timeouts while retaining the internal test override. Two route tests
needed initialized temporary settings tables. Their reruns passed.
The service and new regression group passed 48 tests. The additional
route, asset and extended browser group passed 50. Four baseline and
four after capture cases, three journeys and the guide capture passed.

The 135-test browser group initially passed 134. One test selected an
unqualified Remove button after the actions gained row-specific names.
The first full run had that same failure and 2,406 passes. All seven
review-validation cases passed with the revised locator. The separate
lookup, API, editor and documentation group passed 56 tests.

The full rerun finished in 25m 59s with **2,407 passed, 6 skipped and
1 warning**. The skips were real Nano OCR, two live LlamaCloud checks
and three filesystem permission cases. AnyIO uses the deprecated pytest
CallSpec2 alias. Pyright reported zero errors and warnings. The CSS build
succeeded with a Browserslist data warning. All 16 release graphs, 17
documentation tests, local links and whitespace checks passed.

## Verification commands

Run from the repository root. The local capture and restart helpers
are ignored evidence files. Baseline commands used the original build.

```powershell
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_review_effective_settings.py
$env:SIDE='before'; .\.venv\Scripts\python.exe -m pytest -v -s --tb=short output/playwright/web-usability-ia/phase-17/test_capture.py
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump human-review effective-1
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump review-queue effective-1
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump admin-dashboard effective-1
npm run build:css
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_review_effective_settings.py test/visual/test_schema_review_visual.py::test_list_preview_positions
.\.venv\Scripts\python.exe -m pytest -v test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/services/test_review_service.py test/services/test_review_service_branches.py test/integration/test_review_ui_api.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api test/integration/test_admin_review_split_settings_api.py
.\.venv\Scripts\python.exe -m pytest -v test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/services/test_review_service.py test/services/test_review_service_branches.py test/integration/test_review_ui_api.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api test/integration/test_admin_review_split_settings_api.py test/visual/test_review_effective_settings.py
.\.venv\Scripts\python.exe -m pytest -v undefined
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_review_effective_settings.py test/visual/test_ui_performance_assets.py test/integration/test_new_ui_routes.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_lookup_review_visual.py test/integration/test_api_edge_paths.py test/visual/test_admin_editor_usability.py test/tools/test_documentation_structure.py
$env:SIDE='after'; .\.venv\Scripts\python.exe -m pytest -v -s --tb=short output/playwright/web-usability-ia/phase-17/test_capture.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short output/playwright/web-usability-ia/phase-17/test_operator.py output/playwright/web-usability-ia/phase-17/test_admin.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short output/playwright/web-usability-ia/phase-17/test_docs.py
.\.venv\Scripts\python.exe -c "import runpy; runpy.run_path('output/playwright/web-usability-ia/phase-17/restart.py')"
.\.venv\Scripts\python.exe output/playwright/web-usability-ia/phase-17/sheet.py
.\.venv\Scripts\python.exe output/playwright/web-usability-ia/phase-17/links.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_review_validation_visual.py
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
.\.venv\Scripts\python.exe -m pytest -q test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m pytest -v
git diff --check
git status --short
```

## Limits

Local synthetic data and Chromium only. The review did not include other
browser engines, screen reader speech, live providers or a production
deployment. Preserve work before reloading old browser tabs. Coordinate
restarts with IT and verify the active timeout on each service instance.
