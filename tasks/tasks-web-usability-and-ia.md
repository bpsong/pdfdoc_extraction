# Implementation checklist — DocFlow web usability and information architecture

[Product requirements and acceptance criteria](prd-web-usability-and-ia.md) · 21 December 2026

**Phases 0–10 complete. Go for GitHub main.** [Phase 10 results](uat-web-usability-and-ia-phase10.md) · [Baseline](uat-web-usability-and-ia-phase0.md) · [Review results](uat-web-usability-and-ia-phase1.md) · [Processing results](uat-web-usability-and-ia-phase2.md) · [Validation and catalog results](uat-web-usability-and-ia-phase3.md) · [Document work results](uat-web-usability-and-ia-phase4.md) · [Editor and folder results](uat-web-usability-and-ia-phase5.md) · [Settings and audit results](uat-web-usability-and-ia-phase6.md) · [End-to-end results](uat-web-usability-and-ia-phase7.md) · [Phase 8 results](uat-web-usability-and-ia-phase8.md) · [Phase 9 results](uat-web-usability-and-ia-phase9.md). The December audit supplies
the original observations. It does not count as verification of future changes.
This plan is separate from the [completed editor checklist](tasks-admin-usability.md).

## Release review · 24 December 2026

**Original decision · No-Go.** The [independent audit](audit-web-usability-and-ia-final.md)
extended the completed phase checks. The [26 December review](uat-web-usability-and-ia-phase10.md)
cleared all four findings and supersedes this hold.

