# Phase 4 navigation and document work

23 December 2026 · [Checklist](tasks-web-usability-and-ia.md) · [Phase 0](uat-web-usability-and-ia-phase0.md) · [55 local screenshots and measurements](../output/playwright/web-usability-ia/phase-4/index.md)

## Comparison

The Phase 0 comparison was necessary because navigation, upload controls, batch discovery and queue layout all changed. Chromium used native scrollbars, a disposable SQLite server, synthetic PDFs and the three published choices from the baseline fixture. Values below are vertical positions in CSS pixels from the top of the viewport before scrolling.

| Target | 1366 × 768 | 390 × 844 | 1920 × 1080 |
| --- | --- | --- | --- |
| Start processing | 957 → 583 | 1369 → 1003 | 933 → 559 |
| Second filename | 764 → 288 | 1534 → 549 | 764 → 288 |

- **A4.1 passed.** [Admin](../output/playwright/web-usability-ia/phase-4/1366/admin-expanded.png) has twelve destinations. [Operator](../output/playwright/web-usability-ia/phase-4/1366/operator-icons.png) has four. The operator received 403 on all eight admin page links. Checked sign-in, sign-out, keyboard focus, distinct icon paths, accessible names, current location and saved desktop preference. On narrow screens the menu opens over the page. Escape returns focus to the toggle without changing the desktop preference.
- **A4.2 passed.** The [selected version, file count and action](../output/playwright/web-usability-ia/phase-4/1366/02-ready.png) fit the laptop screen. Enter and Space opened file selection and choosing the same PDF twice left one file. A [21-file selection](../output/playwright/web-usability-ia/phase-4/390/02-limit.png) disabled submission at the 20-file fixture limit. Transfer progress, cancellation and lost-response receipt recovery passed. Narrow users still scroll vertically to Start processing.
- **A4.3 passed.** [Recent Batches](../output/playwright/web-usability-ia/phase-4/1366/03-reports.png) precedes metrics. The filename opens processing. Task history opens a separate dialog. Checked focus after polling and Escape, plus direct entry, batch returns from split and extraction, and the reports link when extraction had no batch ID. A query parameter could not supply a missing ID. Long filenames and history headings wrap. The detailed task table inside [narrow history](../output/playwright/web-usability-ia/phase-4/390/03-history.png) retains local horizontal scrolling.
- **A4.4 passed.** [Claimed invoice](../output/playwright/web-usability-ia/phase-4/390/06-claimed.png) and [manual split](../output/playwright/web-usability-ia/phase-4/390/06-split.png) group the document, action, ownership and reason without sideways scrolling. Verified search restoration, new claim state, account mismatch rejection, history, sorting, page size, clear filters and separate empty messages. The temporary return context uses tab storage, is scoped to the signed-in account and is consumed on return. Leaving the review area clears it. With storage disabled the queue still loads with default filters.

No page-level horizontal overflow was measured in the captured states. Browser interception supplied the empty queue and manual split row for screenshots. The direct-entry regression also removed the batch ID from a synthetic extraction response. The real fixture handled the filtered list, claim, reports and return paths. No live provider was used.

## Verification commands

```powershell
foreach ($name in 'review-queue','reports','split-results','extraction-results','failures','watch-folders') { .\.venv\Scripts\python.exe -m tools.frontend_release_check bump $name work-1 }
npm run build:css
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_document_work_visual.py test/visual/test_schema_review_visual.py::test_operator_visual_login_hides_and_blocks_admin_surfaces test/visual/test_operator_feedback_visual.py::test_compact_numbered_upload
.\.venv\Scripts\python.exe -m pytest -v test\visual\test_app_icons.py test\visual\test_operator_page_modules.py test\visual\test_operator_feedback_visual.py test\visual\test_frontend_phase8.py test\visual\test_schema_review_visual.py
.\.venv\Scripts\python.exe -m pytest -v test\integration\test_new_ui_routes.py test\integration\test_reports_api.py test\integration\test_admin_routes.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_document_work_visual.py test/visual/test_operator_page_modules.py test/visual/test_ui_performance_assets.py test/visual/test_watch_folder_management_visual.py test/integration/test_watch_folder_management_api.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short output/playwright/web-usability-ia/phase-4/test_capture.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short output/playwright/web-usability-ia/phase-4/test_guide.py
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
git diff --check
```

The required groups passed 45 visual and frontend tests and 45 integration tests. The additional group passed 20, including seven repeated module tests, for 103 distinct repository tests. The two local capture checks passed separately. Earlier runs exposed an incorrect asset assertion and a resize test that changed the sidebar class directly. The final runs used the corrected version expectations and the actual navigation buttons. The CSS build and all 16 release graphs passed. Pyright reported zero errors and warnings. Whitespace checks passed. Browserslist reported stale data and AnyIO emitted a pytest deprecation warning. The full repository suite was not run.

The capture scripts, logs and indexed evidence are ignored local files. Updated maintained images show the pipeline selector, queue filters and an annotated administrator menu. Guide text updated in `docs/README.md`, `docs/operator/troubleshooting.md`, `docs/admin/validation-and-audit.md`, `docs/operator/submitting-documents.md`, `docs/admin/task-guide.md`, `docs/operator/monitoring-and-results.md`, `docs/operator/reviewing-extracted-data.md`, `docs/admin/first-invoice.md`, `docs/operator/README.md`, `docs/admin/README.md`, `docs/admin/managing-review-forms.md`, `docs/admin/configuring-extraction.md`, `docs/operator/quick-start.md`, `docs/admin/managing-pipelines.md`, `docs/admin/managing-watch-folders.md`, `docs/admin/accounts-and-settings.md`, `docs/admin/archiving-and-retention.md`, `docs/admin/quick-start.md` and `docs/operator/assets/operator-desk-guide.html`.
