# Phase 5 — Editing, publication and watch folders

23 December 2026 · Admin · Playwright Chromium with native scrollbars · Disposable SQLite fixtures

[Phase 0](uat-web-usability-and-ia-phase0.md) · [Local screenshot pairs and measurements](../output/playwright/web-usability-ia/phase-5/index.md) · [Checklist](tasks-web-usability-and-ia.md)

## Comparison

| Audit case | Phase 0 | Phase 5 |
| --- | --- | --- |
| 12 · Pipelines | Maintenance preceded the selected task. The gate listed five technical differences. | Draft actions appear at y=303 and the step selector at y=497 on both desktop sizes. Maintenance starts closed. The gate explains one missing table and four columns and retains all five paths. Unknown coverage remains explicit. |
| 13 · Review Forms | Search said “schemas” and revision labels were abbreviated. | Search names review forms. Shared shows draft r2, published v1 and historical use in two pipelines. Selecting the table from Consumer-A draft r3 marks the form unsaved. Undo removes the addition and Return restores the gate. Standalone editing and selective reuse also passed. |
| 14 · Publication | Five differences appeared despite successful validation. | The validated draft says Ready to publish. Confirmation identifies the advisory, shows the paths and keeps technical changes available. The blocking case disables publication. |
| 15 · Watch Folders | Enabled could appear alongside stale or absent activity. Narrow badges split words. | Intake, assignment, version, last scan, health and last intake have separate labels. Cards replace the narrow table. The older assignment shows v1 with v2 available and opens on v1. Closing the drawer restores Edit focus. |

At 390 × 844 the stacked template places draft actions at y=727 and the step selector
below the fold at y=1598. The focused step and form title cleared the sticky
controls. At 1366 × 768 and 1920 × 1080 the narrow sample pane was 348 pixels
wide. On the phone it fit 183 pixels. ArrowRight moved the 576-pixel table
inside the pane in every case. No capture had page-level horizontal overflow.
The long pipeline name exposed a split intake label at 1366. A regression
check now measures the rendered text rectangles at all three widths.
Against white, the health, issue and update text colors have contrast ratios
of 6.73:1, 8.31:1 and 5.34:1 respectively. The Edit focus outline is visible
in the narrow row capture.

The scanner cases use controlled list responses for stale, never scanned,
paused, inaccessible and older assignments against real fixture version IDs.
The blocked screenshot injects a validation error. These captures exercise
presentation. The following release and cancellation checks use the real
application against temporary data.

## Preservation

Publishing Shared v2 left Consumer-A and Consumer-B using Shared v1.
Only Consumer-A was then upgraded explicitly. Consumer-B, the folder binding,
the existing document and open review kept their prior versions.
Closing archive, escaping cleanup confirmation and dismissing reset left
pipeline status, draft revision and hash, assignments and batch count unchanged.
The closed dialog was hidden and focus returned to each dialog opener.

## Verification commands

The three repository test commands passed 49, 6 and 71 tests respectively
(126 distinct tests). The local capture check uses an ignored harness in the
evidence directory. CSS built, 16 release graphs passed and Pyright reported
zero errors or warnings. The build warned about old Browserslist data and
pytest reported an AnyIO deprecation. The full suite and live providers were
outside this focused run.

```powershell
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump watch-folders editors-1
npm run build:css
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v test\visual\test_admin_editor_usability.py test\visual\test_admin_field_comparison.py test\visual\test_schema_editor_regressions.py test\visual\test_pipeline_cleanup_visual.py test\visual\test_watch_folder_management_visual.py
.\.venv\Scripts\python.exe -m pytest -v test\integration\test_versioned_pipeline_phase13.py test\integration\test_versioned_admin_pages.py test\integration\test_admin_release_preservation.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_admin_clarity_visual.py test/visual/test_pipeline_metadata_visual.py test/visual/test_pipeline_controller_modules.py test/visual/test_schema_editor_modules.py test/visual/test_operator_page_modules.py test/visual/test_ui_performance_assets.py test/integration/test_watch_folder_management_api.py test/integration/test_new_ui_routes.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short output/playwright/web-usability-ia/phase-5/test_capture.py
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
git diff --check
```
