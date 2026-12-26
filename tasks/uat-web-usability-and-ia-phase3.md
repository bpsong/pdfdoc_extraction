# Phase 3 validation and task catalog

23 December 2026 · [Checklist](tasks-web-usability-and-ia.md) · [Phase 0](uat-web-usability-and-ia-phase0.md) · [31 local screenshots](../output/playwright/web-usability-ia/phase-3/index.md)

## Comparison

Chromium ran with native scrollbars against the disposable admin fixture and synthetic SQLite data. Phase 0 steps 14, 16 and 17 warranted repeat testing because the source labels, result layout, tab order and focus all changed.

| Check | Phase 0 | Phase 3 |
| --- | --- | --- |
| Named and global checks | The global fallback appeared as a pipeline draft error. | [Consumer-A v1 r3 validated](../output/playwright/web-usability-ia/phase-3/1366/14-validated.png) with five advisory differences. The [active global fallback](../output/playwright/web-usability-ia/phase-3/1366/17b-global.png) independently reported one missing extraction task. |
| Active config.yaml | Page widths exceeded the available space by 74 px on laptop and 140 px on narrow. | Three errors. Source, outcome and counts fit across all widths. |
| Global fallback | Page overflow was 95 px on laptop and 152 px on narrow. | Page scroll width and available width matched at 1351, 375 and 1920 px respectively for laptop, narrow and desktop. The first message began at y=366, 718 and 366 px. [Narrow result](../output/playwright/web-usability-ia/phase-3/390/17b-global.png) |
| Saved global draft | No separate source label. | A controlled saved model took priority over the active model. One warning passed with warnings. The [long path](../output/playwright/web-usability-ia/phase-3/390/17e-path.png) wrapped inside the result. |
| Catalog | Tab skipped the result or focused the scroll region. | Search, category, status, [Manual Split](../output/playwright/web-usability-ia/phase-3/390/16c-tab.png), Enter or Space, detail heading, Tab, [Open pipeline editor](../output/playwright/web-usability-ia/phase-3/390/16d-detail.png), Enter. Pointer and keyboard produced identical details. Stored revisions and content hashes were unchanged. The narrow table retains local horizontal scrolling for technical columns. |

The first narrow pass placed the error message at the bottom edge. Shorter guidance and tighter spacing brought it fully into view. Two columns of catalog counts also made the focused task fully visible.

The live fixture supplied active config, the blocked fallback, the named draft, review forms and pasted YAML. Browser interception supplied the saved draft, long warning, delayed response, malformed response and HTTP 503. Loading and unavailable checks clear counts and earlier findings. A late response could not replace a newer result. The redaction test checked raw details and operator access. No production data or external service was used.

## Verification commands

```powershell
foreach ($name in 'config-validation','task-catalog') { .\.venv\Scripts\python.exe -m tools.frontend_release_check bump $name checks-1 }
npm run build:css
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v test\visual\test_admin_label_clarity.py test\visual\test_config_validation_security_visual.py test\visual\test_configuration_boundaries_visual.py
.\.venv\Scripts\python.exe -m pytest -v test\integration\test_config_validation_api.py test\integration\test_admin_pipeline_config_api.py test\integration\test_versioned_admin_route_matrix.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_validation_catalog_visual.py test/visual/test_operator_page_modules.py test/visual/test_ui_performance_assets.py test/integration/test_new_ui_routes.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short output/playwright/web-usability-ia/phase-3/test_capture.py
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
git diff --check
```

All 79 repository tests (5 + 23 + 51) and the separate capture passed. The CSS build, 16 release graphs, Pyright and whitespace checks passed. Browserslist reported stale data and AnyIO emitted a pytest deprecation warning.

The three repository groups cover visual and access checks, API contracts, and browser, asset and routing regressions. The capture script and screenshots are local ignored artifacts and require the Phase 0 harness. The full repository suite and live provider checks were outside this UI verification run.
