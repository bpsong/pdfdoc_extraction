# Implementation checklist — DocFlow web usability and information architecture

[Product requirements and acceptance criteria](prd-web-usability-and-ia.md) · 21 December 2026

**Phases 0–22 complete.** [Phase 22 verification](uat-web-usability-and-ia-phase22.md)
closed [all five findings](prd-web-usability-and-ia.md#a22--regression-hardening)
from the 2 January 2027 review. Local regression sign-off passed.

[Phase 21 verification](uat-web-usability-and-ia-phase21.md)
closed all [seven findings](prd-web-usability-and-ia.md#a21--manual-split-recovery-and-information-accuracy).
Both Manual Split recovery cases passed for operators and administrators.

[Phase 20 verification](uat-web-usability-and-ia-phase20.md) passed locally.
The [six Phase 20 findings](prd-web-usability-and-ia.md#a20--unsaved-split-protection-and-consistent-recovery)
are closed. Both role journeys and the full regression suite passed.

[Phase 19 verification](uat-web-usability-and-ia-phase19.md)
closed OP-21, SH-03, AD-19, SH-04 and AD-20 locally. Both role journeys
and the full regression suite passed. See the [acceptance criteria](prd-web-usability-and-ia.md#a19--review-accuracy-and-error-recovery).

[Phase 18 verification](uat-web-usability-and-ia-phase18.md)
closed AD-16 through AD-18 and OP-19 through OP-20 locally. The unrelated
save and restart checks passed, lifting the AD-16 release block.

[Phase 17 verification](uat-web-usability-and-ia-phase17.md)
closed AD-13 through AD-15 and OP-17 through OP-18 locally.
[Phase 16 verification](uat-web-usability-and-ia-phase16.md)
closed OP-16 and SH-02 locally. [Phase 15 verification](uat-web-usability-and-ia-phase15.md)
closed OP-14, OP-15, AD-12 and SH-01 locally. [Phase 14 verification](uat-web-usability-and-ia-phase14.md)
closed OP-13 and AD-11 locally. See the
[Phase 13 verification](uat-web-usability-and-ia-phase13.md),
[Phase 12 verification](uat-web-usability-and-ia-phase12.md) and
[Phase 11 results and deployment considerations](uat-web-usability-and-ia-phase11.md).

[Phase 10 results](uat-web-usability-and-ia-phase10.md) · [Baseline](uat-web-usability-and-ia-phase0.md) · [Review results](uat-web-usability-and-ia-phase1.md) · [Processing results](uat-web-usability-and-ia-phase2.md) · [Validation and catalog results](uat-web-usability-and-ia-phase3.md) · [Document work results](uat-web-usability-and-ia-phase4.md) · [Editor and folder results](uat-web-usability-and-ia-phase5.md) · [Settings and audit results](uat-web-usability-and-ia-phase6.md) · [End-to-end results](uat-web-usability-and-ia-phase7.md) · [Phase 8 results](uat-web-usability-and-ia-phase8.md) · [Phase 9 results](uat-web-usability-and-ia-phase9.md). The December audit supplies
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
- Keep work in the production UI, tests and guides except for the PRD's
  scoped server safeguards. Preserve existing routes, role checks, CSRF,
  same-origin previews, request shapes except for A11.2 and A22.2,
  SQLite state, validation rules and immutable versions.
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
| 11 | 07, 11 | Preserve typing across replies, reject stale settings writes and enable keyboard recovery | A11.1–A11.4 |
| 12 | 07, 11 | Protect corrections after gateway timeouts and enable keyboard recovery after uncertain release | A12.1–A12.4 |
| 13 | 07, 11 | Preserve admin intent through late commits and recover added, removed and cleared rows | A13.1–A13.3 |
| 14 | 07, 11 | Prevent silent conversion of review quantities and integer settings | A14.1–A14.3 |
| 15 | 07, 11 | Preserve numeric editing and display the values that will be saved | A15.1–A15.5 |
| 16 | 07, 11 | Show list changes and explain integer range errors | A16.1–A16.3 |
| 17 | 06, 07, 11 | Verify effective settings, keep list focus and clarify removals | A17.1–A17.6 |
| 18 | 06, 07, 11 | Protect legacy settings, refresh runtime status, identify retained lines and keep queue focus | A18.1–A18.6 |
| 19 | 06, 07, 11 | Verify replacement lines and recover from failed pagination, settings conflicts and unavailable settings | A19.1–A19.6 |
| 20 | 03, 05, 06, 11, 15 | Protect split edits, recover queue and folder pages, keep the overview current and retain report focus | A20.1–A20.7 |
| 21 | 03, 05, 11, 15 | Verify interrupted split writes, distinguish stale or unavailable data and clarify folder identity, paging and access | A21.1–A21.8 |
| 22 | 03, 05, 07, 11, 15 | Reconcile late decisions, protect shared timeout changes, refresh folder identity and preserve keyboard focus | A22.1–A22.6 |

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
| `modules/api_router.py`, `modules/services/` | Contract references for scope, progress, permissions and validation. Phase 11 permits the narrow settings change below. |
| `modules/services/admin_settings_service.py`, `modules/api_router.py`, `web/static/js/admin-dashboard/{api,controller,index}.js` | Conditional updates, rollback and conflict handling using existing repository transactions |
| `web/static/js/human-review/{controller,view,field-view,form-errors,index,lookup-review,validation-view}.js`, `web/templates/human_review.html`, `web/static/css/app.css` | Active edits, keyboard recovery and synchronized imports |
| `web/templates/{admin_dashboard,app_base,login}.html`, `test/visual/{test_human_review_modules,test_operator_page_modules,test_ui_performance_assets}.py` | Asset versions and release assertions |
| `test/visual/{test_pending_work_visual,test_schema_review_visual}.py`, `test/services/test_admin_settings_service.py`, `test/integration/{test_pipeline_dry_run,test_new_ui_routes}.py` | Timing, keyboard, concurrent writers, rollback, API compatibility and permissions |
| `docs/operator/{reviewing-extracted-data,troubleshooting}.md`, `docs/operator/assets/review-copy.png`, `docs/admin/accounts-and-settings.md`, `docs/admin/assets/settings-write-conflict.png` | Recovery and comparison walkthroughs |
| `docs/it-support/incident-runbooks.md`, `docs/developer/testing-and-verification.md`, `docs/reference/api-contracts.md`, `tasks/uat-web-usability-and-ia-phase11.md` | Support, regression checks, settings contract and release evidence |
| `test/helpers_visual.py`, `test/visual/`, `test/integration/` | Isolated server fixtures, browser journeys, API and persistence regressions |
| `docs/operator/`, `docs/admin/`, `docs/reference/glossary.md` | Role guides, terminology, desk guide and associated synthetic screenshots |
| `web/static/js/app.js`, `web/static/js/admin-dashboard/{controller,index}.js`, `web/static/js/human-review/{controller,view,field-view,form-errors,index,lookup-review,validation-view}.js` | Phase 12 gateway response handling, release recovery and synchronized imports |
| `web/static/css/app.css`, `web/templates/{app_base,login,human_review,admin_dashboard}.html` | Release alert focus and asset versions |
| `test/visual/{test_pending_work_visual,test_schema_review_visual,test_lookup_review_visual}.py` | Committed and uncommitted gateway responses, rejection controls, recovery and lookup protections |
| `test/integration/test_new_ui_routes.py`, `test/visual/{test_human_review_modules,test_operator_page_modules,test_ui_performance_assets}.py` | Route and asset version checks |
| `docs/operator/{reviewing-extracted-data,troubleshooting}.md`, `docs/operator/assets/release-instructions.png`, `docs/admin/accounts-and-settings.md` | Timeouts, read-only recovery and settings comparison |
| `docs/it-support/incident-runbooks.md`, `docs/developer/testing-and-verification.md`, [Phase 12 report](uat-web-usability-and-ia-phase12.md) | Support guidance, gateway simulations and release evidence |
| `web/static/js/admin-dashboard/{controller,index}.js`, `web/templates/admin_dashboard.html` | Preserve unresolved settings and load the updated dashboard |
| `web/static/js/human-review/{controller,model,field-view,form-errors,index,lookup-review,validation-view,view}.js`, `web/templates/human_review.html` | Track row identity across saves, present accessible recovery entries and load the updated editor |
| `test/visual/{test_pending_work_visual,test_human_review_modules,test_ui_performance_assets,test_operator_page_modules}.py`, `test/integration/test_new_ui_routes.py` | Delayed commits, row changes, keyboard recovery and asset versions |
| `docs/operator/{reviewing-extracted-data,troubleshooting}.md`, `docs/operator/assets/row-recovery.png` | Copy row changes before leaving review |
| `docs/admin/accounts-and-settings.md`, `docs/admin/assets/settings-delay.png` | Handle delayed settings writes |
| `docs/it-support/incident-runbooks.md`, `docs/developer/testing-and-verification.md` | Diagnose uncertain writes and reproduce both regressions |
| `tasks/{prd-web-usability-and-ia,tasks-web-usability-and-ia}.md`, [Phase 13 report](uat-web-usability-and-ia-phase13.md) | Requirements, checklist, evidence and release decision |
| `web/static/js/human-review/{controller,model,field-view,form-errors,index,lookup-review,validation-view,view}.js`, `web/templates/human_review.html` | Preserve numeric edits, block invalid actions, identify affected rows and load the updated modules |
| `web/static/js/admin-dashboard/{view,controller,index}.js`, `web/templates/admin_dashboard.html`, `modules/services/admin_settings_service.py` | Validate integer settings before submission and reject fractional API writes atomically |
| `web/static/css/app.css`, `web/templates/{app_base,login}.html` | Strengthen invalid-field focus and refresh the shared stylesheet |
| `test/visual/{test_pending_work_visual,test_review_validation_visual,test_admin_governance_visual}.py` | Check integer editing, business validation, recovery and focus |
| `test/services/test_admin_settings_service.py`, `test/integration/test_pipeline_dry_run.py` | Verify API rejection and unchanged settings, versions and events |
| `test/integration/test_new_ui_routes.py`, `test/visual/{test_human_review_modules,test_ui_performance_assets,test_operator_page_modules}.py` | Check module and stylesheet versions |
| `docs/operator/{reviewing-extracted-data,troubleshooting}.md`, `docs/operator/assets/quantity-error.png` | Explain whole-number errors and corrections |
| `docs/admin/accounts-and-settings.md`, `docs/admin/assets/settings-number.png` | Show how to correct a rejected settings change |
| `docs/it-support/incident-runbooks.md`, `docs/reference/api-contracts.md`, `docs/developer/testing-and-verification.md` | Document numeric rejection, support and verification |
| `tasks/{prd-web-usability-and-ia,tasks-web-usability-and-ia}.md`, [Phase 14 report](uat-web-usability-and-ia-phase14.md) | Requirements, acceptance record and release decision |
| `web/static/js/numeric-input.js` | Compare entered digits, scale, exponent and step with the value the browser can submit |
| `web/static/js/human-review/{controller,model,field-view,form-errors,view,index,lookup-review,validation-view}.js`, `web/templates/human_review.html` | Keep numeric text through Source changes, guard redraws, show cell differences, support keyboard preview and refresh imports |
| `web/static/js/admin-dashboard/{controller,view,index}.js`, `web/templates/admin_dashboard.html` | Distinguish incomplete, empty and fractional settings and refresh imports |
| `test/visual/{test_pending_work_visual,test_review_validation_visual,test_human_review_modules}.py` | Reproduce numeric and conflict findings, test recovery, decimal validation and keyboard preview |
| `test/visual/{test_ui_performance_assets,test_operator_page_modules}.py`, `test/integration/test_new_ui_routes.py` | Verify versioned module delivery |
| `docs/operator/{reviewing-extracted-data,troubleshooting}.md`, `docs/operator/assets/price-preview.png` | Explain decimals, unfinished fields and numeric comparisons |
| `docs/admin/accounts-and-settings.md`, `docs/admin/assets/settings-unfinished.png` | Explain conflict choices when a number is unfinished |
| `docs/it-support/incident-runbooks.md`, `docs/developer/testing-and-verification.md` | Troubleshooting guidance and regression steps |
| `tasks/{prd-web-usability-and-ia,tasks-web-usability-and-ia}.md`, [Phase 15 report](uat-web-usability-and-ia-phase15.md) | Requirements, task tracking and release review |
| `tasks/{prd-web-usability-and-ia,tasks-web-usability-and-ia}.md` | Phase 16 scope, acceptance criteria and [verification report](uat-web-usability-and-ia-phase16.md) |
| `tasks/{prd-web-usability-and-ia,tasks-web-usability-and-ia}.md` | Phase 17 requirements, regression cases, visual checks and release criteria |
| `modules/services/{review_timeout,admin_settings_service,review_service}.py` | Shared timeout bounds, legacy fallback, settings validation and queue preference |
| `web/server.py`, `web/templates/{admin_dashboard,review_queue,human_review}.html` | Bind active timeout and effective page size to the authorized pages and refresh assets |
| `web/static/js/admin-dashboard/{view,controller,index}.js`, `web/static/js/review-queue/{controller,index}.js` | Saved and active settings, range errors, queue initialization and restored choices |
| `web/static/js/human-review/{field-view,view,controller,form-errors,index,lookup-review,validation-view}.js` | Keyboard focus, accessible actions, ordered results and module versions |
| `test/services/test_review_service.py`, `test/integration/{test_pipeline_dry_run,test_new_ui_routes}.py` | Claim safety, conditional rejection and queue route isolation |
| `test/visual/{test_review_effective_settings,test_pending_work_visual,test_schema_review_visual,test_review_validation_visual}.py` | Settings persistence, queue behavior, list editing, range guidance and positional previews |
| `test/visual/{test_human_review_modules,test_operator_page_modules,test_ui_performance_assets}.py` | Verify versioned browser modules |
| `docs/admin/accounts-and-settings.md`, `docs/admin/assets/timeout-restart.png`, `docs/operator/reviewing-extracted-data.md`, `docs/operator/assets/tag-removal.png` | Explain active versus saved values, queue defaults and shifted positions |
| `docs/it-support/incident-runbooks.md`, `docs/reference/{api-contracts,tasks/review-gate}.md`, `docs/developer/testing-and-verification.md` | Recovery, API constraints and verification procedure |
| [Phase 17 report](uat-web-usability-and-ia-phase17.md) | Restart evidence, regression results and release decision |
| `tasks/{prd-web-usability-and-ia,tasks-web-usability-and-ia}.md` | Phase 18 acceptance criteria, regression plan, visual comparisons and AD-16 release decision |
| `modules/services/admin_settings_service.py`, `web/server.py`, `web/templates/admin_dashboard.html` | Check saved timeouts before conversion, protect both writers and return runtime status on authorized reads |
| `web/static/js/admin-dashboard/{view,controller,index}.js` | Preserve invalid values, refresh active minutes and explain failed verification |
| `web/static/js/human-review/{view,controller,field-view,form-errors,lookup-review,validation-view,index}.js`, `web/templates/human_review.html` | Include visible row context in the ordered result and align release imports |
| `web/static/js/review-queue/{controller,index}.js`, `web/templates/review_queue.html` | Keep keyboard focus and announce successful page changes |
| `test/services/test_admin_settings_service.py`, `test/integration/test_pipeline_dry_run.py` | Invalid YAML and overrides, explicit correction, authorization and genuine write conflicts |
| `test/visual/{test_review_integrity,test_schema_review_visual}.py` | Runtime refresh, row identity, hidden data, focus and live-region regressions |
| `test/integration/test_new_ui_routes.py`, `test/visual/{test_human_review_modules,test_operator_page_modules,test_ui_performance_assets}.py` | Verify all three updated feature releases |
| `docs/admin/accounts-and-settings.md`, `docs/admin/assets/legacy-timeout.png`, `docs/it-support/incident-runbooks.md` | Explain explicit legacy correction and in-page restart verification |
| `docs/operator/reviewing-extracted-data.md`, `docs/operator/assets/line-item-result.png` | Retained line identifiers and keyboard navigation between pages |
| `docs/reference/api-contracts.md`, `docs/developer/testing-and-verification.md` | Runtime metadata, exact expected values and reproduction steps |
| [Phase 18 report](uat-web-usability-and-ia-phase18.md) | Restart measurements, regression outcomes, role journeys, evidence index and release decision |
| `tasks/{prd-web-usability-and-ia,tasks-web-usability-and-ia}.md` | Phase 19 requirements, regression cases, visual evidence plan and sign-off criteria |
| `web/static/js/human-review/view.js`, `web/static/js/review-queue/controller.js` | Ordered replacement comparisons, requested offsets, inline paging errors, Retry focus and announcements |
| `web/static/js/admin-dashboard/controller.js`, `web/templates/admin_dashboard.html` | Track unresolved choices separately from observed settings and recover an unavailable settings panel |
| `web/static/js/{admin-dashboard,review-queue}/index.js`, `web/static/js/human-review/{controller,field-view,form-errors,index,lookup-review,validation-view}.js`, `web/templates/{human_review,review_queue}.html` | Phase 19 browser release references |
| `test/visual/{test_review_recovery,test_review_integrity,test_schema_review_visual}.py` | Queue reads, conflicts, first load, persisted line replacements and escaped schema values |
| `test/visual/{test_human_review_modules,test_operator_page_modules,test_ui_performance_assets}.py`, `test/integration/test_new_ui_routes.py` | Check the three recovery-19 release graphs |
| `docs/operator/reviewing-extracted-data.md`, `docs/operator/assets/{queue-retry,line-replacement}.png` | Retrying a page and verifying a replacement with an empty identifier |
| `docs/admin/accounts-and-settings.md`, `docs/admin/assets/{settings-unavailable,timeout-cancel}.png`, `docs/it-support/incident-runbooks.md` | Retry, saved values after Cancel and restart decisions |
| `docs/developer/testing-and-verification.md`, [Phase 19 report](uat-web-usability-and-ia-phase19.md) | Regression procedure, results, historical comparisons and local evidence |
| `tasks/{prd-web-usability-and-ia,tasks-web-usability-and-ia}.md` | Phase 20 requirements, acceptance criteria, regression and visual test plan |
| `web/static/js/manual-split-review/index.js`, `web/templates/manual_split_review.html` | Split release confirmation, saved boundary comparison, claim verification and focus |
| `web/static/js/review-queue/{index,controller,view}.js`, `web/templates/review_queue.html` | Query recovery, return context and consistent pager state |
| `web/static/js/admin-dashboard/{index,controller}.js`, `web/templates/admin_dashboard.html` | Independent overview availability and response ordering |
| `web/static/js/{reports,watch-folders}/{index,controller}.js`, `web/templates/{reports,watch_folders}.html` | Confirmed folder pages, local errors and report refresh focus |
| `test/visual/{test_manual_split_ui,test_review_recovery,test_dashboard_recovery}.py` | Phase 20 browser regressions with disposable state |
| `test/visual/{test_operator_page_modules,test_ui_performance_assets}.py`, `test/integration/{test_new_ui_routes,test_watch_folder_management_api}.py` | Feature release references for recovery-20 |
| `docs/operator/{manual-splitting,reviewing-extracted-data,monitoring-and-results}.md`, `docs/operator/assets/{split-release,queue-query-retry}.png` | Release, queue recovery and keyboard use |
| `docs/admin/{accounts-and-settings,managing-watch-folders}.md`, `docs/admin/assets/{overview-unavailable,folder-activity-retry}.png` | Overview and folder activity recovery |
| `docs/developer/testing-and-verification.md`, `tasks/uat-web-usability-and-ia-phase20.md` | Reproduction, verification results, evidence and scope |
| `tasks/{prd-web-usability-and-ia,tasks-web-usability-and-ia}.md` | Phase 21 scope, acceptance criteria, regression cases, visual comparisons and release decision criteria |
| `web/static/js/manual-split-review/index.js`, `web/templates/manual_split_review.html` | Reconcile interrupted drafts and decisions, guard editing and fit actions on mobile |
| `web/static/js/reports/{api,controller,index}.js`, `web/templates/reports.html` | Report availability, folder identification, last-page behavior and access guidance |
| `web/static/js/admin-dashboard/{controller,index}.js`, `web/templates/admin_dashboard.html` | Settings freshness independent of the overview |
| `web/static/js/watch-folders/{controller,index,view}.js`, `web/templates/watch_folders.html` | Activity labels, configuration history and page boundaries |
| `test/visual/{test_split_recovery,test_report_availability,test_dashboard_recovery}.py` | Phase 21 browser regressions for both accounts |
| `test/integration/{test_new_ui_routes,test_watch_folder_management_api}.py`, `test/visual/{test_operator_page_modules,test_ui_performance_assets}.py` | Release references for the updated browser modules |
| `docs/operator/{manual-splitting,monitoring-and-results}.md`, `docs/operator/assets/{split-check-status,reports-unavailable}.png` | Recover interrupted saves and distinguish unavailable counts from zero |
| `docs/admin/{accounts-and-settings,managing-watch-folders}.md`, `docs/admin/assets/{timeout-last-known,folder-batch-links,folder-batches-end}.png` | Interpret last known settings, batch identity and paging |
| `docs/developer/testing-and-verification.md`, `tasks/uat-web-usability-and-ia-phase21.md` | Reproduction, comparisons, regression results and release assessment |
| `web/static/js/human-review/{view,form-errors,field-view,controller,index,lookup-review,validation-view}.js`, `web/templates/human_review.html` | List and cell comparisons, range guidance and versioned imports |
| `web/static/js/numeric-input.js`, `web/static/js/admin-dashboard/{controller,index,view}.js`, `web/templates/admin_dashboard.html` | Shared integer limits, settings feedback and asset versions |
| `test/visual/{test_pending_work_visual,test_schema_review_visual,test_review_validation_visual}.py` | List comparisons, integer boundaries, accessible errors, blocked requests and correction |
| `test/visual/{test_human_review_modules,test_operator_page_modules,test_ui_performance_assets}.py`, `test/integration/test_new_ui_routes.py` | Updated release references for both features |
| `docs/operator/reviewing-extracted-data.md`, `docs/operator/assets/tag-preview.png` | Verify tag replacements and interpret position changes |
| `docs/admin/accounts-and-settings.md`, `docs/admin/assets/settings-range.png` | Recover from oversized settings without losing edits |
| `tasks/{prd-web-usability-and-ia,tasks-web-usability-and-ia}.md` | Phase 22 requirements, implementation order, regression and visual acceptance plan |
| `web/static/js/manual-split-review/index.js`, `web/templates/manual_split_review.html` | R1 · Reconcile successful but delayed draft responses |
| `modules/services/admin_settings_service.py`, `modules/api_router.py` | R2 · Compare the shared timeout, serialize writers and restore configuration after failed commits |
| `web/static/js/reports/{index,controller}.js`, `web/templates/reports.html` | R3 and R5 · Refresh folder names and respect focus after Task history closes |
| `web/static/js/human-review/{controller,view}.js`, `web/templates/human_review.html` | R4 · Verify uncertain completion and protect corrections |
| `web/static/js/human-review/{index,field-view,form-errors,lookup-review,validation-view}.js` | Human Review import versions for recovery-22 |
| `test/visual/{test_delayed_responses,test_report_availability}.py` | Both roles, delayed responses, keyboard recovery, folder and access checks |
| `test/integration/test_admin_review_split_settings_api.py`, `test/services/test_admin_settings_service.py` | Timeout comparison, concurrency, rollback, audit and restart |
| `test/visual/{test_human_review_modules,test_operator_page_modules}.py`, `test/integration/test_new_ui_routes.py` | Asset versions on authenticated routes and module imports |
| `docs/operator/{manual-splitting,reviewing-extracted-data,monitoring-and-results,troubleshooting}.md`, `docs/admin/{accounts-and-settings,managing-watch-folders}.md`, `docs/reference/api-contracts.md`, `docs/developer/testing-and-verification.md` | Recovery, folder identity, keyboard navigation, client migration and verification |
| `docs/operator/assets/{split-verify-draft,review-check-status}.png`, `docs/admin/assets/folder-binding-id.png` | Synthetic views of keyboard recovery and the binding ID fallback |
| `tasks/uat-web-usability-and-ia-phase22.md` | Phase 22 acceptance record and evidence by finding |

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

## Phase 11 — Editing continuity and concurrent update safeguards

**Prerequisite** — [Phase 10](uat-web-usability-and-ia-phase10.md) is complete.
Use the [A11 acceptance criteria](prd-web-usability-and-ia.md#a11--editing-continuity-and-concurrent-update-safeguards)
and the post-Phase 10 review of `5327887`. The [Phase 11 assessment](uat-web-usability-and-ia-phase11.md)
records the resolution of both release blockers and keyboard recovery.

- [x] **11.0 Establish the baseline and reproduce all three findings.**
  - [x] Use a disposable SQLite database, synthetic review, operator and
    two admin tabs. Record initial draft, claim, settings, versions and
    audit counts. Capture steps 07 and 11 before changing behavior.
  - [x] Add failing regressions for a response between keystrokes, an
    update after the freshness check and inaccessible recovery values.
    Synchronize requests with explicit barriers. Record focus, values
    and persisted outcomes independently of screenshots. Keep tests
    runnable without ignored local scripts or an active deployment.
- [x] **11.1 OP-08 · Human Review · High · A11.1.**
  - [x] Preserve the active edit through successful acknowledgement and
    verified recovery. Avoid replacing or reformatting an active input.
    Preserve selection, keyboard focus and the current row in view.
  - [x] Submit 72 from 70, hold the accepted response, clear the field
    and type 7. Deliver the response, then type 5 with the keyboard
    without clicking or filling again. Assert 75, Unsaved changes, an
    exit warning and stored 72. Explicitly save, reopen and verify 75
    with exactly two draft writes and no completion or release.
  - [x] Repeat with the accepted reply dropped and the verification read
    delayed. Also cover rejection, matching values, a cleared input,
    decimal entry, text selection and a nested table cell. Verify a late
    response cannot steal focus after the user tabs to another field.
    Recheck validation, Preview Diff, lookup exclusions and claim loss.
- [x] **11.2 AD-08 · Overview & Settings · High · A11.2.**
  - [x] Review [architecture](../docs/design_architecture.md) and the
    settings callers. Specify the precondition, safe conflict response,
    compatibility and tests for missing or malformed expectations.
    Limit contract changes to the existing settings endpoint.
  - [x] Enforce the comparison and partial update in one SQLite transaction.
    Keep orchestration in the service and persistence in the repository.
    Verify rollback of settings, active configuration, version and audit
    changes together. Keep runtime state consistent after failure.
  - [x] With independent connections, start at page size 25. Pause A's
    PUT of 87 after its successful GET but before persistence. Commit
    B's 43, resume A and assert conflict, stored 43, one new version and
    one update event. Exercise actual concurrent writers as well as
    ordered requests. Reject a conflicting multi-field patch in full.
  - [x] In the browser verify the field name, 87 and 43, retained edits,
    exit protection and focus after Cancel and Escape. Use saved value
    adopts 43. Keep my edit retains 87. Neither choice sends a PUT.
    Explicit Save stores 87 with one additional version and event.
    Repeat with a third competing edit before that save.
  - [x] Cover equal values, unrelated timeout changes, failed reads,
    rejected writes, lost replies and repeated submissions. Verify no
    blind retries or duplicate events. Recheck operator denial, CSRF,
    value validation, unknown keys and sensitive-data redaction.
- [x] **11.3 OP-09 · Human Review · Medium · A11.3.**
  - [x] Provide announced instructions and keyboard-accessible read-only
    corrections when a save cannot be verified. Preserve the claim and
    revision safeguards. Keep the exit warning until explicit discard.
  - [x] Simulate a failed verification read, expired and transferred
    claims and a newer revision separately. Use Tab and Shift+Tab to
    reach and leave the values. Select and copy a long correction and
    a nested cell using the keyboard. Verify the copied text in an
    isolated browser context using synthetic values only.
  - [x] Verify visible labels and row context for zero, false and empty
    values. Attempt typing, paste and blocked actions. Assert no edits,
    writes, lookup adoption or automatic clipboard changes. Verify Stay,
    discard, reload and session expiry without leaking recovery data.
- [x] **11.4 Visual and accessibility checks · A11.4.**
  - [x] Compare steps 07 and 11 against applicable Phase 0, 7, 8, 9 and
    10 views and `output/playwright/web-usability-ia/post10-review/`.
    Use 11.0 for exact timing states. Capture before and after at
    1366 × 768, 390 × 844 and 1920 × 1080, plus actual 200% browser
    zoom from 1366 × 768 with native scrollbars.
  - [x] Capture the operator's partial 7, continued 75, unsaved feedback,
    reopened draft and unverified recovery with a selected long value
    and nested cell. Verify visible focus, caret where supported, scroll
    stability, readable instructions and access without a pointer.
  - [x] Capture both admin tabs, the stale update comparison, cancellation,
    both choices and the final saved value. Check contrast, accessible
    names, status announcements, keyboard order, wrapped values and
    unobscured actions. Verify no page-wide horizontal overflow.
  - [x] Inspect and index sanitized images and measurements under
    `output/playwright/web-usability-ia/phase-11/`. Record request
    ordering, selection, clipboard assertions and audit counts separately.
- [x] **11.5 Acceptance and release review · A11.1–A11.4.**
  - [x] Run focused regressions and repeat both role journeys at 100%
    and 200% zoom. Verify review completion and export, role boundaries,
    settings audit integrity, publication and unchanged assignments.
  - [x] Update operator, admin, support and developer guides, API reference,
    screenshots and Relevant Files. Apply shared CSS and asset version
    rules. Run the full suite, Pyright, documentation, link and diff checks.
  - [x] Record commands, passes, skips, limitations, evidence and a fresh
    release decision in `tasks/uat-web-usability-and-ia-phase11.md`.
    Update PRD status and verification log. Close only after all criteria
    pass and record any unresolved work explicitly.

### Phase 11 verification commands

Run from the repository root. Include any new regression files and record
the visual capture commands. Rebuild CSS when required by the shared rules.

```powershell
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_pending_work_visual.py test/visual/test_schema_review_visual.py test/visual/test_lookup_review_visual.py test/integration/test_review_ui_api.py
.\.venv\Scripts\python.exe -m pytest -v test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api test/integration/test_api_edge_paths.py test/visual/test_admin_governance_visual.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_admin_editor_usability.py test/visual/test_ui_performance_assets.py test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
git diff --check
git status --short
```

## Phase 12 — Gateway timeouts and release recovery

**Prerequisite** — [Phase 11](uat-web-usability-and-ia-phase11.md) is complete.
Use [A12.1–A12.4](prd-web-usability-and-ia.md#a12--gateway-timeouts-and-release-recovery).
Keep the current role permissions, review lifecycle, settings preconditions,
API contracts and retry policy. No automatic resubmission or reclaim.

- [x] **12.0 Reproduce the post-Phase 11 findings.**
  - [x] Use synthetic reviews, two admin tabs and temporary SQLite state.
    Record starting claim, revision, settings, version and audit counts.
    Capture steps 07 and 11 before fixes, including the release warning.
  - [x] Add failing Playwright regressions for OP-10, AD-09 and OP-11.
    Hold responses at explicit request barriers. For committed cases,
    forward the real request once, verify success and substitute a 504
    gateway page before delivery. For uncommitted cases, intercept before
    forwarding. Check stored values independently of browser feedback.
- [x] **12.1 OP-10 · Human Review · High · A12.1.**
  - [x] Route ambiguous save outcomes through existing draft verification.
    Preserve local edits, focus, selection, unsaved feedback and exit guards.
  - [x] Submit 72 from 70, return to 70 before the 504 and verify stored 72.
    Test Back to Queue, Stay and reload cancellation. Save 70 explicitly,
    reopen at 70 and assert exactly two draft writes, no completion or release.
  - [x] Repeat with matching input, a reply between keystrokes and a nested
    correction. Cover failed verification, expired or transferred claim
    and newer revision. Assert safe read-only recovery when unverifiable.
- [x] **12.2 AD-09 · Overview & Settings · High · A12.2.**
  - [x] Preserve unconfirmed fields after ambiguous responses. Reconcile
    each field against a fresh read even if it matches the old baseline.
  - [x] Commit 87 from 25, deliver 504 and type 25. Exercise Refresh and
    Save Settings independently. Verify the comparison, Cancel, Escape,
    focus return, exit protection and both choices. Until explicit Save,
    assert one PUT, stored 87, one new version and one audit event.
  - [x] Keep 25 and save it separately. Verify only page size and its
    expected value are submitted and the second effective write adds
    exactly one version and event. Repeat with a competing 43 before
    save, an unrelated timeout edit, a failed read and an equal value.
    Preserve other edits and the Phase 11 atomic conflict safeguards.
- [x] **12.3 OP-11 · Human Review · Medium · A12.3.**
  - [x] Edit amount to 78, a long supplier name and a nested quantity.
    Choose Discard and release. Drop the accepted response and separately
    fail the ownership read. Check changed and expired claims too.
  - [x] Reuse read-only recovery without requiring a previous draft save.
    Verify alert focus, Tab and Shift+Tab, field and row labels, keyboard
    selection and exact manual clipboard contents for each correction.
    Check false, zero and empty values. No automatic copying or storage.
  - [x] Attempt typing, paste, lookup adoption, revalidation, Save Draft,
    Complete Review and repeated release. Verify no mutations. Check reload,
    session expiry, normal discard and rejected release with retained ownership.
- [x] **12.4 Regression, visual and accessibility checks · A12.4.**
  - [x] For both saves, exercise 502, 503 and 504 with and without a
    committed write, including non-JSON responses. Contrast dropped
    connections and definite validation or conflict responses. Verify no
    blind retry, false success or duplicate effects. Recheck session expiry,
    CSRF, operator denial and completion locking.
  - [x] Compare steps 07 and 11 with applicable Phase 0, 7, 8, 9, 10 and 11
    baselines. Use 12.0 for missing timing states. Capture before and after
    at 1366 × 768, 390 × 844 and 1920 × 1080 plus actual 200% Chromium
    zoom from 1366 × 768 with native scrollbars.
  - [x] Capture pending verification, stored 72 versus local 70, exit warning,
    reopened 70, uncertain release instructions and selected long and nested
    values. Capture admin uncertainty, 25 versus 87, cancellation, both
    resolutions and final save. Check visible focus, reading and tab order,
    announcements, contrast, wrapping, unobscured actions and page overflow.
  - [x] Index sanitized screenshots, focus and viewport measurements under
    `output/playwright/web-usability-ia/phase-12/`. Record request ordering,
    clipboard assertions, stored values and audit counts separately.
- [x] **12.5 Acceptance and release review · A12.1–A12.4.**
  - [x] Run the [Phase 11 verification commands](#phase-11-verification-commands)
    with the new regressions. Repeat both role journeys at 100% and 200%.
    Verify review completion and export, settings history, authorization,
    publication and unchanged assignments.
  - [x] Update affected guides, screenshots and Relevant Files. Follow asset
    version and CSS build rules. Check documentation links and review the diff.
  - [x] Record commands, results, skips, visual comparisons, limitations and
    release decision in `tasks/uat-web-usability-and-ia-phase12.md`. Update
    PRD status and verification log. Close only after all A12 criteria pass.

## Phase 13 — Delayed writes and line item recovery

**Prerequisite** — [Phase 12](uat-web-usability-and-ia-phase12.md) is complete.
Use [A13.1–A13.3](prd-web-usability-and-ia.md#a13--delayed-writes-and-line-item-recovery).
Preserve the existing APIs, role boundaries, review lifecycle, conditional
settings writes and manual save decisions.

- [x] **13.0 Establish the baseline and reproduce both findings.**
  - [x] Use disposable SQLite state, synthetic invoices, an operator and
    two admin tabs. Record initial claim, revision, rows, page size, versions
    and audit counts. Capture steps 07 and 11 before changing behavior.
  - [x] Add failing browser regressions with explicit request barriers.
    Return a simulated 504, finish the first recovery read, then deliver
    the original write to the server exactly once. Distinguish this from
    the Phase 12 commit-before-timeout case and a write never forwarded.
  - [x] Reproduce removal of the only row with quantity 2. Verify the
    submitted correction contains `line_items: []`, the recovery list is
    missing and the stored row returns after confirmed reload.
- [x] **13.1 AD-10 · Overview & Settings · High · A13.1.**
  - [x] Track unresolved intent per edited setting across matching reads.
    Explain uncertainty and the available choices, including when the
    write never arrives. Document limits of client-side verification and
    evaluate any server tracking proposal separately from this scope.
  - [x] Submit 87 from 25, receive 504, enter 25 and Refresh twice while
    25 is still stored. Verify warnings on navigation, reload and close.
    After the delayed commit, test Refresh and Save Settings separately.
    Require a named 25 versus 87 comparison. Check Escape, Cancel, focus
    restoration, Stay and explicit discard.
  - [x] Verify neither choice writes. Use saved value adopts 87 with one
    version and event. Keep my edit retains 25 until a separate Save
    submits only page size with expected 87. Verify stored 25 and exactly
    two effective writes, versions and events.
  - [x] Repeat with failed reads, a commit between GET and PUT, another
    admin saving 43, unrelated settings, equal intended values and a
    permanently uncommitted request. Check partial updates, conflicts,
    session expiry and no automatic retry or indefinite navigation block.
- [x] **13.2 OP-12 · Human Review · Medium · A13.2.**
  - [x] Include row changes in recovery even when no input remains.
    Identify the table, operation and relevant original or current row.
    Preserve added values and avoid exposing deleted content. Distinguish
    a local change from a verified saved result.
  - [x] Test deleting the only, first, middle and last rows, clearing a
    whole table, adding rows and mixing additions, removals and edits.
    Include duplicate rows, shifted indexes, reverting an addition and
    blank, zero and false cells. Check for missing or misleading entries.
  - [x] Exercise edits made while saving, a late draft commit after the
    first read, an interrupted save with no commit, failed verification,
    changed revision, expired or transferred claim and uncertain release.
    Verify fresh reads, reload and ownership before manual reapplication.
  - [x] Verify alert focus, labels, Tab and Shift+Tab, selection and exact
    Ctrl+A and Ctrl+C output with synthetic data. Confirm no automatic
    copy, browser storage, writes, lookup adoption or enabled mutations.
    Recheck Stay, discard, normal save, confirmed release and session expiry.
- [x] **13.3 Regression and visual verification · A13.3.**
  - [x] Retain the Phase 12 matrix for 502, 503, 504, dropped replies,
    successful saves and definite rejections. Check both roles against
    late commits. Verify CSRF, operator denial, completion locking, lookup
    exclusion, settings history and absence of duplicate requests.
  - [x] Compare steps 07 and 11 with applicable Phase 0, 7, 8, 9, 10, 11
    and 12 views. Use 13.0 for new timing and row states. Capture before
    and after at 1366 × 768, 390 × 844 and 1920 × 1080 plus actual 200%
    browser zoom from 1366 × 768 with native scrollbars.
  - [x] Capture admin uncertainty after the matching read, late comparison,
    exit warning, both choices and final save. Capture the operator's empty
    table, removed row, added and mixed rows, focused recovery, selected
    entry and reopened draft. Inspect contrast, focus order, announcements,
    wrapping, unobscured actions and absence of page-wide overflow.
  - [x] Index sanitized captures and measurements under
    `output/playwright/web-usability-ia/phase-13/`. Record request order,
    stored values, revision, clipboard assertions, versions and audit counts
    separately from screenshots.
- [x] **13.4 Acceptance and release review · A13.1–A13.3.**
  - [x] Run the [verification commands](#phase-11-verification-commands)
    including the new regressions. Repeat both journeys at 100% and 200%
    zoom. Verify completion, export, authorization, settings audit,
    publication and unchanged assignments.
  - [x] Update role, support and developer guides, screenshots and Relevant
    Files. Apply CSS and asset release rules. Check links and review the diff.
  - [x] Record commands, results, skips, visual evidence, limitations and
    a fresh release decision in `tasks/uat-web-usability-and-ia-phase13.md`.
    Update PRD status and verification log only after acceptance review.

## Phase 14 — Numeric input integrity and validation consistency

Prerequisite: [Phase 13 complete](uat-web-usability-and-ia-phase13.md).
Use [A14.1–A14.3](prd-web-usability-and-ia.md#a14--numeric-input-integrity-and-validation-consistency).
The post-Phase 13 review found existing conversion errors in steps 07 and 11.
Keep navigation, roles, workflow decisions and valid numeric behavior unchanged.

- [x] **14.0 Establish the baseline and reproduce both findings.**
  - [x] Use disposable SQLite stores, synthetic documents and separate
    operator and admin sessions. Record starting values, review revision,
    claim, version and audit counts. Add failing regression cases first.
  - [x] With Quantity 2, enter 2.5 and record **No changes**. On separate
    items, enter 3.5 and reproduce a draft reopened at 3 and completion
    at 3. Satisfy other required fields first. Record the visible warning,
    request and stored outcome. Check the conversion of `2e1` separately.
  - [x] Reproduce page sizes 87.5 and 87.9 becoming 87 and lock timeout
    12.9 becoming 12. Capture success feedback and independent API reads.
    Use `output/playwright/web-usability-ia/post13-review/` if available.
    Capture all missing before views for 14.3 before changing behavior.
- [x] **14.1 OP-13 · Human Review · High · Release blocker · A14.1.**
  - [x] Preserve invalid and unfinished numeric input, caret and dirty
    state. Identify Line items, Quantity and the current row. Associate
    whole-number guidance with the field and focus it on a blocked save
    or completion. Keep exit warnings active and other corrections intact.
  - [x] Test 2.5 and 3.5 with Save Draft, Complete Review, Preview Diff
    and revalidation. Assert no truncated payload, no invalid write,
    unchanged revision and claim, and no false saved or clean status.
    Repeat in a later row and after removing an earlier row.
  - [x] Test reversion to 2 with and without another edit, correction to 3,
    save, reload and completion. Verify final values independently. Cover
    exponent input, zero, minimum limits, blanks, valid decimal amounts
    and unit prices. Keep draft support for incomplete reviews.
  - [x] Repeat typing across a pending save, lost replies, keyboard recovery
    and release with outstanding edits. Preserve raw corrections and row
    context, lookup exclusions and the existing completion lock.
- [x] **14.2 AD-11 · Overview & Settings · Medium · A14.2.**
  - [x] Validate both positive-integer controls before saving. Test each
    fraction from 14.0, blank, zero and negative values. Check actionable
    field errors, focus, no PUT and no success message. Retain unrelated
    edits, Refresh protection and leave choices until corrected or discarded.
  - [x] Test the service and authenticated API directly with matching typed
    `expected` values. Reject fractional settings alone and alongside a
    valid change with HTTP 400. Compare stored settings, versions and audit
    events before and after. Check other callers of shared numeric helpers.
  - [x] Correct to page size 87 and timeout 12. Verify one conditional
    update, one version, one event and exact values on reload. Repeat
    unchanged saves, two-tab conflicts, late commits, CSRF and operator
    denial. Preserve existing 400 and 409 handling.
- [x] **14.3 Regression and visual verification · A14.3.**
  - [x] Compare steps 07 and 11 against applicable Phase 0, 7, 8, 9, 10,
    11, 12 and 13 views and the matching 14.0 cases. Capture before and
    after at 1366 × 768, 390 × 844 and 1920 × 1080 plus actual 200% browser
    zoom from 1366 × 768 with native scrollbars.
  - [x] Capture the operator's invalid quantity, blocked draft and completion,
    corrected and reopened row. Capture both invalid settings, a mixed edit,
    blocked save and successful correction. Check keyboard order, visible
    focus, accessible names, error associations, announcements, contrast,
    wrapping, reachable actions and no page-wide horizontal scrolling.
  - [x] Keep the claim confirmation from covering row errors at narrow
    widths and strengthen the focus outline on rejected settings. Repeat
    the blocked actions immediately after claiming and check both roles.
  - [x] Index sanitized screenshots and measurements under
    `output/playwright/web-usability-ia/phase-14/`. Record request counts,
    relevant numeric values and persistence checks separately. Repeat both
    end-to-end journeys at 100% and 200% including export, publication,
    unchanged assignments, authorization and audit history.
- [x] **14.4 Acceptance and release review · A14.1–A14.3.**
  - [x] Run the [verification commands](#phase-11-verification-commands)
    with the new tests. Include any additional service and integration
    cases. Apply asset release and CSS build rules, then review the diff.
  - [x] Update affected role, support, API and testing guides, screenshots
    and Relevant Files. Check links and documentation structure.
  - [x] Record exact commands, results, skips, evidence, limits and a fresh
    release decision in `tasks/uat-web-usability-and-ia-phase14.md`.
    Keep production sign-off on hold until OP-13 passes. Update the PRD
    and verification log after reviewing all acceptance criteria.

## Phase 15 — Numeric editing continuity and display integrity

Prerequisite: [Phase 14 complete](uat-web-usability-and-ia-phase14.md).
Use [A15.1–A15.5](prd-web-usability-and-ia.md#a15--numeric-editing-continuity-and-display-integrity).
Keep existing workflows, schema rules, API contracts and permissions.

- [x] **15.0 Reproduce all four findings before implementation.** Use synthetic
  invoices, separate admin tabs and disposable SQLite. Capture the original
  screen, requests and persisted values. Add failing regression tests.
- [x] **15.1 OP-14 · A15.1.** Retain excess precision across Source modes,
  identify invalid row and step, block all four actions and verify valid
  corrections in the preview, draft, reopened item and completion.
  - [x] Include changed numeric cells in the line item preview with field
    and row labels. A count alone hides corrections when row counts match.
- [x] **15.2 OP-15 · A15.2.** Exercise partial typing, row changes, pending
  acknowledgements, explicit clears, exit protection and interrupted recovery.
- [x] **15.3 AD-12 · A15.3.** Compare partial and cleared entries with 42.
  Verify Escape, Keep and Use saved, focus, retained text and no extra PUT.
- [x] **15.4 SH-01 · A15.4.** Check long fractions in both roles, including
  apparent reversions, legitimate trailing zeros and exponent notation.
  Verify rejected settings cause no writes, versions or audit events.
- [x] **15.5 Visual and end-to-end acceptance · A15.5.** Compare steps
  07 and 11 with applicable Phase 0 and 7–14 views. Capture before and
  after at 1366 × 768, 390 × 844, 1920 × 1080 and actual 200% tab zoom
  from 1366 × 768 with native scrollbars. Inspect keyboard focus, error
  descriptions, wrapping, actions and overflow. Repeat both journeys at
  100% and 200% including export, permissions, publication and assignments.
  - [x] Confirm the last numeric comparison is keyboard reachable in the
    scrolling preview at 200% zoom. Restore focus on Close.
- [x] **15.6 Release review.** Run the [verification commands](#phase-11-verification-commands)
  and new tests. Refresh asset versions, affected guides and Relevant Files.
  Index local evidence under `output/playwright/web-usability-ia/phase-15/`.
  Record results, limitations and sign-off in `tasks/uat-web-usability-and-ia-phase15.md`,
  then update the PRD and verification log.

## Phase 16 — List comparisons and integer range guidance

Prerequisite: [Phase 15 complete](uat-web-usability-and-ia-phase15.md).
Use [A16.1–A16.3](prd-web-usability-and-ia.md#a16--list-comparisons-and-integer-range-guidance).
Keep existing workflows, numeric limits, permissions, API contracts and storage.

- [x] **16.0 Reproduce both findings before implementation.** Use synthetic
  review data and disposable SQLite. Capture step 07 showing identical
  counts after replacing `urgent` with `standard`. Verify the draft actually
  stores `standard`. Capture the misleading whole-number message for
  `9007199254740992` in Quantity and step 11 Default Page Size. Add failing
  browser assertions for the displayed comparison and accessible messages.
- [x] **16.1 OP-16 · A16.1 · Operator.** Extend Preview Diff to show changed
  list values in `human-review/model.js` and `human-review/view.js` as needed.
  - [x] Show original and proposed values, position and field label. Cover
    scalar lists and editable nonnumeric cells alongside numeric changes.
    Distinguish a missing item from an empty cell. Render user text safely.
  - [x] Test equal-length replacement, addition, first and last removal,
    clearing, duplicates, reordering, long labels, literal markup and
    reverting to the original. Avoid implying row identity from position.
  - [x] Verify preview sends no save or completion, preserves dirty state
    and ignores delayed results after another edit. Check draft payload,
    stored data, reopen and completion. Retain Phase 15 price comparisons.
- [x] **16.2 SH-02 · A16.2 · Both roles.** Distinguish unsafe integers in
  `numeric-input.js` and explain the limit in Human Review and Overview &
  Settings. Keep field errors and summary guidance consistent.
  - [x] Test the safe boundary `9007199254740991`, the next integer and
    `9007199254740993` before conversion can hide digits. Test the lower
    boundary in the shared check. Respect field constraints. Use ordinary
    valid values for persistence checks.
  - [x] Exercise Quantity, Default Page Size and Review Lock Timeout.
    Check first-error focus, accessible descriptions, row context, input
    retention, unrelated edits and exit protection. Repeat with fractions,
    long fractional tails, `3e`, a blank, zero, trailing zeros and `2e1`.
  - [x] Verify invalid review actions issue no draft, preview, business
    validation or completion requests. Check no settings PUT, new version
    or audit event. Correct to Quantity 3 and page size 42, verify cleared
    errors and exact saved values. Repeat settings conflict and recovery tests.
- [x] **16.3 Visual and journey testing · A16.3.** Compare steps 07 and 11
  with applicable Phase 0 and 7–15 references. Use matched Phase 16 before
  and after captures for states missing from earlier baselines.
  - [x] Inspect 1366 × 768, 390 × 844, 1920 × 1080 and actual 200% browser
    zoom from 1366 × 768 with native scrollbars. Include list replacement,
    removal, long mixed changes, range errors and corrected states in both roles.
  - [x] Confirm readable values and limit text, no clipped actions or page
    overflow, visible keyboard focus, access to the last comparison and
    focus return on Close. Repeat both role journeys at 100% and 200%,
    covering export, role restrictions, publication and assignments.
- [x] **16.3a Regression follow-up.** Preserve existing scalar preview
  capitalization and the zero-value settings summary. Repeat the review
  lifecycle and admin governance tests after correcting both regressions.
- [x] **16.4 Verification and sign-off.** Extend the pending-work and schema
  review suites. Run the focused command below, then the
  [verification commands](#phase-11-verification-commands) including the
  full suite, asset checks and Pyright. Follow the shared CSS rebuild rules.
  - [x] Refresh affected guides, screenshots, asset versions and Relevant
    Files. Verify documentation and links. Index local evidence under
    `output/playwright/web-usability-ia/phase-16/`.
  - [x] Record commands, results, limitations and release decision in
    `tasks/uat-web-usability-and-ia-phase16.md`. Update the PRD and log.

### Phase 16 focused regression command

```powershell
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_pending_work_visual.py test/visual/test_schema_review_visual.py test/visual/test_review_validation_visual.py test/integration/test_review_ui_api.py test/visual/test_admin_governance_visual.py
```

## Phase 17 — Settings effectiveness and review editing accessibility

Prerequisite: [Phase 16 complete](uat-web-usability-and-ia-phase16.md).
Use [A17.1–A17.6](prd-web-usability-and-ia.md#a17--settings-effectiveness-and-review-editing-accessibility).
The corrected build passed restart and claim checks, lifting the AD-13 release block.

- [x] **17.0 Establish the baseline.** Reproduce all five findings with
  synthetic documents, disposable YAML and SQLite, separate admin and
  operator sessions and a temporary server. Restart only that server,
  retaining its test configuration and database. Add failing tests before
  implementation. Capture requests, focus, visible messages and persisted
  outcomes. Keep evidence free of secrets and private paths.
- [x] **17.1 AD-13 · A17.1 · Protect review claims.**
  - [x] Trace every timeout writer, startup configuration and claim expiry
    calculation. Define and justify one supported maximum in minutes.
    Align the field hint, accessible error and server validation. Cover
    invalid values already present at startup and document recovery.
  - [x] Test 1, the maximum, maximum plus one, 9999999999, zero, negatives,
    fractions, unfinished numbers and oversized integers. Exercise direct
    API updates and mixed valid/invalid patches. Assert no invalid UI write,
    useful client errors from the API and no change to YAML, SQLite,
    version count or audit events on rejection.
  - [x] Verify claim, renewal, competing ownership, expiry, release and
    recovery across restart. Check actual timestamps and absence of orphan
    locks or HTTP 500 responses. Prove a corrected timeout restores claims.
- [x] **17.2 AD-14 · A17.2 · Explain when a saved timeout applies.**
  - [x] Show active and saved minutes and restart guidance beside the
    setting and in save feedback. Keep unsaved, uncertain and conflicting
    edits distinct from a saved change awaiting restart.
  - [x] Save 30 while 60 is active. Refresh, reopen and compare from a
    second tab. For fresh claims check SQLite `expires_at - locked_at`
    equals 60 minutes before restart and 30 afterward. Verify the old
    lock is unchanged, the notice clears and reverting to 60 before a
    restart also clears it. Repeat interrupted-save and conflict tests.
- [x] **17.3 AD-15 · A17.3 · Apply the Review Queue default.**
  - [x] Read the saved preference on fresh visits for both roles. Expose
    only the effective page size to operators. Support custom sizes and
    explain the cap without rewriting the saved preference.
  - [x] Seed 13 active reviews. Save 10, verify 10 then 3 with correct
    range, request limit, offsets and controls before and after restart.
    Test unset, 42, 100 and above 100. Override the size, filter, sort,
    open a review and return. Check restored selection and page, last-page
    contraction after completion and isolation after account changes.
- [x] **17.4 OP-17 · A17.4 · Preserve keyboard focus.**
  - [x] Restore focus after rebuilding simple lists and tables. Give
    each Remove button an accessible name identifying list and position.
  - [x] Use Enter and Space for Add, Add Row and first, middle, last and
    only-item removals. Assert the actual focused control, accessible
    names after renumbering and next Tab and Shift+Tab destinations.
    Include read-only columns, unfinished numeric input, dirty state,
    pending saves and interrupted recovery. No unintended submission.
- [x] **17.5 OP-18 · A17.5 · Clarify positional comparisons.**
  - [x] Explain shifting positions in the preview and show the resulting
    list in order. Distinguish vacated positions, empty cells and clearing
    the list. Avoid inferring record identity.
  - [x] Remove urgent from [urgent, standard]. Verify standard remains
    in the editor, preview, request, stored draft, reopened review and
    completion. Test duplicates, insertion, reorder, clear-all, mixed
    numeric and text cells, escaped long values and delayed previews.
    Check no write from preview and focus return on Close.
- [x] **17.6 Visual and journey acceptance · A17.6.**
  - [x] Compare steps 06, 07 and 11 with applicable Phase 0 and 7–16
    views. Capture matched before and after states for new cases at
    1366 × 768, 390 × 844, 1920 × 1080 and actual 200% browser zoom
    from 1366 × 768 with native scrollbars. Record missing historical
    equivalents and use the Phase 17 baseline for those states.
  - [x] Inspect timeout rejection, saved versus active values before and
    after restart, successful claim, queue pages and overrides, keyboard
    focus after list edits and the first-removal preview. Check readable
    limits, wrapping, sticky headers, visible actions, keyboard access to
    the last comparison and no page-wide horizontal overflow.
  - [x] Repeat both journeys at 100% and 200%, including operator claim,
    completion and export, admin publication and assignments, permissions
    and audit history. Pair screenshots with request and persistence checks.
- [x] **17.6a Regression follow-up.** Verify the accessible removal name
  before and after renumbering in the mobile business-rule regression.
- [x] **17.7 Regression and sign-off.** Run the focused commands below,
  any new tests and the [shared verification commands](#phase-11-verification-commands)
  including the full suite, Pyright, asset checks and applicable CSS build.
  - [x] Update affected operator, administrator, support and API guidance,
    screenshots, asset versions and Relevant Files. Verify links and docs.
  - [x] Index evidence under `output/playwright/web-usability-ia/phase-17/`.
    Record commands, results, limitations and the AD-13 release decision
    in `tasks/uat-web-usability-and-ia-phase17.md`. Update the PRD and log.

### Phase 17 focused regression commands

```powershell
.\.venv\Scripts\python.exe -m pytest -v test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/services/test_review_service.py test/services/test_review_service_branches.py test/integration/test_review_ui_api.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_review_effective_settings.py test/visual/test_admin_governance_visual.py test/visual/test_operator_feedback_visual.py test/visual/test_pending_work_visual.py test/visual/test_schema_review_visual.py test/visual/test_review_validation_visual.py test/visual/test_human_review_modules.py test/visual/test_operator_page_modules.py
```

## Phase 18 — Settings integrity and review verification

[Phase 17 is complete](uat-web-usability-and-ia-phase17.md). The follow-up
review found five additional cases. Use [A18.1–A18.6](prd-web-usability-and-ia.md#a18--settings-integrity-and-review-verification)
for acceptance. The persisted configuration and actual claim duration
both passed the AD-16 release check.

- [x] **18.0 Establish the baseline.** Reproduced all five findings in
  84 before views. The isolated queue test confirmed loss of focus at
  11–13 after earlier failed preview tests left two extra pending rows.
  - [x] Reproduce all five cases before changing production code. Use local
    synthetic invoices, separate admin and operator sessions and a temporary
    server. Restart only that server with the same disposable YAML and SQLite.
  - [x] Add failing regression cases. Record redacted requests, status codes,
    stored values, lock timestamps, focus and live-region changes. Use
    `phase-17/audit17-*.png` under the existing evidence folder where
    available. Capture fresh before views for every new state.
- [x] **18.1 AD-16 · A18.1 · Protect unrelated settings saves.**
  - [x] Trace normalization and persistence through the dashboard and
    review-gate settings writers. Keep invalid input distinct from fallback
    and require an explicit edit before changing the timeout.
  - [x] Start with YAML timeout `1.5` and no SQLite override. Repeat with a
    stored override. Submit only `ui.page_size` = 42. Assert no timeout in
    the patch, no silent conversion or new override and no spurious timeout
    change in versions or audit events. If blocked, retain the edit, show
    corrective guidance and verify no writes anywhere.
  - [x] Restart and measure a fresh operator lock using `expires_at - locked_at`.
    Expect 60 minutes, never 1. Check existing locks, valid unrelated saves,
    mixed invalid patches, rollback and explicit correction separately.
- [x] **18.2 AD-18 · A18.2 · Recover invalid legacy settings.**
  - [x] Keep other settings visible and distinguish the invalid stored value,
    fallback and pending correction. Test YAML and persisted settings with
    zero, negatives, fractions, `9999999999` and `9007199254740993`.
  - [x] Verify authorized reads succeed without HTTP 500. Never show or
    submit `9007199254740992` for the last case. Save 45 without a false
    conflict or repeated writes. Verify YAML, SQLite, version and audit
    history, then fresh claims of 60 before restart and 45 afterward.
  - [x] Repeat with a genuine concurrent change in a second tab. Verify
    conflict choices, unsaved edits, interrupted saves, range boundaries
    1 and 525600, rejection of 525601 and denial of operator settings access.
- [x] **18.3 AD-17 · A18.3 · Refresh the active timeout in an open tab.**
  - [x] Refresh active minutes and fallback status on dashboard Refresh
    and save reconciliation without discarding local edits.
  - [x] Save 30 from 60, keep the tab open across restart and click Refresh
    without reloading. Verify active/saved 30/30 and no reminder. Save 60
    again and verify 30/60 with the reminder. Compare with a new tab,
    measured claims and unchanged existing expiries at each transition.
  - [x] Cover correction of an invalid startup value, dirty fields, delayed
    or failed refresh and an uncertain save. Check stale responses cannot
    clear a newer warning or present an unverified value as current.
- [x] **18.4 OP-19 · A18.4 · Identify retained invoice lines.**
  - [x] Include visible read-only identifiers in the ordered preview result
    while retaining positional comparisons and existing edit permissions.
  - [x] Seed ABC and XYZ with quantity 2 and unit price 4.50. Delete each
    first in separate reviews. Assert distinct previews showing the correct
    survivor. Verify no preview write, focus return on Close and agreement
    with the draft request, stored draft, reload and completed result.
  - [x] Check repeated, blank, absent and long identifiers, escaped values,
    hidden fields, clear-all, shifted tags and numeric comparisons.
    Confirm no inferred identity, editable SKU or newly exposed data.
- [x] **18.5 OP-20 · A18.5 · Keep queue pagination keyboard accessible.**
  - [x] Retain visible local focus when a boundary disables Next or Previous.
    Announce the new range once when results arrive.
  - [x] For both roles, use Enter and Space at 10 per page with 13 matches.
    Verify 1–10, 11–13 and back, request offsets, rows and disabled controls.
    Assert the active element, Tab and Shift+Tab destinations and exact
    accessible announcements. Focus must never fall back to the page body.
  - [x] Check last-page contraction, filters, sorting, custom sizes, return
    from review and account changes. Delayed, failed and superseded requests
    must neither steal focus nor announce a page that did not load.
- [x] **18.6 Visual and journey acceptance · A18.6.**
  - [x] Follow up the 200% keyboard probe. Opening Preview Diff focused
    an offscreen panel before its rows were rendered. Verify the heading
    and Close are in view on open, the result is reachable below the
    sticky header and Close returns focus. Respect intervening user focus.
  - [x] Compare steps 06, 07 and 11 against applicable Phase 0 and 7–17
    views. Record missing equivalents. Pair Phase 18 before and after views
    at 1366 × 768, 390 × 844, 1920 × 1080 and actual 200% browser zoom
    from 1366 × 768 with native scrollbars.
  - [x] Capture invalid legacy values, the page-size-only save, correction,
    open-tab Refresh before and after restart, reminder reversal and fresh
    claim. Check exact digits, guidance, preserved edits and readable errors.
  - [x] Capture both surviving SKUs in editor and preview, the long-value
    case, and both roles at each pagination boundary. Check visible focus,
    wrapping, sticky headers, local table scrolling and no page-wide overflow.
    Pair screenshots with keyboard and live-region evidence.
  - [x] Repeat both Phase 7 journeys at 100% and 200%, including review,
    export, permissions, publication, assignments and audit history.
- [x] **18.7 Regression and sign-off.**
  - [x] Run the focused commands below, new tests and the [shared verification commands](#phase-11-verification-commands)
    including full pytest, Pyright, frontend release checks and applicable
    CSS build. Check documentation, links, whitespace and the final diff.
  - [x] Update affected guides, screenshots, asset versions and Relevant Files.
    Index evidence in `output/playwright/web-usability-ia/phase-18/`.
    Record commands, results, skips, limitations and the AD-16 release
    decision in `tasks/uat-web-usability-and-ia-phase18.md`. Update the PRD
    and verification log only after checking each acceptance criterion.

### Phase 18 focused regression commands

```powershell
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_review_integrity.py test/integration/test_pipeline_dry_run.py::test_legacy_timeout_concurrent_repair
.\.venv\Scripts\python.exe -m pytest -v test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/services/test_review_service.py test/services/test_review_service_branches.py
.\.venv\Scripts\python.exe -m pytest -v test/integration/test_admin_review_split_settings_api.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api test/integration/test_review_ui_api.py test/integration/test_new_ui_routes.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_review_effective_settings.py test/visual/test_pending_work_visual.py test/visual/test_schema_review_visual.py test/visual/test_review_validation_visual.py test/visual/test_document_work_visual.py test/visual/test_operator_feedback_visual.py
```

## Phase 19 — Review accuracy and error recovery

[Phase 18 is complete](uat-web-usability-and-ia-phase18.md). Use
[A19.1–A19.6](prd-web-usability-and-ia.md#a19--review-accuracy-and-error-recovery)
for acceptance. Limit changes to the five findings. Preserve the existing
processing, permissions, claim rules, request contracts and manual saves.

- [x] **19.0 Establish the baseline.**
  - [x] Reproduce all five cases with disposable YAML and SQLite, synthetic
    invoices, separate role sessions and two admin tabs. Intercept only
    the intended local reads. Keep credentials and customer data out of
    logs and screenshots.
  - [x] Add failing browser regressions before implementation. Capture
    matched before states and record request counts, offsets, stored
    outcomes, focus and live-region changes. Use the local Phase 18
    `audit18-*.png` evidence where available.
- [x] **19.1 OP-21 · A19.1 · Show equal-length replacements.**
  - [x] Show the original and resulting ordered line values when a
    read-only identifier changes but the count and editable cells match.
    Distinguish empty identifiers and use only visible schema fields.
  - [x] In separate reviews remove ABC or XYZ from two rows at quantity
    2 and price 4.50. Append a blank-SKU row with those same values.
    Assert distinct previews with XYZ or ABC first and an empty SKU
    second. Check the preview sends no write and compare the draft,
    reopened editor, completion request and final stored rows.
  - [x] Cover duplicate and missing identifiers, escaped long text,
    hidden fields, unchanged rows, numeric edits, tags and clear-all.
    Repeat the late-preview, PDF reflow and keyboard Close checks.
- [x] **19.2 SH-03 · A19.2 · Prevent skipped queue pages.**
  - [x] Keep the last successful range separate from the requested
    destination. After an error, Retry and the same direction button
    must target the failed page. Preserve normal first and last boundaries.
  - [x] For both roles seed 23 matching documents with size 10. Simulate
    HTTP 503 on Next. Exercise Retry and Next in separate runs. Verify
    offsets 0, 10 failed, 10 successful, then 20. Check the exact document
    IDs across all three pages for omissions or duplicates. Repeat from
    21–23 with a failed Previous.
  - [x] Test repeated failures, rapid activation, delayed responses and
    filter, sort or size changes during a request. Verify the latest query
    wins, return from review restores valid context and a shrinking last
    page still recovers. Check account isolation.
- [x] **19.3 AD-19 · A19.3 · Keep timeout information accurate on Cancel.**
  - [x] Separate the displayed server value from the comparison used
    to protect local intent. Preserve the unresolved conflict and all
    edits when the dialog is canceled or dismissed with Escape.
  - [x] Start at 60, enter 30 in A, save 45 in B, then Refresh and Cancel
    in A. Confirm active 60, saved 45, pending restart and unsaved 30.
    Re-enter 60. Verify Save cannot silently restore 45, report no changes
    or overwrite 45 without an explicit choice.
  - [x] Exercise Use saved value, Keep my edit, a second concurrent change
    and an unrelated page-size edit. Inspect the expected values and patch.
    Verify no writes, versions or audit events from Refresh, Cancel or
    choosing a value alone. Recheck interrupted saves and restart status.
- [x] **19.4 SH-04 · A19.4 · Restore focus and announce recovered results.**
  - [x] After Retry replaces the error row, keep keyboard focus visible
    in the queue and announce the successfully loaded range once.
  - [x] With 13 matches at size 10, fail Next and recover with Enter
    and Space for both accounts. Verify 11–13 of 13, then repeat with
    Previous for 1–10 of 13. Assert the active element, Tab and Shift+Tab
    destinations, live-region text and announcement count.
  - [x] Repeat with a second failure, a superseded request and focus
    deliberately moved to Search while waiting. Check Retry remains
    available on failure and stale results never take focus or announce.
- [x] **19.5 AD-20 · A19.5 · Recover an initial settings load failure.**
  - [x] Keep a successful overview visible when settings are unavailable.
    Replace the indefinite loading state with persistent guidance and
    keyboard-accessible Retry. Distinguish unavailable data from zero keys.
  - [x] Fail the first settings GET with HTTP 503. Wait beyond the toast,
    verify the error remains, Save is disabled and the timeout is unconfirmed.
    Repeat with a network interruption and another failed retry.
  - [x] Recover separately through local Retry and dashboard Refresh.
    Check one settings read per action, correct fields, count, timeout
    and focus. Verify no PUT or audit event. Preserve existing edits on
    later failures and retain session-expiry and access-denied handling.
- [x] **19.6 Visual and journey acceptance · A19.6.**
  - [x] Compare applicable Phase 0 and 7–18 references for steps 06, 07
    and 11. Capture matched Phase 19 before and after states at 1366 × 768,
    390 × 844, 1920 × 1080 and actual 200% browser zoom from 1366 × 768.
    Record missing historical equivalents and use the new baseline there.
  - [x] Capture both replacement previews beside their editor and reopened
    results. Inspect identifier wrapping, empty values, sticky headers,
    focus and Close after the PDF finishes rendering.
  - [x] Capture failed and recovered pages for both roles, including
    the mobile toast, Retry, range, boundary controls and keyboard focus.
    Confirm controls remain reachable and no page-wide overflow occurs.
    Pair screenshots with request and announcement evidence.
  - [x] Check the 390 px failure immediately. The temporary toast covered
    Next in both the earlier audit and the first Phase 19 pass. Keep the
    failure reason visible without blocking either pager button or Retry.
  - [x] Capture the conflict dialog, cancellation, re-entry and resolution.
    Capture the initial settings error after the toast expires, repeated
    failure and successful recovery. Check readable guidance and focus.
  - [x] Repeat both Phase 7 journeys at 100% and 200%. Verify upload,
    split, extraction, review, completed values and CSV export, named
    publication, assignments, role restrictions and audit history.
- [x] **19.7 Regression and sign-off.**
  - [x] Run the focused commands below, new tests and the
    [shared verification commands](#phase-11-verification-commands).
    Include full pytest, Pyright, release checks, any required CSS build,
    documentation tests, link checks and a final diff review.
  - [x] Update affected guides, screenshots, asset versions and Relevant
    Files. Index local evidence under `output/playwright/web-usability-ia/phase-19/`.
    Record commands, results, skips, limitations, open risks and the
    decision for each finding in `tasks/uat-web-usability-and-ia-phase19.md`.
    Update the PRD and verification log after acceptance.

### Phase 19 focused regression commands

```powershell
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_review_recovery.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_review_integrity.py test/visual/test_schema_review_visual.py test/visual/test_review_validation_visual.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_document_work_visual.py test/visual/test_review_effective_settings.py test/visual/test_operator_feedback_visual.py test/integration/test_review_ui_api.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_pending_work_visual.py test/visual/test_admin_governance_visual.py test/services/test_admin_settings_service.py test/integration/test_pipeline_dry_run.py test/integration/test_new_ui_routes.py
```

## Phase 20 — Unsaved split protection and consistent recovery

[Phase 19 is complete](uat-web-usability-and-ia-phase19.md). Use
[A20.1–A20.7](prd-web-usability-and-ia.md#a20--unsaved-split-protection-and-consistent-recovery)
for acceptance. Limit implementation to the six reviewed UI issues. Keep
the existing routes, request contracts, role checks, manual saves, claim
rules, processing, version assignments, audit history and polling behavior.

- [x] **20.0 Establish the baseline.**
  - [x] Reproduce all six findings before changing the UI. Use disposable
    YAML and SQLite, synthetic documents, isolated operator and admin
    sessions, two admin tabs and controlled local responses. Keep credentials,
    private paths and customer data out of evidence.
  - [x] Add failing browser regressions. Capture the original behavior
    and record requests, persisted results and focus. Reuse the local
    `output/playwright/web-usability-ia/phase-19/audit19-*.png` images
    where available. Keep fresh matched before views for comparison.
- [x] **20.1 OP-22 · A20.1 · Protect unsaved split boundaries first.**
  - [x] Use the Human Review discard pattern on Manual Split. Compare
    selected boundaries with the saved plan. Prompt before sending a
    dirty Release. Keep Stay as the safe default and restore focus.
  - [x] For both roles save a boundary after page 1 of a four-page PDF,
    add one after page 3 and release. Test Stay and Escape separately.
    Verify two selected markers, three documents, unsaved status, keyboard
    focus and the same claim. Assert no release, draft or completion write.
  - [x] Confirm discard sends exactly one release even on repeated activation.
    Reclaim and reopen to verify only page 1 remains selected and the saved
    revision is unchanged. Check clean release, reverted selections, a
    rejected release and an interrupted reply. Preserve visible edits until
    the outcome is known. Recheck renewal, stale revisions, navigation
    warnings, saved splits and continuing without splitting.
- [x] **20.2 SH-05 · A20.2 · Recover failed queue query changes.**
  - [x] Keep selections, counts and ranges tied to the correct result set.
    Describe the failed query and offer Retry. Prevent the previous pager
    from bypassing the new query's first page.
  - [x] For each role seed 33 matches at size 25. Switch to 10 and fail
    offset 0 with HTTP 503. Attempt Next before recovery. Assert no offset
    10 request until 1–10 of 33 has loaded. Verify Retry and then Next.
  - [x] Repeat from a later page with History, Unclaimed, document search,
    pipeline, sort and Clear filters. Cover repeated errors, a superseding
    query, empty results and returning from a review. Assert request
    parameters, pressed states, headings, row IDs and range announcements.
    Repeat the Phase 19 forward, reverse, focus and account-isolation tests.
- [x] **20.3 AD-21 · A20.3 · Recover an unavailable overview.**
  - [x] Fail only the initial overview read. After the toast expires,
    verify persistent guidance and keyboard recovery in place of Loading,
    zero counts and unverified draft status. Keep settings usable.
  - [x] Test HTTP 503, interrupted reads, repeated failure and a later
    failed refresh with a local settings edit. Identify any retained
    overview as stale. Verify recovery against the actual summary,
    including legitimate zeros. Keep the edit and check for no settings
    PUT, new configuration version or settings audit event.
  - [x] Exercise independent settings failure, both reads failing and
    session expiry. Recheck access denial for the operator.
- [x] **20.4 AD-22 · A20.4 · Prevent stale dashboard updates.**
  - [x] Apply response ordering to initial, manual and post-save overview
    reads. Keep settings refresh and conflict resolution independent.
  - [x] Hold tab A's summary with two events and zero published versions.
    In B save timeout 45 from 60. Refresh A and verify three events,
    one published version and the settings update. Deliver the older
    response last. Verify all three indicators, active 60, saved 45,
    restart guidance and a separate unsaved edit still agree.
  - [x] Test late errors after success, late successes after failure and
    refresh overlapping a save. Verify the latest outcome wins. Compare
    visible activity to the audit log and persisted version counts.
    Only the explicit successful edit creates a version and event.
- [x] **20.5 AD-23 · A20.5 · Prevent skipped watch-folder activity.**
  - [x] Cover both the Folder activity dialog and its filtered Batches &
    Reports link. Keep the displayed page until the requested read succeeds.
    Show an actionable error in the current view and retain keyboard access.
  - [x] Seed 43 batches for one binding. Fail the first Next with HTTP
    503. Verify offsets 0, 20 failed, 20 successful, 40 and page sizes
    20, 20, 3. Check all 43 IDs exactly once. From page 3 fail Previous,
    recover at 20 and then reach 0. Check first and last boundaries.
  - [x] Repeat with rapid activation, repeated failures, automatic report
    refresh and switching folders during a delayed read. Verify the folder
    identity, configuration history, empty and events-only pages, dialog
    close focus and operator restrictions. No binding or batch changes.
  - [x] Visual follow-up. Hide the unrelated All reports loading panel
    and zero counters below filtered folder results. Verify that the
    unfiltered report and its Refresh action remain available.
- [x] **20.6 SH-06 · A20.6 · Retain focus on report refresh.**
  - [x] For both roles activate Refresh with Enter and Space on Batches &
    Reports. After success and failure verify visible focus on Refresh,
    its enabled state and the next Tab and Shift+Tab destinations.
  - [x] Move focus elsewhere during a slow read and verify it stays there.
    Recheck polling with a batch link focused, reordered rows and the
    task-history dialog open. Verify Close returns to the correct row or
    a reachable fallback and there are no overlapping refresh requests.
- [x] **20.7 Visual and journey acceptance · A20.7.**
  - [x] Compare steps 03, 05, 06, 11 and 15 with applicable Phase 0 and
    7–19 evidence. Capture matched Phase 20 before and after states at
    1366 × 768, 390 × 844, 1920 × 1080 and actual 200% browser zoom from
    1366 × 768. Record missing equivalents and use the new baseline there.
  - [x] Capture the edited plan, warning, Stay, failed release and reclaimed
    plan. Inspect boundary markers, document ranges and focus after PDF
    rendering. Keep both dialog actions visible and keyboard reachable.
  - [x] Capture failed queue selections, recovered first pages and both
    folder activity views before failure, during failure and after recovery.
    Check labels, ranges, Retry, pager boundaries and controls while any
    toast is visible. Pair screenshots with request offsets and row IDs.
  - [x] Capture unavailable and recovered overview cards, live settings,
    and the newest activity before and after releasing the older response.
    Check wrapping, draft badges and count accuracy. Capture report focus
    on successful and failed refresh and after closing task history.
  - [x] Check no page-wide overflow or obscured focus. Repeat both Phase 7
    journeys at 100% and 200%. Verify upload, split, extraction, draft,
    completed values, CSV export, named publication, unchanged assignments
    until explicit upgrade, role restrictions and audit history.
- [x] **20.8 Regression and sign-off.**
  - [x] Run the focused commands below, any new tests and the
    [shared verification commands](#phase-11-verification-commands).
    Include full pytest, Pyright, frontend release checks, any required
    CSS rebuild, documentation tests, link checks and diff review.
  - [x] Update affected guides, screenshots, asset references and Relevant
    Files. Index local evidence under `output/playwright/web-usability-ia/phase-20/`.
    Record commands, outcomes, skips, limits, risks and a decision for
    each finding in `tasks/uat-web-usability-and-ia-phase20.md`. Update the
    PRD and verification log only after acceptance.

### Phase 20 focused regression commands

```powershell
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_dashboard_recovery.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_manual_split_ui.py test/integration/test_manual_split.py test/integration/test_review_ui_api.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_review_recovery.py test/visual/test_review_integrity.py test/visual/test_review_effective_settings.py test/visual/test_document_work_visual.py test/integration/test_reports_api.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_admin_governance_visual.py test/visual/test_pending_work_visual.py test/services/test_admin_settings_service.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_watch_folder_management_visual.py test/integration/test_watch_folder_management_api.py test/integration/test_watch_folder_binding_api.py test/services/test_ingress_binding_service.py
```

## Phase 21 — Manual Split recovery and information accuracy

[Phase 20 is complete](uat-web-usability-and-ia-phase20.md). Use
[A21.1–A21.8](prd-web-usability-and-ia.md#a21--manual-split-recovery-and-information-accuracy)
for acceptance. Address OP-23 and OP-24 first. Limit changes to browser
behavior, tests and guidance. Preserve manual saves, claim and revision
checks, final decisions, continuation, API contracts, permissions,
pagination size, polling intervals, assignments and audit history.

- [x] **21.0 Establish the baseline and failing regressions.**
  - [x] Reproduce all seven findings before implementation. Use isolated
    sessions, two admin tabs, synthetic PDFs, disposable YAML and SQLite,
    and controlled responses on the local production pages.
  - [x] Add failing browser cases before changing each feature. Record
    request order, write counts, server state, displayed values and focus.
    For a lost reply, forward the request once, verify the commit and
    interrupt delivery. Test interruption before delivery separately.
  - [x] Capture matched before views for steps 03, 05, 11 and 15. Use
    `output/playwright/web-usability-ia/post20-review/` as supplemental
    evidence where present. Keep the original captures intact and exclude
    credentials, private paths, raw payloads and customer data.
- [x] **21.1 OP-23 · A21.1 · Protect the intended split draft for both roles.**
  - [x] Compare the current selections with the verified draft and revision.
    Show persistent uncertainty after a lost response. Keep the latest
    local plan and the exit warning until the outcome is resolved.
  - [x] Save after page 1 of a four-page PDF. Add page 3, commit the save,
    drop its reply and remove page 3. Verify the screen retains two
    documents while storage has three. Check that Release prompts before
    any write. Stay and Escape preserve the boundaries, claim and focus.
  - [x] Test two separate outcomes. Explicitly save the two-document plan
    and reopen it. In another run discard and release once, reclaim and
    verify the saved boundaries remain 1 and 3. Assert exact revisions,
    no implicit draft save and no completion.
  - [x] Cover a definite rejection, a delayed commit after an early read,
    a failed verification read, another tab's newer revision, loss of
    ownership, reload and closing the tab. Recheck ordinary clean release,
    renewal and reverting to a confirmed saved plan.
- [x] **21.2 OP-24 · A21.2 · Verify a final decision before enabling edits.**
  - [x] Exercise both Confirm split and Continue without splitting with
    each account. Commit the decision, interrupt the reply and hold
    continuation pending. Check that status verification blocks boundary
    edits, draft saves, release and repeat submission.
  - [x] Confirm **Decision saved** and the correct **View processing**
    link after an authorized read and on reload. Verify the stored action,
    boundaries, one final decision and one expected continuation. Check
    child IDs for split and the original document for no split.
  - [x] Fail the status check repeatedly, then recover by keyboard. Test a
    slow commit, a definite rejection, an already-final decision and a
    changed claim. An early open read cannot authorize a conflicting write.
    Verify recovery checks never repeat completion or retry processing.
- [x] **21.3 SH-07 · A21.3 · Distinguish missing report data from zero.**
  - [x] For both roles seed four batches and one failed document. Fail
    only the first unfiltered summary read with HTTP 503 and separately
    abort it. After the toast expires, verify persistent guidance across
    Recent Batches, metrics and breakdowns. Remove misleading zero counts
    and loading rows. Keep Refresh reachable.
  - [x] Retry with Enter and Space. Compare all totals with the response,
    including a genuinely empty fixture. Fail a later refresh, mark
    retained data stale and recover. Recheck polling, focus after rows
    reorder, task-history return and the absence of overlapping requests.
- [x] **21.4 AD-24 · A21.4 · Identify stale settings independently.**
  - [x] Start with active and saved timeout 60. In tab A edit page size
    to 42. In B save timeout 45. Refresh A, letting the overview succeed
    and failing only the settings read. Verify the new audit event appears,
    the retained values are marked last known and 60 is not asserted as
    the current saved timeout. Preserve 42 and its unsaved status.
  - [x] Recover to active 60, saved 45 and restart guidance. Check repeated
    failures, late responses, initial failure, the inverse overview failure
    and a same-field conflict. Compare PUTs, configuration versions and
    audit events. Only the explicit successful save changes stored state.
- [x] **21.5 AD-25 · A21.5 · Make folder activity identifiable.**
  - [x] Show the selected folder in the dialog and filtered report using
    authorized information. Give each batch a distinguishable link label
    alongside time and status. Provide a safe fallback for missing names.
  - [x] Seed 20 distinct IDs with the same displayed timestamp and status.
    Verify 20 unique visible and accessible labels and match each link to
    its batch. Include similar identifiers, long names and two folders.
    Switch folders during a delayed read and check identity, configuration
    history, direct report links and return focus.
- [x] **21.6 AD-26 · A21.6 · Keep the last populated activity page visible.**
  - [x] Check both views with 0, 1, 19, 20, 21, 40 and 43 batches. At
    exactly 20 and 40 retain the last populated page and a usable focus
    target once the end is reached. Verify no repeated empty Next loop.
  - [x] Test configuration events continuing beyond batches and the reverse.
    Check that a legitimate events-only page remains reachable in the
    dialog. The report stops at the last batch. Preserve initial empty
    states, failed Next and Previous recovery, rapid activation and polling.
    Compare offsets and all IDs in both directions on an unchanged fixture.
- [x] **21.7 SH-08 · A21.7 · Explain restricted folder reports.**
  - [x] Open an admin folder report URL as operator. Verify HTTP 403,
    clear access guidance, no protected details and no automatic retries.
    Use **All reports** by keyboard and confirm the ordinary report loads
    without the folder filter.
  - [x] Contrast a denied request with session expiry, an unavailable
    folder and transient HTTP 503. Preserve the login flow, retry for
    recoverable errors and authorized admin access. Recheck four operator
    links, twelve admin links and denial of all eight admin destinations.
- [x] **21.8 Visual testing and end-to-end acceptance · A21.8.**
  - [x] Compare steps 03, 05, 11 and 15 with applicable Phase 0 and 7–20
    baselines, the post-Phase 20 review and fresh matched Phase 21 views.
    Use 1366 × 768, 390 × 844, 1920 × 1080 and actual 200% tab zoom from
    1366 × 768. Record missing equivalents and use the matched views there.
  - [x] Capture both roles' split drafts before interruption, after local
    reversion, on Stay, after reclaim and after verified completion.
    Inspect boundary markers, ranges, disabled actions, keyboard focus
    and persistent guidance after PDF rendering and after notices expire.
  - [x] Recheck the narrow header after the first captures showed the
    unconfirmed decision label spilling into the adjacent button. Check
    the no-split label, continuation action and View processing visibility.
  - [x] Capture unavailable, stale, empty and recovered reports, plus the
    two-tab settings failure and recovery. Pair counts, timeout text and
    restart guidance with the corresponding server reads.
  - [x] Capture duplicate-time activity, long identifiers, both last-page
    boundaries, events-only history, denied access and return to All reports.
    Check wrapping, visible focus, announcements, readable actions and
    absence of page-wide horizontal overflow or obstructing notices.
  - [x] Repeat both Phase 7 journeys at 100% and 200%. Verify upload,
    split and mixed outcomes, extraction 70, reopened draft 72, completion
    and CSV value 75. Check named form and pipeline publication, unchanged
    assignments until explicit upgrade, role restrictions and audit history.
- [x] **21.9 Regression and sign-off · A21.8.**
  - [x] Run the focused groups below, new regressions and the
    [shared verification commands](#phase-11-verification-commands).
    Include full pytest, Pyright, frontend release checks, CSS rebuild
    when required, documentation tests, link checks and diff review.
  - [x] Update affected guides, screenshots, asset versions and Relevant
    Files. Index evidence under `output/playwright/web-usability-ia/phase-21/`.
    Record exact commands, results, skips, limitations, residual risks and
    a decision per finding in `tasks/uat-web-usability-and-ia-phase21.md`.
  - [x] Hold release for unresolved OP-23 or OP-24. Require all seven
    acceptance cases, regression checks, visual comparisons and both journeys
    to pass for phase closure. Record unrelated cosmetic observations
    separately. Update the PRD status and verification log after acceptance.

### Phase 21 focused regression commands

Run from the repository root. Extend these suites with the new cases and
include any additional test files in the verification record.

```powershell
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_manual_split_ui.py test/integration/test_manual_split.py test/integration/test_review_ui_api.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_dashboard_recovery.py test/visual/test_document_work_visual.py test/visual/test_frontend_phase8.py test/integration/test_reports_api.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_review_recovery.py test/visual/test_admin_governance_visual.py test/visual/test_pending_work_visual.py test/services/test_admin_settings_service.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_watch_folder_management_visual.py test/integration/test_watch_folder_management_api.py test/integration/test_watch_folder_binding_api.py test/services/test_ingress_binding_service.py test/integration/test_new_ui_routes.py
```

## Phase 22 — Regression hardening

[Phase 21 is complete](uat-web-usability-and-ia-phase21.md). Use
[A22.1–A22.6](prd-web-usability-and-ia.md#a22--regression-hardening) for
acceptance. Keep the review's numbering and implement R1, R2 and R4 first.
The local report is `output/playwright/web-usability-ia/review-81e56fd/review.md`.
The cases below can be reproduced without that ignored directory.

The review of `81e56fd` recorded 2,462 passes, one failure in
`test_operator_can_pick_up_review_and_find_batch`, six skips and one warning.
R1 and R3 are new. R2 extended a YAML overwrite to SQLite. R4 and R5
also reproduced on `5327887`. The original role journeys and offline
Windows package checks passed. These are baseline results only.

- [x] **22.0 Establish a repeatable pre-fix baseline.**
  - [x] Use isolated Chromium sessions, synthetic four-page PDFs,
    disposable YAML and SQLite, two tabs for the same account and
    separate admin clients. Keep the original review evidence intact.
  - [x] Add failing regressions for each finding before its fix. Hold
    successful responses after commit, drop replies and delay reads
    independently. Record request order, revisions, claims, accepted
    values, write counts and focus events. Forward each write at most once.
  - [x] Capture steps 03, 05, 07, 11 and 15 on `81e56fd`. Record the
    parent comparison separately. Use matching fixture states after each fix.
- [x] **22.1 R1 · OP-25 · A22.1 · Reconcile delayed Manual Split drafts.**
  - [x] For each role, save after page 1 in tab A. Hold the HTTP success
    after commit. In B replace the boundary with page 3 and confirm.
    Deliver A's reply after B receives 202. Verify the authoritative
    item before enabling edits. Discard obsolete responses.
  - [x] Confirm A shows pages 1–3 and 4, Decision saved and the correct
    batch link. Check again on reload. Assert one final decision and
    continuation, correct child IDs and no conflicting request from A.
    Repeat with Continue without splitting and verify the original ID.
  - [x] Repeat with a newer draft, release, expired or transferred claim,
    failed verification and recovery by keyboard. Preserve outstanding
    edits and exit protection. Recheck clean saves, renewal, discard,
    rejection and the interrupted writes from Phase 21.
- [x] **22.2 R2 · AD-27 · A22.2 · Protect timeout updates across both APIs.**
  - [x] Read `/api/admin/review-gate-rules` at 60. Save 45 through
    `/api/admin/settings`. Submit the old full rules object with only the
    confidence threshold edited to 0.96. Require either safe preservation
    of 45 or a whole-request conflict. Repeat with a threshold-only
    patch, which must still work. Test the reverse write order.
  - [x] Use two connections and pause a threshold-only update after
    its read. Commit 45 from the other writer and resume. Compare and
    merge under writer protection. Test a deliberately changed timeout,
    stale or missing comparison, same-value retry and unrelated edits.
    Preserve typed `expected` on the dashboard endpoint, including
    400 for missing or malformed values and 409 for genuine conflicts.
  - [x] Compare both GETs, SQLite, saved YAML, in-memory values, versions
    and audit events. Inject file replacement and database commit failures.
    Verify rollback, no event for rejected or unchanged data, and one
    event and version per effective update. Verify active 60, saved 45,
    unchanged existing expiry and 45 for a new claim after restart.
  - [x] Recheck invalid legacy values, bounds, CSRF and operator denial.
    Preserve threshold-only clients. Document any change needed for
    explicit gate timeout edits and test a client using the previous shape.
- [x] **22.3 R3 · AD-28 · A22.3 · Refresh folder identity with activity.**
  - [x] Open a filtered report, rename the same binding in another
    session and refresh without reloading. Match the new folder name
    with Watch Folders, the selected page and all batch destinations.
  - [x] Exercise delayed, missing and failed label reads, a second rename
    and recovery. Show the stable binding ID when the name is unavailable.
    Preserve focus, polling, page boundaries and retry behavior. Prevent
    parent path disclosure. On operator 403 verify zero folder-list calls,
    no automatic retry and a working All reports link.
  - [x] Derive the initial folder name from the selected binding and
    verify all 20 page-two destinations regardless of fixture order.
- [x] **22.4 R4 · OP-26 · A22.4 · Verify Human Review completion.**
  - [x] For both roles submit 75, confirm the server committed and drop
    the HTTP 200 reply. Hold the authorized status read. Block editing,
    draft save, release and another completion while uncertain. Show a
    persistent explanation and keyboard-accessible Check status action.
  - [x] Recover to the accepted 75 and completed state in the item and
    History. Attempt to type 99 and submit again. Assert no second POST,
    one accepted decision, one expected resume job and one correct export.
    Verify draft, lookup, validation and correction history remain intact.
  - [x] Cover an abort before delivery, 502/503/504, a late commit after
    an early open read, repeated read failure, changed claim or revision,
    definite validation rejection and session expiry. Keep local work
    inspectable and protected until resolved. Never replay a write.
  - [x] Clear earlier draft retry advice during uncertain completion.
    Check retained lookup selections, skips and file adoption after a
    failed read, then verify accepted evidence on desktop and mobile.
- [x] **22.5 R5 · SH-09 · A22.5 · Respect focus after Task history closes.**
  - [x] For both roles reproduce the 1017 × 883 journey. Close history,
    focus the filename before the deferred close event and press Enter.
    Record the focus sequence. Assert one navigation to the correct batch
    and no reopened dialog. Repeat after close settles and with Escape.
  - [x] When focus has no new destination, restore the opener by batch ID.
    Reorder rows during refresh, then remove the opener and check the
    Refresh fallback. Preserve deliberate focus on another control.
    Recheck keyboard activation and late detail responses.
  - [x] Keep the original journey assertion. Add deterministic event-order
    coverage and run the original operator case at least five consecutive
    times on fresh fixtures. Record every outcome. Do not mask failures
    with sleeps, relaxed assertions or retries until green.
- [x] **22.6 Visual and journey acceptance · A22.6.**
  - [x] Follow [verification for every phase](#verification-for-every-phase).
    Compare applicable Phase 0 and 7–21 views, the post-21 review and
    matched Phase 22 captures at 1366 × 768, 390 × 844, 1920 × 1080 and
    real 200% tab zoom from 1366 × 768. Record missing equivalents.
  - [x] For R1 and R4 capture both roles before submission, during
    verification, after failed reads, on keyboard recovery and on reopen.
    Inspect PDF markers, ranges, corrected values, visible focus, disabled
    writes and persistent status after temporary notices clear.
  - [x] Correct the low-contrast split verification text found in the
    Phase 22 captures. Recheck contrast and keyboard focus at every width.
  - [x] For R2 pair the existing settings, conflict and restart views with
    actual reads and audit history. For R3 compare long old and new folder
    names, fallback ID, retained rows and denied access. For R5 capture
    the opener, immediate filename focus, fallback and destination. Check
    keyboard order, live announcements, contrast, wrapping and overflow.
  - [x] Repeat both Phase 7 journeys at 100% and 200%. Verify upload,
    split and mixed outcomes, extraction 70, reopened draft 72, accepted
    value and CSV 75, publication, unchanged assignments until explicit
    upgrade, audit history and denial of all eight admin destinations.
- [x] **22.7 Regression and release decision · A22.6.**
  - [x] Run the focused groups below, any new suites and the
    [shared verification commands](#phase-11-verification-commands).
    Include full pytest, Pyright, release graphs, CSS build when required,
    documentation tests, link checks and diff review. Repeat the
    [offline Windows package and Edge checks](../docs/developer/testing-and-verification.md#testing-and-verification)
    with an isolated build and disposable installation.
  - [x] Update relevant guides, screenshots, asset versions and Relevant
    Files. Index sanitized evidence under `output/playwright/web-usability-ia/phase-22/`.
    Record exact commands, initial failures, repeats, skips, limitations
    and a decision per finding in `tasks/uat-web-usability-and-ia-phase22.md`.
  - [x] Hold release while R1, R2 or R4 remains open. Require all five
    acceptance cases, visual comparisons, regression checks and both
    journeys to pass before closing the phase. Update PRD status and
    the verification log only after acceptance.

### Phase 22 focused regression commands

Run from the repository root. Extend the existing suites and record the
commands for any additional tests. The final loop records every run.

```powershell
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_delayed_responses.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_split_recovery.py test/visual/test_manual_split_ui.py test/integration/test_manual_split.py
.\.venv\Scripts\python.exe -m pytest -v test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/integration/test_admin_review_split_settings_api.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api test/visual/test_review_effective_settings.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_report_availability.py test/visual/test_watch_folder_management_visual.py test/integration/test_watch_folder_management_api.py test/services/test_ingress_binding_service.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_pending_work_visual.py test/visual/test_review_integrity.py test/visual/test_lookup_review_visual.py test/integration/test_review_ui_api.py test/services/test_review_service.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_journey_lookup.py test/visual/test_dashboard_recovery.py test/visual/test_document_work_visual.py test/integration/test_reports_api.py
$results = foreach ($run in 1..5) {
    .\.venv\Scripts\python.exe -m pytest -v test/visual/test_journey_lookup.py::test_operator_can_pick_up_review_and_find_batch | Out-Host
    [pscustomobject]@{ Run = $run; ExitCode = $LASTEXITCODE }
}
$results
if ($results | Where-Object ExitCode -NE 0) { throw "Review pickup or batch navigation failed." }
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
| 11 | 2,344 passed, 6 skipped · Pyright clean · 16 release graphs valid | 128 captures · steps 07 and 11 at three sizes and 200% · both role journeys passed | [A11 passed](uat-web-usability-and-ia-phase11.md) · update settings clients before rollout |
| 12 | 2,367 passed after rerun, 6 skipped · Pyright clean · 16 release graphs valid | 124 captures · steps 07 and 11 at three sizes and 200% · both role journeys passed | [A12 passed](uat-web-usability-and-ia-phase12.md) · OP-10, AD-09 and OP-11 resolved |
| 13 | 27 December 2026 · 2,376 passed, 6 skipped, 1 warning · Pyright and asset checks passed | 132 captures · steps 07 and 11 at three sizes and 200% zoom · both journeys at 100% and 200% | [A13.1–A13.3 passed locally](uat-web-usability-and-ia-phase13.md) · Phase 11 rollout guidance applies |
| 14 | 27 December 2026 · 2,382 passed, 6 skipped, 1 warning · Pyright and asset checks passed | 152 captures · steps 07 and 11 at three sizes and 200% zoom · both journeys at 100% and 200% | [A14.1–A14.3 passed locally](uat-web-usability-and-ia-phase14.md) · OP-13 and AD-11 resolved |
| 15 | 28 Dec 2026 · [Commands and results](uat-web-usability-and-ia-phase15.md#test-record) · Full rerun 2,389 passed, 6 skipped, 1 warning | Steps 07 and 11 against Phase 0 and 7–14, 144 current captures and both journeys at 100% and 200% | A15.1–A15.5 passed locally. OP-14 release block lifted |
| 16 | 29 Dec 2026 · [Commands and results](uat-web-usability-and-ia-phase16.md#test-record) · Full rerun 2,394 passed, 6 skipped, 1 warning | Steps 07 and 11 against Phase 0 and 7–15, 160 captures and both journeys at 100% and 200% | A16.1–A16.3 passed locally. OP-16 and SH-02 closed |
| 17 | 30 Dec 2026 · [Commands and results](uat-web-usability-and-ia-phase17.md#test-record) · Full rerun 2,407 passed, 6 skipped, 1 warning | Steps 06, 07 and 11 against applicable Phase 0 and 7–16 views, 152 captures plus details, both journeys at 100% and 200% | A17.1–A17.6 passed locally. AD-13 release block lifted |
| 18 | 31 Dec 2026 · [Commands and results](uat-web-usability-and-ia-phase18.md#test-record) · 2,422 passed, 6 skipped, 1 warning · Pyright clean · 16 release graphs valid | Steps 06, 07 and 11 against applicable Phase 0 and 7–17 views · 248 indexed captures including both journeys at 100% and 200% | A18.1–A18.6 passed locally. AD-16 release block lifted |
| 19 | 2,432 passed, 6 skipped, 1 warning · Pyright clean · 16 release graphs | Steps 06, 07 and 11 against applicable Phase 0 and 7–18 views, 84 matched pairs and both journeys at 100% and 200% | [A19.1–A19.6 passed locally](uat-web-usability-and-ia-phase19.md) · No Phase 19 release blocker |
| 20 | 1 Jan 2027 · [Commands and outcomes](uat-web-usability-and-ia-phase20.md#commands-and-results) · 2,442 passed, 6 skipped, 1 warning · Pyright clean · 16 release graphs | [Steps 03, 05, 06, 11 and 15](../output/playwright/web-usability-ia/phase-20/index.md) against applicable Phase 0 and 7–19 views · 124 before, 180 after and 48 journey captures | [A20.1–A20.7 passed locally](uat-web-usability-and-ia-phase20.md) · No Phase 20 release blocker |
| 21 | 1 Jan 2027 · [Commands and results](uat-web-usability-and-ia-phase21.md#commands-and-results) · 2,463 passed, 6 skipped, 1 warning · Pyright clean · 16 release graphs | [Steps 03, 05, 11 and 15](../output/playwright/web-usability-ia/phase-21/index.md) against applicable Phase 0 and 7–20 views and post-Phase 20 review · 112 before, 176 after and 48 journey captures | [A21.1–A21.8 passed locally](uat-web-usability-and-ia-phase21.md) · No Phase 21 release blocker |
| 22 | 2 Jan 2027 · [Commands and results](uat-web-usability-and-ia-phase22.md#commands-and-results) · 2,491 passed, 6 skipped, 1 warning · Pyright clean · 16 release graphs · Windows and Edge passed | [Steps 03, 05, 07, 11 and 15](../output/playwright/web-usability-ia/phase-22/index.md) against applicable Phase 0 and 7–21 views and the post-21 review · 326 indexed captures including both journeys | [A22.1–A22.6 passed locally](uat-web-usability-and-ia-phase22.md) · All five findings closed |
