# Phase 8 — Usability stabilization and regression closure

24 December 2026 · Windows · Chromium · disposable SQLite fixtures

[Acceptance criteria](prd-web-usability-and-ia.md#a8--usability-stabilization-and-regression-closure) · [Checklist](tasks-web-usability-and-ia.md#phase-8--usability-stabilization-and-regression-closure) · [Phase 0](uat-web-usability-and-ia-phase0.md) · [Phase 7](uat-web-usability-and-ia-phase7.md) · [Local visual index](../output/playwright/web-usability-ia/phase-8/index.md)

## Findings and results

**A8 passed.** All six functional findings and three terminology issues passed the targeted checks. The final regression run had no failures.

| Requirement | Reproduced before the change | Verified after the change |
| --- | --- | --- |
| A8.1 · OP-01 | A preview of 72 arrived after entering 75 and still appeared. | The late response stayed hidden. A fresh preview compared 70 with 75. No draft request occurred. |
| A8.2 · OP-02 | After a temporary save failure, returning to the original or saved amount left **Save failed** visible. | Restoring 70 showed **No changes**. Restoring saved 72 showed **Draft saved**. Another dirty field retained protection. A claim conflict remained visible, and leaving with lookup proposals prompted for confirmation. |
| A8.3 · OP-03 | The Uploaded stage reported a failed source in addition to its two failed children. | The banner and stage counted two failed children. The source retained **Split succeeded**. A genuine separate source failure was counted. The mixed fixture retained 79% progress. |
| A8.4 · AD-01 | Refresh changed 87 back to 25 without warning. | Refresh retained 87 and the unsaved indicator. A delayed response preserved the edited field and focus. The server retained 25 and the audit count stayed unchanged until an explicit save stored 87 and produced one update. |
| A8.5 · AD-02 | Changing pasted text left the previous six findings visible. | Text, Strict mode and Import checks each invalidated pending and completed results. Counts, rows and raw content cleared. A superseded reply could not replace newer results. Editing the paste area left the selected global check intact. |
| A8.6 · AD-03 | A syntax error and HTTP 503 both advised retry. | HTTP 400 for malformed input or a list root showed YAML correction guidance. The entered text remained editable. HTTP 503 retained retry guidance. Retrying returned the fixture's actual blocking findings. Synthetic markers stayed out of diagnostic text. |
| A8.7 · IA-01–03 | Username, watch bindings and Non-secret Settings appeared in the affected views. | The account picker, publication confirmation and editable section use **Account**, **Watch Folders** and **Application settings**. Admin remains the initial choice. Keyboard cancellation returned focus to Publish. |

## Visual and end-to-end verification

[Local comparisons](../output/playwright/web-usability-ia/phase-8/index.md) include 42 earlier images, 100 before and 108 after captures, 48 role journey images and 12 additional manual split images. The index links the original files. Phase 0 and Phase 7 were left intact. The local scripts and images are ignored by Git.

- Compared steps 01, 04, 05, 07, 11, 14 and 17 across the three releases at 1366 × 768, 390 × 844 and 1920 × 1080. The comparison is by task and state. IDs, times, amounts, settings and scroll positions differ between fixtures. Phase 8 adds matched negative cases absent from the earlier releases.
- Repeated the affected paths at 200% Chromium tab zoom in a temporary profile. The 1366 × 768 viewport measured 683 × 384 CSS pixels. Native scrollbars left 675 pixels available on scrolling pages and 375 at phone width. No measured page exceeded its available width. Long JSON lines and wide line items scroll within their panels. Short viewports require vertical scrolling.
- The [contrast check](../output/playwright/web-usability-ia/phase-8/contrast.json) found a 3.49 to 1 ratio on the small Uploaded summary. Increasing its text contrast brought it to 6.47 to 1. All 19 sampled text and focus colors passed the targeted checks. The named raw-details region received Tab focus, scrolled with the keyboard and returned focus to the disclosure with Shift+Tab. Verified status and alert markup and visible updates. No screen reader certification is implied.
- The operator submitted ordinary and split PDFs, recovered a lost upload response, opened batch history, saved 72, reopened it and completed at 75. The worker resumed with the pinned version and exported 75. The deliberate mixed failure remained recorded.
- For a controlled comparison the all-failed replay changes document statuses in the mixed fixture and preserves its earlier task history. The separate **Manual split** images show the worker-generated outcome with both child extractions deliberately failing. The parent inherited the failed aggregate in SQLite. The diagram, queue and results presented two failures and the successful split consistently, including at 100% progress.
- The admin checked a named draft and the blocked global fallback, published a shared form, updated one consumer and changed only the chosen folder after separate confirmation. Existing review and document assignments stayed intact. After sign-out the operator had four destinations, no inherited queue search and HTTP 403 on all eight direct admin pages.

The application changes are confined to templates, JavaScript and styling. Refresh preserves local settings edits on the current page. Leaving the page still requires an explicit save to keep changes. Configuration input errors use safe guidance instead of reproducing parser messages. No production database, external OCR provider, active folder or live customer document was used.

## Verification commands

The first full run collected the earlier sign-in test and reported 2,307 passes, one failure and six skips. The final run with the corrected selector passed **2,308 tests with six skips** in 14 minutes 35 seconds. One AnyIO warning concerned the deprecated pytest CallSpec2 alias. The skips covered a real Nano OCR scan, two opt-in LlamaCloud tests and three permission-dependent filesystem tests on Windows. The logs are `full8.txt` and `full8final.txt`. Git diff checks passed with line-ending notices. No changes were staged or committed.

The [six focused commands](tasks-web-usability-and-ia.md#phase-8-verification-commands) passed 32, 47, 7, 14, 27 and 23 tests respectively, for 150 passes. Additional overlapping module and integration checks passed 108 tests. The CSS rebuild left the generated file byte-for-byte unchanged and reported an outdated Browserslist dataset. All 16 feature graphs passed. Pyright reported zero errors and zero warnings.

The delayed preview and refresh tests first needed Playwright route callbacks wrapped in functions. They then failed for the intended reasons on the original application alongside the other regressions. The keyboard scroll test initially used an evaluation method blocked by the existing content security policy. It now asserts the element's scroll position directly. The final account handoff uses the combobox role and accessible name. Both handoff tests passed on rerun.

### Local commands and evidence

Use PowerShell at the repository root. The local harnesses reuse the synthetic fixtures and login helper from earlier phases. The before command documents the pre-change run. Running it again with the current code would replace that evidence.

```powershell
.\.venv\Scripts\python.exe -m pytest -vs --tb=short output/playwright/web-usability-ia/phase-8/test_before.py
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump human-review stability-1
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump processing-overview stability-1
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump admin-dashboard stability-1
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump config-validation stability-1
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump pipeline-config editors-2
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump schema-editor editors-2
npm run build:css
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_schema_review_visual.py::test_review_late_preview test/visual/test_schema_review_visual.py::test_review_revert_after_failed_save test/visual/test_operator_page_modules.py::test_parent_summary_does_not_duplicate_child_work test/visual/test_processing_alerts.py::test_split_failure_counts test/visual/test_admin_governance_visual.py::test_settings_refresh_preserves_edits test/visual/test_validation_catalog_visual.py::test_pasted_check_freshness test/visual/test_validation_catalog_visual.py::test_pasted_input_recovery
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_schema_review_visual.py::test_review_late_preview test/visual/test_schema_review_visual.py::test_review_revert_after_failed_save test/visual/test_operator_page_modules.py::test_parent_summary_does_not_duplicate_child_work test/visual/test_processing_alerts.py::test_split_failure_counts test/visual/test_admin_governance_visual.py::test_settings_refresh_preserves_edits test/visual/test_validation_catalog_visual.py::test_pasted_check_freshness test/visual/test_validation_catalog_visual.py::test_pasted_input_recovery test/visual/test_admin_editor_usability.py::test_publication_leads_with_form_differences test/visual/test_admin_governance_visual.py::test_admin_governance test/visual/test_operator_page_modules.py::test_ingestion_preserves_source_failure_and_success test/visual/test_schema_review_visual.py::test_review_draft_race_and_expiry test/visual/test_document_work_visual.py test/visual/test_journey_lookup.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_operator_page_modules.py test/visual/test_ui_performance_assets.py test/visual/test_human_review_modules.py test/visual/test_pipeline_controller_modules.py test/visual/test_schema_editor_modules.py test/integration/test_config_validation_api.py test/integration/test_new_ui_routes.py test/integration/test_versioned_admin_pages.py test/integration/test_upload_pipeline_selection_ui.py test/services/test_admin_settings_service.py test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_journey_lookup.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_validation_catalog_visual.py::test_pasted_check_freshness test/visual/test_config_validation_security_visual.py test/visual/test_processing_alerts.py output/playwright/web-usability-ia/phase-8/test_contrast.py
.\.venv\Scripts\python.exe -m pytest -vs --tb=short output/playwright/web-usability-ia/phase-8/test_after.py
.\.venv\Scripts\python.exe -m pytest -vs --tb=short output/playwright/web-usability-ia/phase-8/test_operator.py output/playwright/web-usability-ia/phase-8/test_admin.py output/playwright/web-usability-ia/phase-8/test_contrast.py
.\.venv\Scripts\python.exe -m pytest -vs --tb=short output/playwright/web-usability-ia/phase-8/test_all_failed.py
.\.venv\Scripts\python.exe output/playwright/web-usability-ia/phase-8/index.py
.\.venv\Scripts\python.exe output/playwright/web-usability-ia/phase-8/sheets.py
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
.\.venv\Scripts\python.exe -m pytest -v
git diff --check
git status --short
```

The focused logs are `suite1.txt`, `suite2.txt`, `suite3.txt`, `suite4final.txt`, `suite5.txt` and `suite6.txt`. The final capture and journey logs are `afterfinal.txt`, `roles8.txt` and `real2.txt`. The expanded contrast and keyboard rerun passed all five checks in `extras8final.txt`. The first two-child capture needed a missing import in its local screenshot helper. Its completed rerun passed at both zoom levels.