[Phase 10](#phase-10--interrupted-saves-keyboard-focus-and-publication)
tracks both release blockers, keyboard focus and publication at high zoom.
See [A10](prd-web-usability-and-ia.md#a10--interrupted-saves-keyboard-focus-and-publication)
for acceptance criteria.

## Delivery rules

- Confirm prerequisites before beginning each phase. Record any newly required
  work here. Check an item only after its implementation and verification pass.
  Close a phase only after all its child items, visual checks and acceptance
  criteria pass. Record results in the verification log below.
- Keep all work in the production UI and its tests and guides. Preserve the
  PRD boundaries, existing routes, role checks, CSRF, same-origin previews,
  request shapes, SQLite state, validation rules and immutable versions.
  Keep the current functionality available to each role.
- Extend existing tests with observable outcomes for every change. Use temporary
  SQLite databases, generated PDFs and local synthetic providers. Keep credentials,
  customer data, private paths, raw extraction payloads and session data out of
  evidence. Never use a live watch folder, cloud provider or operational database.
- Update the affected guides, control labels, screenshots and browser selectors
  in the phase that changes them. Preserve assertions about behavior. Follow
  [frontend release guidance](../docs/developer/frontend-development.md) for
  asset versions. Update Relevant Files as actual changes become known.

## Audit coverage

The local source report is `output/playwright/ia-walkthrough/DocFlow-UX-audit.md`.
Original image names start with the step numbers below. These ignored artifacts
may be absent in another checkout. The phase scenarios below reproduce the
findings without requiring the original files.

| Phase | Audit steps | Outcome | PRD |
| --- | --- | --- | --- |
| 0 | 01–19 | Establish repeatable before-states | A0 |
| 1 | 07 | Prevent silent loss and explain validation failures | A1.1–A1.4 |
| 2 | 04, 05, 08, 09 | Explain batch, child, failure and alert scope | A2.1–A2.4 |
| 3 | 16, 17 | Identify configuration sources and unblock catalog keyboard access | A3.1–A3.3 |
| 4 | 01, 02, 03, 06, 10 plus return paths in 04, 05, 09 | Improve navigation and document work | A4.1–A4.4 |
| 5 | 12, 13, 14, 15 | Clarify editing, publication and folder assignment | A5.1–A5.4 |
| 6 | 11, 18, 19 | Make settings, passwords and audit targets clear | A6.1–A6.3 |
| 7 | 01–19 | Verify both journeys together | A7 |
| 8 | 01, 04, 05, 07, 11, 14, 17 | Close six functional gaps and three naming issues from the follow-up review | A8.1–A8.8 |
| 9 | 07, 11 | Protect edits during release, save, settings refresh and navigation across two admin tabs | A9.1–A9.5 |
| 10 | 07, 11, 14 | Recover interrupted saves, restore Sign out focus and keep publication actions visible | A10.1–A10.5 |

## Relevant Files

Candidate touchpoints are grouped by responsibility. Test file paths also
appear in the phase commands. Update this inventory with each created or
materially changed file as implementation proceeds.

| Path or group | Purpose |
| --- | --- |
| `tasks/audit-web-usability-and-ia-final.md`, `tasks/assets/final-ia/` | Release assessment, reproduction steps and selected synthetic evidence |
| `tasks/{prd,tasks}-web-usability-and-ia.md` | Phase 10 acceptance criteria, regression scenarios and release decision tracking |
| `web/static/js/human-review/{controller,validation,view}.js`, `web/static/js/admin-dashboard/controller.js` | Verify interrupted saves, retain edits, handle dismissed choices and restore Sign out focus |
| `web/static/js/pipeline_config.js`, `web/templates/pipeline_config.html`, `web/static/css/{admin-editors,app}.css` | Scroll publication content independently, protect actions and show keyboard focus |
| `web/templates/{admin_dashboard,app_base,human_review,login,schema_editor}.html`, `web/static/js/{admin-dashboard,human-review,pipeline-config,schema-editor}/` | Refresh affected asset URLs and shared imports |
| `test/visual/test_{pending_work_visual,admin_editor_usability}.py` | Lost replies, draft conflicts, sign-out focus, settings choices and publication geometry |
| `test/integration/test_{new_ui_routes,versioned_admin_pages}.py`, `test/visual/test_{human_review_modules,operator_page_modules,pipeline_controller_modules,schema_editor_modules,ui_performance_assets}.py` | Match production asset versions |
| `tasks/uat-web-usability-and-ia-phase10.md`, `output/playwright/web-usability-ia/phase-10/` | Acceptance report, local scripts, measurements, logs and visual evidence |
| `docs/operator/{reviewing-extracted-data,troubleshooting}.md`, `docs/admin/{accounts-and-settings,managing-pipelines}.md`, `docs/it-support/incident-runbooks.md`, `docs/developer/testing-and-verification.md` | Recovery instructions, publication controls, support and verification |
| `docs/operator/assets/review-draft-recovery.png`, `docs/admin/assets/settings-recovery.png` | Synthetic examples of a verified draft difference and settings choice |
| `tasks/uat-web-usability-and-ia-phase9.md`, `output/playwright/web-usability-ia/phase-9/` | Phase 9 verification report, local capture scripts, measurements, logs and visual index |
| `web/static/js/app.js`, `web/static/css/app.css`, `web/templates/{app_base,login}.html` | Session expiry, dialog layout, disabled fields and shared asset versions |
| `docs/operator/assets/review-releasing.png`, `docs/admin/assets/settings-conflict.png` | Synthetic screenshots of the pending review actions and competing settings values |
| `test/visual/test_lookup_review_visual.py`, `test/visual/test_{human_review_modules,operator_page_modules,ui_performance_assets}.py`, `test/integration/test_new_ui_routes.py` | Pending lookup protection, revalidation and release version assertions |
| `test/visual/test_pending_work_visual.py` | Phase 9 delayed responses, ownership recovery, two-tab reconciliation and exit protection |
| [Phase 9 requirements](prd-web-usability-and-ia.md#a9--unsaved-work-and-concurrent-interaction-safeguards), `tasks/tasks-web-usability-and-ia.md` | Final review findings, safeguards, regression cases and acceptance record |
| `web/static/js/human-review/`, `web/templates/human_review.html`, `docs/operator/reviewing-extracted-data.md` | Phase 9 review release, pending draft protection and operator guidance |
| `web/static/js/admin-dashboard/`, `web/templates/admin_dashboard.html`, `docs/admin/accounts-and-settings.md` | Phase 9 settings refresh, conflict handling, navigation and admin guidance |
| `test/integration/test_review_ui_api.py`, `test/integration/test_pipeline_dry_run.py`, `test/services/test_admin_settings_service.py` | Existing release, partial settings update and audit contracts to verify alongside the Phase 9 browser suites |
| [PRD](prd-web-usability-and-ia.md#a8--usability-stabilization-and-regression-closure), `tasks/tasks-web-usability-and-ia.md` | Phase 8 requirements, finding IDs, tests, visual comparisons and acceptance tracking |
| `test/integration/test_config_validation_api.py`, `test/visual/test_config_validation_security_visual.py` | Phase 8 coverage for rejected YAML, service failures and redaction |
| `tasks/uat-web-usability-and-ia-phase8.md`, `output/playwright/web-usability-ia/phase-8/` | Phase 8 evidence, local before and after capture scripts, release comparisons, keyboard checks and test logs |
| `web/static/js/{human-review,processing-overview,config-validation,admin-dashboard}/`, `web/templates/{human_review,processing_overview,config_validation,admin_dashboard}.html` | Preview and save state, split counts, pasted checks, refresh protection, raw record focus and versioned imports |
| `web/static/js/pipeline_config.js`, `web/static/js/{pipeline-config,schema-editor}/`, `web/templates/{pipeline_config,schema_editor,login,app_base}.html`, `web/static/css/app.css` | Publication and account labels, editor graph versions, stage contrast and focus |
| `docs/operator/{quick-start,reviewing-extracted-data,monitoring-and-results}.md`, `docs/admin/{accounts-and-settings,validation-and-audit,managing-pipelines}.md` | Updated instructions for the six functional findings and account, settings and assignment labels |
| `test/visual/test_{schema_review_visual,lookup_review_visual,processing_alerts,operator_page_modules,admin_governance_visual,validation_catalog_visual,document_work_visual,journey_lookup,admin_editor_usability}.py` | Phase 8 regressions for corrections, child outcomes, settings, validation, sign-in and publication |
| [Phase 0 baseline](uat-web-usability-and-ia-phase0.md) | Inventory, measured results and reproduction notes |
| `docs/admin/managing-{pipelines,review-forms,watch-folders}.md`, `archiving-and-retention.md`, `docs/admin/assets/{pipeline-draft-workspace,review-form-workspace,folder-version}.png` | Maintenance, publication, form usage and intake guidance with synthetic screenshots |
| `web/static/js/admin-event-labels.js` | Shared action names and authorized targets for Recent Admin Activity and Admin Audit Log |
| [Phase 7 results](uat-web-usability-and-ia-phase7.md), `output/playwright/web-usability-ia/phase-7/` | Role journeys, local replay harnesses, before and after screenshots, measurements and regression logs |
| [Phase 6 results](uat-web-usability-and-ia-phase6.md), `output/playwright/web-usability-ia/phase-6/` | Settings, account and audit comparisons, local harness and verification logs |
| `modules/services/admin_settings_service.py`, `test/visual/test_admin_governance_visual.py` | Respect read-only configuration snapshots and test real saves, account guidance and event navigation |
| `docs/admin/accounts-and-settings.md`, `docs/admin/validation-and-audit.md` | Settings, session consequences and readable event details |
| [Phase 5 results](uat-web-usability-and-ia-phase5.md) and `output/playwright/web-usability-ia/phase-5/` | Editor, publication and scanner observations, local screenshots and test logs |
| `web/static/js/pipeline_config.js`, `pipeline-config/{index,workspace-view,gate-advisories}.js`, `schema-editor/{index,controller,preview,reuse,view}.js` | Draft identity, grouped coverage, form history and preview, editor releases |
| `web/static/css/watch_folders.css`, `web/static/js/watch-folders/{index,controller,view}.js` | Intake, version and health presentation with focus restoration |
| `test/visual/test_admin_clarity_visual.py`, `test_admin_editor_usability.py`, `test_pipeline_cleanup_visual.py`, `test_pipeline_metadata_visual.py`, `test_watch_folder_management_visual.py` | Cancellations, publication, version pins, coverage, watch observations and drawer focus |
| `test/visual/test_pipeline_controller_modules.py`, `test_schema_editor_modules.py`, `test/integration/test_versioned_admin_pages.py` | Module and editor version expectations |
| [Phase 4 results](uat-web-usability-and-ia-phase4.md) and `output/playwright/web-usability-ia/phase-4/` | Baseline comparisons, browser evidence, local scripts, measurements and logs |
| `test/visual/test_document_work_visual.py`, `test_app_icons.py`, `test_operator_feedback_visual.py`, `test_watch_folder_management_visual.py`, `test/integration/test_admin_routes.py`, `test_watch_folder_management_api.py` | Navigation, upload, review, history, return links, access and releases |
| `test/helpers_lookup_visual.py`, `test/visual/test_business_rules_editor_visual.py`, `test_business_validation_acceptance_visual.py`, `test_generic_business_rules_visual.py`, `test_journey_lookup.py`, `test_review_business_validation_visual.py`, `test_review_validation_visual.py` | Sign in selectors, signed-out handoff, confidence labels and focus on short review screens |
| `web/static/js/watch-folders/`, `web/static/js/extraction-results/`, `web/static/js/split-results/`, `web/static/js/failures/` | Batch return trail, destination labels and updated module imports |
| `docs/README.md`, `docs/admin/assets/admin-navigation.png`, `docs/operator/assets/choose-pipeline.png`, `queue-filters.png`, `operator-desk-guide.html` | Current labels and synthetic guide images |
| [Phase 3 results](uat-web-usability-and-ia-phase3.md) and `output/playwright/web-usability-ia/phase-3/` | Validation and catalog evidence, capture script and logs |
| `docs/admin/validation-and-audit.md` | Global source selection, named checks and keyboard steps |
| `test/visual/test_validation_catalog_visual.py`, `test_admin_label_clarity.py`, `test_config_validation_security_visual.py` | Source, stale responses, redaction and keyboard regression checks |
| `web/templates/login.html`, `test/visual/test_ui_performance_assets.py` | Generated stylesheet version and cache contract |
| [Phase 2 results](uat-web-usability-and-ia-phase2.md) and `output/playwright/web-usability-ia/phase-2/` | Outcome comparisons, screenshots, local capture script and logs |
| `test/visual/test_processing_alerts.py`, `test_operator_feedback_visual.py`, `test_operator_page_modules.py` | Two-session alerts, responsive results, child-only action counts, split decisions and failure evidence |
| `test/integration/test_new_ui_routes.py`, `test/integration/test_upload_pipeline_selection_ui.py` | Updated frontend release assertions |
| `docs/operator/monitoring-and-results.md`, `troubleshooting.md`, `assets/document-status.png` | Batch, alert, split and failure guidance under the operator guide |
| [Phase 1 results](uat-web-usability-and-ia-phase1.md), `output/playwright/web-usability-ia/phase-1/` | Review comparison, local captures, metrics, logs and disposable harnesses |
| `web/static/js/human-review/` | `controller.js` coordinates saves and exits. `model.js` initializes values. `field-view.js` and `form-errors.js` associate controls and errors. `lookup-review.js` detects proposals. `validation-view.js` preserves business feedback. `view.js` labels differences. `index.js` loads the versioned graph. |
| `test/visual/test_schema_review_visual.py`, `test_review_validation_visual.py`, `test_lookup_review_visual.py`, `test_human_review_modules.py`, `test/integration/test_new_ui_routes.py` | Exit, save races, validation, lookup proposals, editor action wrapping and asset contracts |
| `docs/operator/reviewing-extracted-data.md`, `docs/operator/assets/review-buttons.png` | Review actions, save states and recovery |
| `output/playwright/web-usability-ia/phase-0/` | Local verification harness, inventory and visual evidence, ignored by Git |
| `tasks/prd-web-usability-and-ia.md`, `tasks/tasks-web-usability-and-ia.md` | Requirements, delivery and evidence |
| `web/server.py`, `web/templates/app_base.html`, `web/templates/login.html`, `web/static/js/app.js` | Page titles, role-aware navigation, notifications and focus |
| `web/templates/human_review.html`, `web/static/js/human-review/` | Correction state, leave warning, comparison, validation and lookup feedback |
| `web/templates/processing_overview.html`, `split_results.html`, `failures.html`, `extraction_results.html` | Processing and result layouts under the same template directory |
| `web/static/js/processing-overview/`, `split-results/`, `failures/`, `extraction-results/` | Status vocabulary, alert scope, evidence and batch links under the same JavaScript directory |
| `web/templates/config_validation.html`, `task_catalog.html`, `web/static/js/config-validation/`, `web/static/js/task-catalog/` | Checked source, findings, keyboard selection and link wording |
| `web/templates/upload_process.html`, `reports.html`, `review_queue.html`, `web/static/js/upload-process/`, `web/static/js/reports/`, `web/static/js/review-queue/` | Upload, batch discovery, filters and return context |
| `web/templates/pipeline_config.html`, `schema_editor.html`, `watch_folders.html` | Independent admin workspaces and intake |
| `web/static/js/pipeline_config.js`, `web/static/js/pipeline-config/`, `web/static/js/schema-editor/`, `web/static/js/watch-folders/` | Editing actions, usage, differences, version selection and folder health |
| `web/static/js/admin-field-comparison.js`, `web/static/js/admin-editor-navigation.js`, `web/static/js/admin-publication.js` | Preserve comparison, handoff and publication safeguards |
| `web/templates/admin_dashboard.html`, `admin_users.html`, `admin_audit.html`, `web/static/js/admin-dashboard/`, `web/static/js/admin_users.js`, `web/static/js/admin-audit/` | Settings, account consequences and readable history |
| `web/static/css/app.css`, `web/static/css/admin-editors.css`, `web/static/css/vendor.css` | Shared and editor styles, generated CSS when required |
| `modules/api_router.py`, `modules/services/` | Read-only contract references for scope, progress, permissions and validation |
| `test/helpers_visual.py`, `test/visual/`, `test/integration/` | Isolated server fixtures, browser journeys, API and persistence regressions |
| `docs/operator/`, `docs/admin/`, `docs/reference/glossary.md` | Role guides, terminology, desk guide and associated synthetic screenshots |

## Verification for every phase

Run the focused PowerShell commands in each phase from the repository root.
The commands name existing suites to extend. Add browser cases for new
acceptance criteria even when an existing test only checks template text.
Include any new test files in the commands and inventory. These checks are
planned work. For changed Tailwind inputs, template or JavaScript utility
classes, or frontend package versions, rebuild the committed CSS before testing.
For changed feature graphs, check the asset versions.

```powershell
npm run build:css
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v test\visual\test_ui_performance_assets.py
```

For each visual item, capture the same state before and after at **1366 × 768**
and **390 × 844**, plus **1920 × 1080** for wide comparisons. Use a real browser
with native scrollbar space. Record role, browser, viewport, fixture and result.
Store numbered evidence in `output/playwright/web-usability-ia/phase-N/` using
separate before and after folders. Open each saved image and reject loading,
blank or unintended captures. Preserve an initial viewport image for placement
checks. A full-page capture alone cannot show what fits without scrolling.

Check keyboard operation, readable focus, meaningful names, status text without
color, and contrast of changed labels and focus indicators. Compare document
scroll width with client width after layout settles. No page-wide horizontal
scrolling, overlapping text, split status words or hidden essential actions.
Confine wide tables and technical records to labelled, keyboard-scrollable
regions. Note any pre-existing failures in Phase 0. Apply these pass conditions
to each changed surface from Phase 1 onward.

## Phase 0 — Establish the baseline

**Prerequisites** — Read the [PRD](prd-web-usability-and-ia.md),
[architecture decisions](../docs/architecture/decisions-and-constraints.md)
and [verification guide](../docs/developer/testing-and-verification.md).
Preserve unrelated workspace changes.

- [x] **0.1 Inventory.** Record current changes, twelve destination names and URLs,
  role visibility, active states, sign-in landing page, supported actions and
  the original 19 audit cases. Map each case to the table above.
- [x] **0.2 Prepare fixtures.** Reuse the visual app and shared-editor fixtures.
  Include three upload choices, a two-child mixed batch, historical completion,
  an available invoice with 70 and blank Approved, a separate reviewed 70 → 75
  invoice, two pipelines sharing form v1, one assigned folder and two similar
  audit events. Include an invalid global configuration and a valid named draft.
- [x] **0.3 Visual test.** Capture the review before and after leaving, mixed rows,
  blocked global result, named validation, catalog focus, batch list, settings,
  editors and audit table. Record the original 832-pixel queue table in its
  narrow container if reproducible. Recheck the other audit screens using
  the shared viewport procedure.
- [x] **0.4 Accept A0.** Each step has a reproducible baseline or a documented
  difference. Record existing failures and which checks already pass. Confirm
  operator restrictions and successful disposable startup and teardown.

```powershell
git status --short
.\.venv\Scripts\python.exe -m pytest -v test\visual\test_schema_review_visual.py::test_operator_visual_login_hides_and_blocks_admin_surfaces test\visual\test_admin_editor_usability.py::test_linked_form_and_usage test\visual\test_manual_split_ui.py
```

## Phase 1 — Protect corrections and explain blocked reviews

**Prerequisite** — Phase 0 and the [review contract](../docs/operator/reviewing-extracted-data.md).

- [x] **1.1 A1.1.** Track edits against the last acknowledged values, including
  nested rows and reversions. Keep the save state visible beside the actions.
  Label the comparison columns and make preview and revalidation read-only.
- [x] **1.2 A1.2.** Guard navigation, Release and browser exits while work is
  unsaved. Give focus to the safe choice and restore focus on cancel. Test
  stay, explicit discard, successful completion, expired claims and read-only
  history. Do not add automatic saves or release a claim on navigation.
- [x] **1.3 A1.3.** Cover failed and delayed saves, edits during a save and
  reopening a saved draft. Explain lookup proposals before a save would clear
  them. Keep revision checks, storage and existing lookup behavior unchanged.
- [x] **1.4 A1.4.** Show durable, plain-language feedback for required fields,
  formats and table rows. Associate errors with controls, focus the first
  actionable error or summary and remove stale messages on correction.
  Preserve existing business and lookup error handling and safe fallbacks.
- [x] **1.5 Visual test.** Capture 70 → 72, comparison, leave warning, stay,
  saving, failed save, reopened 72 and a missing Approved value after five
  seconds. Check a nested error, PDF resize by arrow key, stacked panes and
  focus after recovery. Capture lookup guidance with a proposed selection.
  - [x] Align prefix-pattern hints with the server and verify narrow Add Row,
    repeating values and boolean prompts remain readable.
  - [x] Keep narrow field tooltips within the editor and limit horizontal
    scrolling to the labelled table region.
- [x] **1.5a Short screens.** Keep focused fields visible at 200% zoom and prevent the collapsing sidebar from widening a completed review during page load.
- [x] **1.6 Accept A1.1–A1.4.** Reproduce the audited exit without silent loss.
  Verify failed saving leaves 72 editable, a delayed response cannot hide a
  newer edit, and successful completion resumes once without a leave prompt.

```powershell
.\.venv\Scripts\python.exe -m pytest -v test\visual\test_human_review_modules.py test\visual\test_review_validation_visual.py test\visual\test_review_business_validation_visual.py test\visual\test_lookup_review_visual.py test\visual\test_schema_review_visual.py::test_modular_review_editor_saves_reclaims_and_completes_synthetic_item
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_schema_review_visual.py::test_review_field_recovery test/visual/test_schema_review_visual.py::test_review_draft_race_and_expiry test/visual/test_schema_review_visual.py::test_review_exit_choices test/visual/test_review_validation_modules.py test/visual/test_ui_performance_assets.py test/integration/test_new_ui_routes.py test/visual/test_operator_feedback_visual.py::test_review_completion_shows_pending_feedback
.\.venv\Scripts\python.exe -m pytest -v test\integration\test_review_ui_api.py test\integration\test_review_pause_resume.py test\integration\test_lookup_review.py
```

## Phase 2 — Clarify processing outcomes and alert scope

**Prerequisite** — Phase 0 mixed batch and separate historical results. Reuse
Phase 1 review wording where applicable.

- [x] **2.1 A2.1.** Lead with current attention needs, keep recorded failures
  distinct from current failure, and pair progress with terminal outcome.
  Preserve queued review continuation. Replace inappropriate Pending fallbacks.
  Give names priority over repeated identifiers.
- [x] **2.2 A2.2.** Label split success separately from child outcomes. Preserve
  counts and routing. Identify the child extraction target and explain disabled
  downloads. Cover zero children, one original continuing and manual split.
- [x] **2.3 A2.3.** Show source, segment and pages when available. Explain the
  failed task, how to check current status and when to submit again. Preserve
  registered file evidence and the original/final comparison.
  Recheck narrow Failures layout against the 499 / 375 px page overflow.
- [x] **2.4 A2.4.** Place the global action beside the indicator on processing
  views, with scope and record retention visible before use. Test two isolated
  sessions and a fresh failure after clearing. Never clear real notifications.
- [x] **2.5 Visual test.** Capture the 79% sample batch if available, failed
  100% row, outstanding review, split summary, segment detail, no-split state,
  completed historical row, 70 → 75 result and bell before and after clearing.
  Confirm actions remain readable at narrow widths and with long filenames.
  - [x] Prevent laptop action clipping and keep both extraction values and
    whole confidence labels visible on phones.
- [x] **2.5a Live split summary.** Count actionable children once when the parent mirrors their aggregate status. Verify the source split and both child outcomes in a real manual split.
- [x] **2.6 Accept A2.1–A2.4.** A reviewer can identify both outstanding actions
  and the global alert scope. Compare API percentages, failure history and
  document states before and after. The shared alert count alone changes on clear.

```powershell
.\.venv\Scripts\python.exe -m pytest -v test\visual\test_operator_feedback_visual.py test\visual\test_single_document_split_visual.py test\visual\test_manual_split_ui.py test\visual\test_pdf_viewer_regressions.py
.\.venv\Scripts\python.exe -m pytest -v test\integration\test_dynamic_processing_pipeline_api.py test\integration\test_single_document_split_results.py test\integration\test_failures_api.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_processing_alerts.py test/visual/test_operator_page_modules.py test/visual/test_ui_performance_assets.py test/integration/test_new_ui_routes.py test/integration/test_upload_pipeline_selection_ui.py test/visual/test_schema_review_visual.py::test_failure_detail_visual_uses_shared_pdfjs_viewer test/visual/test_schema_review_visual.py::test_phase14_processing_identity_split_failure_review_and_reflow
```

## Phase 3 — Separate validation targets and fix catalog keyboard access

**Prerequisite** — Phase 0 valid named draft and independent global configuration.

- [x] **3.1 A3.1.** Label the actual checked source, including global draft versus
  active fallback, separately from the named template and revision. Explain
  where to validate named drafts. Preserve existing endpoints and redaction.
- [x] **3.1a Race check.** Verify a delayed response cannot replace a newer result.
- [x] **3.2 A3.2.** Keep status and first finding near the target. Wrap paths,
  stack narrow metrics and keep raw technical details secondary. Cover blocked,
  warning-only, passed, loading and unavailable responses.
- [x] **3.3 A3.3.** Label the catalog filters, expose each task as a named
  keyboard control, retain useful focus after selection and lead with purpose.
  Explain the generic editor link and the remaining manual Add task choice.
- [x] **3.2a Narrow layout.** Bring the first global error message and the
  focused Manual Split button fully into the 390 × 844 viewport.
- [x] **3.4 Visual test.** Capture the passing named draft and blocked global
  check together in the evidence set. Show both global source cases, a long
  path, first finding and narrow result. Search for Manual Split, use Tab and
  Enter or Space to open it, then follow Open pipeline editor using only keys.
- [x] **3.5 Accept A3.1–A3.3.** The source and outcome are readable at all three
  widths. No secret is exposed. Keyboard and pointer reach the same details.
  Opening the editor adds no task and changes no draft revision.

```powershell
.\.venv\Scripts\python.exe -m pytest -v test\visual\test_admin_label_clarity.py test\visual\test_config_validation_security_visual.py test\visual\test_configuration_boundaries_visual.py
.\.venv\Scripts\python.exe -m pytest -v test\integration\test_config_validation_api.py test\integration\test_admin_pipeline_config_api.py test\integration\test_versioned_admin_route_matrix.py
undefined
```

## Phase 4 — Organize navigation and everyday operator work

**Prerequisites** — Phases 1–3 establish the terms, exit safeguards and links
that the shared navigation must preserve.

- [x] **4.0a Account switch.** Use the visible sign-out action after the app finishes loading, distinguish the confidence badge from the reason and recheck the operator handoff at 1017 pixels.
- [x] **4.1 A4.1.** Apply the PRD navigation map to existing destinations and
  page titles. Use one sign-in verb and brief account descriptions. Distinguish
  collapsed icons. Test current-page semantics, labels, focus, collapse
  preference, sign-out and direct access to restricted pages.
- [x] **4.2 A4.2.** Compact the drop area. Keep file limits, count, selected
  version and start action easy to compare. Preserve keyboard selection,
  duplicate prevention, transfer progress, cancellation and receipt recovery.
- [x] **4.3 A4.3.** Lead with Recent Batches, distinguish filename navigation
  from task history, simplify metric captions and add the return trail using
  authorized batch identifiers. Test direct entry and missing context.
- [x] **4.4 A4.4.** Separate review status and ownership filters. Handle no
  matches, genuinely empty lists and refreshed claims. Restore applicable
  filters after a return without leaking search text across accounts. Group
  document, reason, owner and action in the narrow layout. Keep sorting,
  pagination, history and manual split actions accessible.
- [x] **4.4a Narrow checks.** Wrap long filenames and history headings,
  resize history metrics, and verify keyboard dismissal of expanded navigation.
- [x] **4.4b Resize regression.** Test review pane reflow with the real sidebar
  toggle after crossing the mobile breakpoint.
- [x] **4.5 Visual test.** Capture both roles expanded and collapsed, the three
  upload choices with one selected file, a limit error, two visible batch rows,
  history detail, return path, empty and filtered queues, a claimed review
  and a manual split row. Verify keyboard focus after polling and modal close.
- [x] **4.6 Accept A4.1–A4.4.** Verify exactly four and twelve destinations,
  unchanged authorization and URLs, visible upload and batch targets at laptop
  size, and no sideways scroll to identify or claim a narrow queue item.

```powershell
.\.venv\Scripts\python.exe -m pytest -v test\visual\test_app_icons.py test\visual\test_operator_page_modules.py test\visual\test_operator_feedback_visual.py test\visual\test_frontend_phase8.py test\visual\test_schema_review_visual.py
.\.venv\Scripts\python.exe -m pytest -v test\integration\test_new_ui_routes.py test\integration\test_reports_api.py test\integration\test_admin_routes.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_document_work_visual.py test/visual/test_operator_page_modules.py test/visual/test_ui_performance_assets.py test/visual/test_watch_folder_management_visual.py test/integration/test_watch_folder_management_api.py
```

## Phase 5 — Improve pipeline, review form and watch folder clarity

**Prerequisites** — Phases 3–4 and the shared form fixture from Phase 0.

- [x] **5.1 A5.1.** Prioritize the selected step and draft actions. Group
  archive, cleanup and reset under maintenance without merging confirmations,
  changing availability or hiding impact summaries.
- [x] **5.2 A5.2.** Explain one missing table with four columns in plain language.
  Preserve five individually inspectable differences, exact paths, unknown
  coverage and the distinction between validation blockers and advisories.
- [x] **5.3 A5.3.** Align form terminology, draft and published version labels,
  historical usage and preview wording. Preserve source revision selection,
  selective reuse, undo, standalone editing and return to the correct gate.
- [x] **5.4 A5.4.** Show intake, scan recency, health and assigned version
  separately. Verify enabled but stale, paused, never scanned, inaccessible
  and older-version cases. Keep focus return from the edit drawer.
- [x] **5.4a Closed dialog.** Remove the closed maintenance dialog from the
  rendered layout and verify Escape restores the initiating button.
- [x] **5.4b Intake labels.** Verify actual text stays on one line with a long
  assigned pipeline name at all three widths.
- [x] **5.5 Visual test.** Capture routine and maintenance controls, gate
  comparison, reuse, undo, 348-pixel sample preview with keyboard scrolling,
  narrow header, publication confirmation, blocked publication and folder
  list and drawer. Check sticky controls do not cover focused fields.
- [x] **5.5a Draft actions.** Verify wrapping and absence of clipping in the current editor action bar after its move out of the draft panel.
- [x] **5.6 Accept A5.1–A5.4.** In a disposable database, publish form v2,
  verify both pipelines remain on v1, explicitly upgrade only A and verify B,
  the assigned folder, existing document and open review retain their versions.
  No cleanup or archive occurs from opening or cancelling a dialog.

```powershell
.\.venv\Scripts\python.exe -m pytest -v test\visual\test_admin_editor_usability.py test\visual\test_admin_field_comparison.py test\visual\test_schema_editor_regressions.py test\visual\test_pipeline_cleanup_visual.py test\visual\test_watch_folder_management_visual.py
.\.venv\Scripts\python.exe -m pytest -v test\integration\test_versioned_pipeline_phase13.py test\integration\test_versioned_admin_pages.py test\integration\test_admin_release_preservation.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_admin_clarity_visual.py test/visual/test_pipeline_metadata_visual.py test/visual/test_pipeline_controller_modules.py test/visual/test_schema_editor_modules.py test/visual/test_operator_page_modules.py test/visual/test_ui_performance_assets.py test/integration/test_watch_folder_management_api.py test/integration/test_new_ui_routes.py
```

## Phase 6 — Surface settings, account consequences and audit details

**Prerequisites** — Phase 4 destination labels and Phase 3 configuration terms.

- [x] **6.1 A6.1.** Put a settings entry point near the overview heading and
  Save beside the fields. Clarify units, global configuration scope, template
  counts and save feedback. Protect short labels from long adjacent paths.
  Recheck narrow Overview against the 484 / 375 px page overflow.
- [x] **6.1a Settings submission.** Scope the settings reader to the dashboard and
  verify persistence and validation feedback using the real settings API.
- [x] **6.1b Read-only snapshot.** Complete saves with the deployed configuration
  provider and verify one audit event for success and none for rejected input.
- [x] **6.2 A6.2.** Name the target account on each password action. Explain
  administrator verification and session effects before submission. Keep
  password rules, cooldowns and confirmation behavior intact.
  Fix narrow Users overflow (381 / 375 px).
- [x] **6.3 A6.3.** Map supported events to readable names and existing safe
  target information. Keep actor, time and Details reachable, raw records
  secondary and fallback text accurate. Preserve filtering and pagination.
  Recheck both page overflow (483 / 375 px) and table scrolling on narrow screens.
- [x] **6.4 Visual test.** Capture overview and anchored settings, long source
  path, saved and rejected synthetic settings, empty password cards, same-minute
  events for two folders, missing target, filtered empty log and open detail.
  Verify keyboard access and avoid capturing password entries or sensitive data.
- [x] **6.5 Accept A6.1–A6.3.** Find and save one allowed setting without
  searching the entire page. Identify the affected account and distinguish the
  two events before opening details. Verify no added data disclosure or change
  to role permissions, session invalidation or stored audit events.

```powershell
.\.venv\Scripts\python.exe -m pytest -v test\visual\test_admin_label_clarity.py test\visual\test_sliding_session.py test\integration\test_admin_routes.py test\integration\test_new_ui_routes.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_admin_governance_visual.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_operator_page_modules.py test/visual/test_ui_performance_assets.py test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/services/test_user_authentication.py test/visual/test_schema_review_visual.py::test_operator_visual_login_hides_and_blocks_admin_surfaces test/core/test_configuration_boundaries.py test/integration/test_api_edge_paths.py::test_admin_endpoint_success_and_error_translation test/integration/test_api_edge_paths.py::test_remaining_admin_and_document_route_error_branches
```

## Phase 7 — Verify the complete experience

**Prerequisite** — All Phase 1–6 acceptance items and their focused tests pass.

- [x] **7.1 Operator journey.** Sign in, choose a version, submit a synthetic
  PDF, recover the batch through history, claim, save, reopen, correct and
  complete a review. Verify the final value and continuation. Repeat with a
  manual split and a mixed failure. Test recovery after a lost upload response.
- [x] **7.2 Admin journey.** Navigate by keyboard from the catalog to both
  editors. Verify named and global checks, publication and separate intake
  selection. Inspect settings, account guidance and audit evidence. Recheck
  the operator account after sign-out for leaked admin links or filter state.
- [x] **7.3 Visual test.** Compare all 19 audit steps against Phase 0, including
  negative states. Repeat both main journeys at 200% browser zoom. Verify
  native scrollbars, focus, contrast, page reflow, long filenames, nested
  columns and narrow drawers. Record a screenshot index and deviations.
- [x] **7.3a Operator guide.** Restore the required verification metadata in the Phase 1 review guide while retaining the synthetic Chromium evidence.
- [x] **7.4 Regression and documentation.** Run the full suite, asset checks and
  Pyright. Review the diff, guides, screenshots, links and release versions.
  Record failures, skipped checks and pre-existing type findings honestly.
  For a Windows package candidate follow the existing [packaged editor smoke
  procedure](../docs/developer/testing-and-verification.md) separately.
- [x] **7.5 Accept A7.** Reconcile each audit step with its PRD criteria, passing
  tests, inspected images and preserved outcomes. Resolve failures in the
  owning phase before closing. Keep unverified checks explicitly open.

```powershell
.\.venv\Scripts\python.exe -m pytest -v test\tools\test_documentation_structure.py
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
git diff --check
git status --short
```

## Phase 8 — Usability stabilization and regression closure

**Prerequisite** — [Phase 7 results](uat-web-usability-and-ia-phase7.md) are
recorded. Use the [A8 criteria](prd-web-usability-and-ia.md#a8--usability-stabilization-and-regression-closure)
and shared verification rules above. This is follow-up work. Preserve the
existing Phase 0 and Phase 7 evidence and all workflow and permission boundaries.

- [x] **8.0 Capture the starting state.** Reproduce OP-01–03 and AD-01–03
  with disposable fixtures before editing the application. Record the three
  current labels. Save before images and failing assertions for new cases that
  the earlier walkthroughs did not cover. Use controlled response ordering
  for delayed requests. Keep each regression enabled for the final run.
- [x] **8.1 Operator preview · OP-01 · High · A8.1.** In Human Review,
  invalidate a comparison when corrections change and ignore superseded
  responses. Extend `test_schema_review_visual.py` to hold the real preview
  of 72, enter 75, then release the response. Assert no stale comparison,
  a fresh 70 → 75 preview, unchanged unsaved state and no draft write.
- [x] **8.2 Operator save recovery · OP-02 · Medium · A8.2.** Reconcile
  failed-save feedback with the acknowledged values. In the review browser
  tests reject a save, verify the edit survives, then revert to original 70
  and separately to saved 72. Check status, error removal and exit behavior.
  Repeat with another dirty field, a lookup proposal and an expired claim.
  Retain the delayed-save and single-completion tests.
- [x] **8.3 Split outcomes · OP-03 · High · A8.3.** Reconcile the Uploaded
  stage with the banner, processing rows and Split Results. Extend
  `test_operator_page_modules.py` and `test_processing_alerts.py` with an
  aggregate failed parent and two failed children. Assert two failures,
  no extra source failure, successful split and correct child links. Cover
  mixed, all-success and genuine unsplit source failures. Compare percentages
  and stored statuses before and after rendering.
- [x] **8.4 Settings refresh · AD-01 · High · A8.4.** Protect pending edits
  during Refresh. Extend `test_admin_governance_visual.py` to change Default
  Page Size from 25 to 87 and refresh. Check retained input and focus or
  both cancel and confirmed discard paths. Hold an earlier refresh response
  while editing. Verify refresh makes no settings write or update event,
  a clean refresh works and one explicit save persists the intended value.
- [x] **8.5 Check freshness · AD-02 · High · A8.5.** Extend
  `test_validation_catalog_visual.py` to change YAML, Strict and Import
  checks individually after a completed check and during a pending request.
  Inspect status, counts, findings and expanded raw details. Return the
  older response last and assert only a fresh check of the current inputs can
  present current findings. Verify switching to a different target still works.
- [x] **8.6 Input recovery · AD-03 · High · A8.6.** Distinguish rejected
  pasted input from unavailable checks using the existing API. Cover malformed
  YAML and a non-mapping root (400), valid requests with blocking findings,
  a temporary 503 and a successful retry. Extend API and validation browser
  tests to verify correction guidance, retained input, keyboard access and
  redaction with synthetic markers. Never display raw error bodies.
- [x] **8.7 Naming and guides · Low · A8.7.** Verify rendered text and
  accessible names in document work, admin editor and governance tests.
  - [x] **IA-01.** Use **Account** on sign-in. Check both accounts, the
    existing default, role guidance and unchanged landing page.
  - [x] **IA-02.** Use **Watch Folders** in publication confirmation.
    Verify the version and unchanged-assignment explanation, keyboard
    cancellation and return focus.
  - [x] **IA-03.** Use **Application settings** above the editable settings.
    Retain scope guidance, Edit settings focus and Save Settings beside the fields.
  - [x] Update affected guides, screenshots, selectors and the file inventory.
    The new screenshots are in the Phase 8 evidence. Existing guide images
    do not show the three changed labels.
- [x] **8.7a Diagram contrast.** The Uploaded summary measured 3.49 to 1
  on white. Raise the small text contrast to at least 4.5 to 1 and retest.
- [x] **8.7b Raw details.** Give the scrollable validation record an accessible
  name and verify that keyboard users can scroll it and return to the controls.
- [x] **8.8 Visual testing · A8.8.** Compare the following before and after
  states at **1366 × 768**, **390 × 844** and **1920 × 1080**. Use Phase 0
  for original audit states, Phase 7 for the last accepted layout and 8.0
  for new edge cases. Save inspected pairs, measurements and a linked index
  under `output/playwright/web-usability-ia/phase-8/`.
  - [x] **Operator · 04, 05, 07.** Capture mixed and all-failed diagrams,
    banners, rows and child actions, delayed and fresh comparisons, failed
    saves and both restored clean states. Verify long names and visible focus.
  - [x] **Admin · 11, 14, 17.** Capture dirty settings and refresh outcomes,
    publication scope, changed and rechecked input, rejected YAML and service
    recovery. Check the first finding, raw disclosure and keyboard return path.
  - [x] **Both roles · 01 and affected journeys.** Inspect sign-in and repeat
    the affected paths at real 200% browser zoom from 1366 × 768 with native
    scrollbars. Check keyboard operation, announced feedback, contrast, page
    width and unobscured controls. Record any deviation and retest fixes.
- [x] **8.9 Accept A8.** Run the focused tests below, applicable CSS rebuild,
  release checks, documentation checks, full suite and Pyright. Recheck the
  Phase 7 operator and admin journeys, including persisted corrections,
  immutable versions, separate intake assignment and operator access denial.
  Review the diff and evidence for sensitive data. Record commands, outcomes,
  skips and limitations in `tasks/uat-web-usability-and-ia-phase8.md` and
  link it in the verification log. Close only after A8.1–A8.8 pass.

### Phase 8 verification commands

Extend these existing suites with the cases above. Apply the shared build
rules before browser testing. Run from the repository root in PowerShell.

```powershell
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_schema_review_visual.py test/visual/test_review_validation_visual.py test/visual/test_lookup_review_visual.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_operator_page_modules.py test/visual/test_processing_alerts.py test/integration/test_manual_split.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_admin_governance_visual.py test/services/test_admin_settings_service.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_validation_catalog_visual.py test/visual/test_config_validation_security_visual.py test/integration/test_config_validation_api.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_document_work_visual.py test/visual/test_admin_editor_usability.py test/visual/test_admin_clarity_visual.py
.\.venv\Scripts\python.exe -m pytest -v test/tools/test_documentation_structure.py test/visual/test_ui_performance_assets.py
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
git diff --check
git status --short
```

## Phase 9 — Unsaved work and concurrent interaction safeguards

**Prerequisite** — [Phase 8 results](uat-web-usability-and-ia-phase8.md)
are recorded. Follow the shared verification rules and
[A9 acceptance criteria](prd-web-usability-and-ia.md#a9--unsaved-work-and-concurrent-interaction-safeguards).
Keep all earlier results intact. Preserve the current HTTP contracts,
manual saves, review locks, session expiry, validation and audit behavior.

- [x] **9.0 Reproduce the four findings.** Before editing the application,
  use disposable SQLite data, a claimed synthetic invoice and two authenticated
  admin tabs on the same fixture. Hold requests or responses at known points
  with Playwright. Distinguish rejection before acceptance from a delayed
  reply after a successful write. Record the failing assertions, initial
  values, request counts and before images. Retain the tests for reruns.
- [x] **9.1 Release in progress · OP-04 · High · A9.1.**
  - [x] Keep the existing unsaved-work choice. Once confirmed, announce
    release progress and prevent conflicting actions and edits, including
    keyboard input, nested rows and lookup decisions.
  - [x] Delay the release response on an invoice showing 70. Attempt to
    enter 78, save, complete and release again. Verify one release request,
    no extra writes, no accepted intervening edit and correct state on
    reclaim. Repeat with a previously saved draft.
  - [x] Test Stay, explicit discard, rejected release, expired claim and
    a lost reply after server acceptance. Confirm local work, guidance,
    ownership, permitted actions and focus match the actual outcome.
- [x] **9.2 Outstanding draft save · OP-05 · High · A9.2.**
  - [x] Protect the latest edits while a save is outstanding. Track what
    was submitted separately from the acknowledged and currently displayed
    values. Preserve manual saving and lookup exclusions.
  - [x] Save 72 from an original 70. Hold the successful reply and change
    back to 70. Attempt reload after user interaction, verify the native
    warning and dismiss it to stay. Deliver the reply. Verify the form
    retains 70 as unsaved while the stored draft is 72. Explicitly save
    70 and verify the value after reopening with no unnecessary warning.
  - [x] Repeat with a different newer edit, a rejected save, a claim
    conflict and outstanding lookup proposals. Cover Back to Queue,
    Release, browser close where supported and successful completion.
    Assert no duplicate save or completion and no stale acknowledgement.
- [x] **9.3 Concurrent settings edits · AD-04 · High · A9.3.**
  - [x] Preserve edited fields during Refresh and reconcile untouched
    values against the latest settings. Recheck before saving, send only
    intended changes and retain edits if the check or save fails. Use the
    existing partial-update endpoint and document its concurrency limit.
  - [x] Start tabs A and B at page size 25 and timeout 60 minutes.
    In A enter 87. In B save timeout 43. Refresh A and verify 87 and 43
    together. Save A and verify only page size was submitted. Reload both
    tabs and check stored values and one audit update per actual save.
    Repeat without Refresh and with a delayed refresh response.
  - [x] Edit the same field differently in both tabs. Verify the field
    and both values are identified, saving pauses and other edits survive.
    Exercise cancellation, accepting the saved value, explicitly keeping
    the local edit and a subsequent save. Cover identical changes, failed
    freshness checks and rejected values. Verify no unintended writes.
- [x] **9.4 Leaving settings · AD-05 · Medium · A9.4.**
  - [x] Change page size from 25 to 87. Navigate to Account Passwords
    or sign out. Test Stay and Escape for retained input, feedback and
    focus. Discard must follow the requested destination exactly once,
    without saving or showing a second prompt. Confirm 25 on return.
  - [x] Restore keyboard focus to Sign out after the account menu closes
    for the warning. Verify Stay, Escape and a single logout request.
  - [x] Exercise browser reload, history and close where supported, failed
    saves, untouched forms, full reversion, successful saves and Refresh.
    Confirm the warning appears only when work could be lost. Verify
    sign-out and session expiry still enforce access boundaries.
- [x] **9.5 Visual and keyboard testing · A9.5.** Compare the original
  [Phase 0](uat-web-usability-and-ia-phase0.md) and accepted
  [Phase 7](uat-web-usability-and-ia-phase7.md) and Phase 8 views for
  steps 07 and 11. Use 9.0 for the new timing and conflict states.
  - [x] Capture matching before and after states at **1366 × 768**,
    **390 × 844** and **1920 × 1080**. Repeat both journeys at actual
    **200% browser zoom** from 1366 × 768 with native scrollbars.
  - [x] **Operator.** Inspect pending release, recovery, saved and unsaved
    values after a delayed reply, conflict guidance and exit choices.
    Confirm no editable control appears available during release.
  - [x] **Admin.** Inspect both tabs before and after refresh, conflicting
    values, both resolution paths, save errors and the navigation prompt.
    Confirm the affected field and available choices stay readable together.
  - [x] Verify Tab, Shift+Tab, Enter, Escape, focus return, accessible
    names, announced progress, contrast, reflow and reachable controls.
    Record native dialog events and outcomes separately when browser
    chrome cannot be captured. Inspect every image and index evidence in
    `output/playwright/web-usability-ia/phase-9/`.
- [x] **9.6 Accept A9.** Extend the existing tests below and run focused
  checks first. Follow shared CSS and release rules, run the full suite
  and Pyright, then review the diff, links and evidence. Recheck the prior
  operator save, reopen and completion journey, admin settings validation,
  audit integrity and operator denial of admin access. Update both guides,
  affected screenshots and Relevant Files. Record exact commands, outcomes,
  skipped checks, limitations and evidence in
  `tasks/uat-web-usability-and-ia-phase9.md`. Link the report in the log
  and close only when A9.1–A9.5 pass.

### Phase 9 verification commands

Run from the repository root in PowerShell. The focused commands name
the existing suites and the new regression cases.

```powershell
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_pending_work_visual.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_human_review_modules.py test/visual/test_schema_review_visual.py test/visual/test_review_validation_visual.py test/visual/test_lookup_review_visual.py test/visual/test_operator_feedback_visual.py test/integration/test_review_ui_api.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_admin_governance_visual.py test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_document_work_visual.py test/integration/test_new_ui_routes.py test/visual/test_ui_performance_assets.py test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
git diff --check
git status --short
```

## Phase 10 — Interrupted saves, keyboard focus and publication

**Prerequisite** — [Phase 9](uat-web-usability-and-ia-phase9.md) is complete.
The [release audit](audit-web-usability-and-ia-final.md) records the four
original findings. Follow the shared delivery rules and
[A10 acceptance criteria](prd-web-usability-and-ia.md#a10--interrupted-saves-keyboard-focus-and-publication).
The [Phase 10 review](uat-web-usability-and-ia-phase10.md) records the release decision.

- [x] **10.0 Reproduce the findings before implementation.**
  - [x] Use isolated SQLite fixtures, synthetic invoices, an authenticated
    operator, two admin tabs and a publishable named draft. Record initial
    values, revisions, claims, assignments and audit totals.
  - [x] Extend repository tests with assertions for the intended behavior.
    Record the failing checks and screenshots for OP-06, AD-06, OP-07 and
    AD-07. Avoid dependencies on ignored scripts or live configuration.
  - [x] Intercept one write per scenario. Reject before acceptance, delay
    a successful response, then separately use Playwright `route.fetch()`,
    verify success and abort delivery. Confirm persistence independently.
    Count writes separately from reads and session refreshes.
- [x] **10.1 OP-06 · Human Review · High · Release blocker · A10.1.**
  - [x] Retain the latest corrections and exit protection across an unknown
    draft outcome. Show persistent, announced guidance. Verify ownership,
    revision and saved values before allowing another write.
  - [x] Start at 70. Submit 72, hold its successful reply, enter 70 and
    drop the reply. Read 72 in a second tab. Check local 70 and the warning
    on Back to Queue, Release and reload. Dismiss each and verify no extra
    writes. Check close where supported. Explicitly save 70, reopen and
    verify two draft writes total, no duplicate completion and no warning.
  - [x] Repeat with a newer 75, matching saved values, failed recovery read,
    expired or transferred claim and a competing revision. Preserve edits
    on conflict. Verify definite rejection allows clean reversion, a late
    reply preserves newer edits, lookup decisions stay excluded from drafts
    and normal release, completion and session expiry still work.
- [x] **10.2 AD-06 · Overview & Settings · High · Release blocker · A10.2.**
  - [x] Preserve the intended field value after an uncertain update. Recheck
    before writing and keep exit protection for unresolved edits. Do not
    treat a return to the previous baseline as proof of a clean form.
  - [x] Save page size 87 from 25 and drop the accepted reply. Confirm 87
    independently and one PUT and audit event. Enter 25. Exercise Refresh
    and direct Save in separate runs. Verify the comparison names the field,
    25 and 87. Test Cancel, Escape, Use saved value and Keep my edit. Check
    that no read or choice writes, and cancellation retains the leave warning.
  - [x] Keep 25 and explicitly save. Assert only page size was sent, two
    page-size PUTs and two corresponding audit events in total, and 25 on
    reopening both tabs. Repeat with unrelated local edits and a timeout
    changed in tab B from 60 to 43. Verify both survive and account for
    B's write separately. Cover equal values, delayed reads, rejected
    updates and failed freshness checks without blind retries.
- [x] **10.3 OP-07 · Sign out from Human Review · Medium · A10.3.**
  - [x] Restore the account menu and visible focus to Sign out when leaving
    is canceled. Test using the keyboard from a claimed review edited to 79.
  - [x] Use Tab and Enter to open the warning. Verify initial Stay focus,
    then Stay and Escape independently. Assert the focused link is visible,
    the edit, feedback and claim remain, and there are no writes or logout.
    Repeat from the restored link and discard. Verify one logout, no second
    warning and denied authenticated access. Recheck clean exit, settings
    focus return and forced expiry.
- [x] **10.4 AD-07 · Pipeline confirmation · Low · A10.4.**
  - [x] Open publication immediately after saving while Draft saved is
    visible. Keep the summary, actions and keyboard focus clear of the
    notification. Preserve scrolling for long technical details.
  - [x] Check button bounds against the dialog and viewport, hit-test both
    actions and verify focus with Tab and Shift+Tab while the notice is
    present and after it clears. Repeat with Technical changes expanded.
    Exercise Escape, Cancel, pointer and Enter. Cancellation creates no
    version. Explicit confirmation creates one version. Verify blocked
    publication, existing form references and folder assignments remain intact.
- [x] **10.5 Visual comparison and accessibility · A10.5.**
  - [x] Compare steps 07, 11 and 14 with the [Phase 0 baseline](uat-web-usability-and-ia-phase0.md),
    [Phase 7 journeys](uat-web-usability-and-ia-phase7.md), applicable
    [Phase 8](uat-web-usability-and-ia-phase8.md) and Phase 9 views, and the
    final audit. Use 10.0 for matching interrupted states. Capture before
    and after at 1366 × 768, 390 × 844 and 1920 × 1080. Repeat both roles
    at actual 200% tab zoom from 1366 × 768 with native scrollbars.
  - [x] **Operator.** Inspect the unknown outcome, local and stored amounts,
    claim conflict, manual recovery, reopened draft, leave warning and
    focus after Stay and Escape. Log native warning events independently.
  - [x] **Admin.** Inspect the missing acknowledgement, both values, both
    choices, retained edits and saved state. Capture the publication dialog
    on opening and after notice dismissal, with details collapsed and expanded.
  - [x] Check accessible names, announced status, contrast, focus visibility,
    keyboard order, reflow and lack of overlap or page-wide overflow.
    Inspect every image and index sanitized evidence and measurements in
    `output/playwright/web-usability-ia/phase-10/`.
- [x] **10.6 Acceptance and release review.**
  - [x] Run focused regressions first, then both end-to-end journeys.
    Verify operator denial of admin routes, review save/reopen/completion,
    settings audit integrity and independent pipeline and form publication.
  - [x] Apply shared frontend build and version rules. Run the full suite,
    Pyright, documentation, link and diff checks. Update Relevant Files,
    guides and screenshots. Remove interim workarounds only after verification.
  - [x] Record exact commands, results, skips, limitations, evidence links
    and the release decision in `tasks/uat-web-usability-and-ia-phase10.md`.
    Update the PRD and verification log. Close only after A10.1–A10.5 pass.
    Keep unresolved findings open and preserve prior phase results.

### Phase 10 verification commands

Run from the repository root. Include any additional regression files in
the focused commands. Rebuild CSS when required by the shared rules.

```powershell
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_pending_work_visual.py test/visual/test_schema_review_visual.py test/visual/test_lookup_review_visual.py test/integration/test_review_ui_api.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_admin_governance_visual.py test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_admin_editor_usability.py test/visual/test_pipeline_metadata_visual.py test/integration/test_new_ui_routes.py test/visual/test_ui_performance_assets.py test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
git diff --check
```

## Verification log

Replace each pending entry with the date, exact commands, outcomes, evidence
locations, observed limitations and remaining open tasks when work is performed.

| Phase | Commands and results | Visual evidence | Acceptance |
| --- | --- | --- | --- |
| 0 | 22 Dec 2026 · [Commands and outcomes](uat-web-usability-and-ia-phase0.md#verification-record) · 3 focused tests and 1 capture test passed | [115 images](../output/playwright/web-usability-ia/phase-0/index.md) · 19 cases at 3 sizes | A0 passed · [limitations and open findings](uat-web-usability-and-ia-phase0.md#results-and-ownership) |
| 1 | 22 Dec 2026 · [Commands and outcomes](uat-web-usability-and-ia-phase1.md#verification-commands) · 110 distinct repository tests and 2 capture tests passed · CSS, release checks and Pyright passed | [40 images](../output/playwright/web-usability-ia/phase-1/index.md) · step 07 at 3 sizes | A1.1–A1.4 passed · [comparison and scope](uat-web-usability-and-ia-phase1.md) |
| 2 | 23 Dec 2026 · [Commands and outcomes](uat-web-usability-and-ia-phase2.md#verification-commands) · 81 repository tests and 1 capture passed · CSS, release checks and Pyright passed | [45 images](../output/playwright/web-usability-ia/phase-2/index.md) · 3 sizes | A2.1–A2.4 passed · [comparison](uat-web-usability-and-ia-phase2.md#comparison) |
| 3 | 23 Dec 2026 · [Commands and outcomes](uat-web-usability-and-ia-phase3.md#verification-commands) · 79 repository tests and 1 capture passed · CSS, release checks and Pyright passed | [31 images](../output/playwright/web-usability-ia/phase-3/index.md) · 3 sizes | A3.1–A3.3 passed · [comparison](uat-web-usability-and-ia-phase3.md#comparison) |
| 4 | 23 Dec 2026 · [Commands and outcomes](uat-web-usability-and-ia-phase4.md#verification-commands) · 103 distinct repository tests and 2 capture checks passed · CSS, release checks and Pyright passed | [55 images](../output/playwright/web-usability-ia/phase-4/index.md) · 3 sizes | A4.1–A4.4 passed · [comparison](uat-web-usability-and-ia-phase4.md#comparison) |
| 5 | 23 Dec 2026 · [Commands and outcomes](uat-web-usability-and-ia-phase5.md#verification-commands) · 126 distinct tests and one capture check passed · CSS, release checks and Pyright passed | [55 images](../output/playwright/web-usability-ia/phase-5/index.md) · 3 sizes | A5.1–A5.4 passed · [comparison](uat-web-usability-and-ia-phase5.md#comparison) |
| 6 | 23 Dec 2026 · [Commands and outcomes](uat-web-usability-and-ia-phase6.md#verification-commands) · 90 distinct repository tests and one capture check passed · CSS, release checks and Pyright passed | [36 images](../output/playwright/web-usability-ia/phase-6/index.md) · 3 sizes | A6.1–A6.3 passed · [comparison](uat-web-usability-and-ia-phase6.md#comparison) |
| 7 | 23 Dec 2026 · [Commands and outcomes](uat-web-usability-and-ia-phase7.md#verification-commands) · 2,301 passed, 6 skipped, 1 warning · CSS, release checks, Pyright and diff checks passed | [305 new images and 57 baseline views](../output/playwright/web-usability-ia/phase-7/index.md) · 19 steps at 3 sizes and both roles at 100% and 200% | A7 passed · [Findings and scope](uat-web-usability-and-ia-phase7.md#findings-resolved-during-verification) |
| 8 | 24 Dec 2026 · [Commands and results](uat-web-usability-and-ia-phase8.md#verification-commands) · 150 focused passes · full suite 2,308 passed, 6 skipped, 1 warning · CSS, release checks, Pyright and diff checks passed | [268 new images and 42 baseline views](../output/playwright/web-usability-ia/phase-8/index.md) · 7 audit steps at 3 widths and both journeys at 200% | A8 passed · [Findings and scope](uat-web-usability-and-ia-phase8.md#findings-and-results) |
| 9 | 24 Dec 2026 · [Commands and results](uat-web-usability-and-ia-phase9.md#verification-commands) · 137 focused cases · full suite 2,320 passed, 6 skipped, 1 warning · CSS, release checks, Pyright and diff checks passed | [168 new images and 18 reference views](../output/playwright/web-usability-ia/phase-9/index.md) · steps 07 and 11, three sizes and 200% zoom | A9 passed · [Findings and limits](uat-web-usability-and-ia-phase9.md#findings-and-results) |
| 10 | 26 Dec 2026 · [Commands and outcomes](uat-web-usability-and-ia-phase10.md#verification-commands) · 2,330 passed, 6 skipped, 1 missing report link fixed and all 17 documentation tests passed on rerun · Pyright and 16 release graphs passed | [172 images](../output/playwright/web-usability-ia/phase-10/index.md) · 07, 11, 14 at three sizes and both journeys at 100% and 200% | A10.1–A10.5 passed · Go for GitHub main |
