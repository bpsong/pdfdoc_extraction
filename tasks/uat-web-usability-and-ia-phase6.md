# Phase 6 — Settings, passwords and administrative history

23 December 2026 · Admin · Playwright Chromium with native scrollbars

[Phase 0](uat-web-usability-and-ia-phase0.md) · [36 screenshots and 12 baseline views](../output/playwright/web-usability-ia/phase-6/index.md) · [Task list](tasks-web-usability-and-ia.md)

## Comparison

| Audit case | Phase 0 | Phase 6 |
| --- | --- | --- |
| 11 · Overview & Settings | The Save button preceded the fields, which started at y=766 on the laptop. | Edit settings moves keyboard focus to the editable section. Save Settings follows the fields at y=696 after the jump on laptop. On mobile, scroll through the stacked fields to reach Save. Display and Review lock timeout (minutes) are explicit. Global configuration history and named pipeline counts are separate. The long source wraps independently of the draft badge. |
| 18 · Account Passwords | The password forms omitted the effect on active sessions. | Both forms explain the admin verification. Changing admin signs out the current session and every other admin session. Changing operator signs out operator sessions and leaves admin signed in. Tab reached the matching button on both cards. |
| 19 · Admin Audit Log | Same-minute events shared an ambiguous admin target. Details required sideways scrolling. | Invoices and Receipts appear with distinct binding IDs and the same readable action before selection. The actor remains separate. Unknown actions retain their codes and missing targets say Target unavailable. Details focuses the panel, Raw event record expands on demand and Back to event restores keyboard focus. |

Widths are scroll width / available width in CSS pixels. No page-wide horizontal
overflow occurred across the 36 captures at 390 × 844, 1366 × 768 or 1920 × 1080.

| Surface | Phase 0 | Phase 6 |
| --- | ---: | ---: |
| Narrow overview | 484 / 375 | 375 / 375 |
| Narrow password page | 381 / 375 | 375 / 375 |
| Narrow audit page | 483 / 375 | 375 / 375 |
| Narrow audit table | 768 / 381 | 249 / 249 |
| Laptop audit table with detail | 768 / 707 | 707 / 707 |

## Verification and scope

The browser used temporary SQLite and YAML fixtures. The summary response
substituted only a long synthetic source path. Test audit records used a fixed
synthetic minute and enough older records for pagination. The settings and
audit requests used the real local services.

- The settings reader now uses its dashboard workspace. The service respects
  the deployed provider's read-only snapshot so it can complete the existing
  save and audit sequence. No changes were made to the allow-list or validators.
- Each width changed only Default Page Size. A fresh read confirmed persistence
  and one additional settings event. Zero retained the entered value for
  correction, named the field in the error and left storage and event count unchanged.
- Password screenshots used empty fields. Service tests exercised verification,
  password rules and target session invalidation. No live credentials were changed.
- Previous, Next, an empty actor filter and Clear worked. The expanded record
  matched the API response and browsing left the event list unchanged. The
  summary uses existing authorized fields, omitting parent directories.
  No additional queries for target data, permission changes or audit schema changes were introduced.

## Verification commands

The repository runs passed 47, 1 and 42 tests respectively. The local capture
harness repeated the browser journey and saved images and measurements.
CSS built, 16 frontend release graphs passed and Pyright reported zero errors or warnings. Browserslist reported outdated
data and AnyIO emitted a pytest deprecation warning. The full repository suite
and live provider checks were not run.

```powershell
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump admin-dashboard governance-1
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump admin-audit governance-1
npm run build:css
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v test\visual\test_admin_label_clarity.py test\visual\test_sliding_session.py test\integration\test_admin_routes.py test\integration\test_new_ui_routes.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_admin_governance_visual.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_operator_page_modules.py test/visual/test_ui_performance_assets.py test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/services/test_user_authentication.py test/visual/test_schema_review_visual.py::test_operator_visual_login_hides_and_blocks_admin_surfaces test/core/test_configuration_boundaries.py test/integration/test_api_edge_paths.py::test_admin_endpoint_success_and_error_translation test/integration/test_api_edge_paths.py::test_remaining_admin_and_document_route_error_branches
.\.venv\Scripts\python.exe -m pytest -v --tb=short output/playwright/web-usability-ia/phase-6/test_capture.py
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
git diff --check
```
