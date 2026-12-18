# Implementation checklist — Pipeline and Review Forms

[Product requirements](prd-admin-usability.md) · [Walkthrough evidence](research-admin-invoice-line-items-2026-12-16.md) · 16 December 2026

**Status — Phases 0–6 complete.** Only the two existing admin nodes are in scope.
The overall UI architecture stays unchanged. The verified Windows candidate is separate from the installed app.

## Delivery rules

- Use the current FastAPI templates, production JavaScript modules and Tailwind build.
  Scope styles to each editor root. No global CSS rules, new navigation, new routes,
  backend changes, format changes, dependencies or prototype work.
- Keep Pipeline and Review Forms independent. Pass optional selection context
  between the existing pages. No embedded form editor, ownership relationship,
  persistent sync, automatic repinning or single combined publication.
- Use the current APIs for authorised reads and writes. New comparisons are
  UI guidance only. If data is unavailable, show uncertainty and retain manual
  actions. Do not widen the API or change validation to solve a UI limitation.
- Before starting a phase, check its prerequisites. Add discovered work here,
  keep Relevant Files current and record the commands, results, limitations and
  evidence for each phase. Check off each item after verification. A parent
  closes only when all its children pass. Use synthetic fixtures throughout.

## Relevant Files

Paths are relative to the repository root. Existing modules are candidate
touchpoints, not a requirement to change every file.

| File or group | Purpose and boundary |
| --- | --- |
| `tasks/prd-admin-usability.md`, `tasks/tasks-admin-usability.md` | Scope, acceptance criteria, work and verification log |
| `tasks/research-admin-invoice-line-items-2026-12-16.md` | Historical observations, including issues deferred by scope |
| `web/templates/pipeline_config.html`, `web/static/js/pipeline_config.js` | Pipeline layout, selected task, loading, revision and actions |
| `web/static/js/pipeline-config/` | Reuse `api.js`, `workspace-view.js`, `model.js`, `parameters.js`, `task-editors.js`, `preview.js` and `lifecycle.js` |
| `web/templates/schema_editor.html`, `web/static/js/schema-editor/` | Independent form library and editor. Reuse `api.js`, `controller.js`, `model.js`, `view.js` and `business-rules.js` |
| `web/static/js/admin-field-comparison.js`, `web/static/js/admin-editor-navigation.js`, `web/static/js/pipeline-config/gate-advisories.js` | Field projection, safe handoffs and gate advisories on the two pages. No global registration or persistence |
| `web/static/js/schema-editor/preview.js`, `web/static/js/schema-editor/reuse.js`, `web/static/js/admin-publication.js` | Synthetic preview, selective additions and publication recovery |
| `web/static/css/app.css`, `web/static/css/admin-editors.css`, `web/static/css/vendor.css` | Isolate editor styles and verify generated CSS |
| `tasks/uat-admin-usability-2026-12-16.md` | Phase 5 acceptance findings and original Edge conditions |
| `tasks/uat-admin-usability-2026-12-17.md` | Phase 5 Edge acceptance results, restart verification and remaining usability issues |
| `web/static/js/pipeline-config/index.js`, `web/static/js/schema-editor/index.js` | Load versioned module graphs in both editors |
| `test/integration/test_new_ui_routes.py`, `test/integration/test_versioned_admin_pages.py`, `test/visual/test_pipeline_controller_modules.py`, `test/visual/test_schema_editor_modules.py` | Entry-point asset contracts and cache regression coverage |
| `test/visual/test_admin_editor_usability.py`, `test/visual/test_admin_field_comparison.py` | Browser journeys and field comparison cases |
| `test/visual/test_schema_editor_regressions.py` | Ensure the publication dialog starts at its heading |
| `test/pipeline_visual_editor_prototype/test_production_parameter_parity.py` | Verify the production table label, unchanged option value and ordering |
| `test/integration/test_versioned_pipeline_phase13.py` | Verify both pins survive form publication |
| `test/visual/test_schema_review_visual.py`, `test/visual/test_business_rules_editor_visual.py` and suites listed below | Reuse existing fixtures, keyboard checks and visual baselines. Adapt the business rule tests to explicit confirmation |
| `docs/admin/managing-pipelines.md`, `docs/admin/managing-review-forms.md`, `docs/admin/configuring-extraction.md` | Update the affected instructions and screenshots during implementation |
| `web/templates/app_base.html`, `web/static/js/human-review/`, `modules/services/versioned_admin_service.py`, `modules/services/pipeline_template_service.py`, `modules/services/review_schema_version_service.py` | Read-only references for navigation, reviewer behaviour, usage, validation and version contracts |
| `docs/admin/assets/pipeline-draft-workspace.png`, `docs/admin/assets/review-form-workspace.png` | Synthetic browser screenshots used in the two updated guides |
| `tools/smoke_admin_editors.py`, `docs/developer/testing-and-verification.md` | Separate disposable EXE setup, Edge release journey, layout and restart checks |
| `test/integration/test_admin_release_preservation.py`, `test/integration/test_versioned_pipeline_phase13.py` | Compare required and optional lookup decisions, exact assignments and downstream exports |
| `test/visual/test_business_validation_acceptance_visual.py`, `test/visual/test_generic_business_rules_visual.py`, `test/visual/test_ui_performance_assets.py` | Exercise explicit form publication and normalized named route selection |
| `tools/portable/build.py`, `tools/portable/smoke.py` | Existing packaging tools, invoked unchanged |

## Phase 0 — Establish the preservation baseline

Prerequisites are the [architecture](../docs/design_architecture.md), [version ownership](../docs/architecture/configuration-and-versioning.md), [verification guide](../docs/developer/testing-and-verification.md) and approved two-node scope.

- [x] **0.1 Inventory current behaviour (A8, A10).** Record existing working-tree changes. Capture both admin pages and one adjacent page at the test widths. Inventory navigation, shortcuts, template lifecycle, provider editors, advanced JSON, version selection, rules, diff, file browsing, cleanup and error recovery. Map every control to a destination in the revised pages.
- [x] **0.2 Prepare isolated fixtures (A1, A4–A6).** Use a temporary app, SQLite database, local test files and fake providers. Create independent pipelines A and B, both pinned to form F v1, an unused form and an unrelated form with the same version number. Include an assigned watch folder, accepted document and open review before any upgrade.
- [x] **0.3 Set the comparison case.** Use header keys `invoice_date`, `invoice_number` and `invoice_total`. Add a required `line_items` table to A only. Use required text `description` and number `line_amount`, optional numeric `quantity` and `unit_price`. Include a customised label, help, business rule and derived read-only lookup value. Provide matching and missing register cases.
- [x] **0.4 Record baseline evidence.** Run relevant existing suites below before edits. Record existing failures separately. Capture redacted canonical definitions, versions, API outcomes and operator behaviour for unchanged fixtures. Verify a no-change save or publish follows the existing contract.
- [x] **Phase 0 complete** after the fixtures reproduce the missing-table advisory gap and both pinned consumers are verified.

## Phase 1 — Improve each existing editor independently

Depends on Phase 0. Covers R0–R3 and A1–A3, A7, A8, A10.

- [x] **1.1 Pipeline workspace.** Keep the existing page and task editor. Place steps and properties side by side when space permits. Stack with a step selector on smaller screens. Keep template details readable and save, validation, diff and publish accessible. Retain the live comparison and every inventoried task and lifecycle action.
- [x] **1.2 Review Forms workspace.** Keep standalone search, selection, creation, version history and usage. Let the library collapse within the page. Place form actions and current identity together. Confirm direct use with no pipeline selected, including when the library is empty.
- [x] **1.3 Correct state feedback.** Update all revision labels from the accepted response. Indicate dirty, saving, validated, failed and stale states. Label actions that first save. Stop on save failure. Ignore late reads for another template, retain local inputs on conflict and avoid saving an unchanged draft twice.
- [x] **1.4 Field editing.** Align labels across the two existing editors without changing native types. Show table keys, labels, types, required state and actions in a compact layout. Retain existing advanced options. Keep the active group open and focus the newly added key. Restore focus and scroll after edits and errors. Preserve manually customised labels.
- [x] **1.5 Order and provider safeguards.** Compare working and saved order by full paths. Display the saved order and explain differences. Keep Move actions and extraction schema position distinct. Exercise scalar lists, objects, tables, GLM limits, LiteParse, LlamaCloud and approved custom tasks. No automatic provider changes or new metadata.
- [x] **1.6 Verify.** Add keyboard and resize tests for four successive additions, cancellation, duplicate keys, validation focus and a long name. Compare untouched definitions after round-trip. Run the editor and accessibility suites below, rebuild CSS and review the generated diff.
- [x] **Phase 1 complete** after 1.1–1.6 pass and all baseline actions remain reachable.

## Phase 2 — Show shared usage and compare safely

Depends on Phase 1. Covers R1, R4 and A1, A4, A5, A8, A10.

- [x] **2.1 Show accurate usage.** In Review Forms reuse `GET /api/admin/review-schemas/{template_id}/usage`. Group by pipeline template ID. Expand each pipeline version, task key, form version and status. Distinguish historical references, distinct pipeline count, no consumers and unavailable usage. Never infer active intake from dependency count.
- [x] **2.2 Link existing pages.** From Review Gate open the independent Review Forms page with the form selected. Restore the original pipeline and step on return using validated IDs and allowlisted local destinations. Handle unsaved changes, browser Back, removed tasks, missing templates, archived forms and expired sessions. Never transfer payloads or secrets through URLs.
- [x] **2.3 Build a read-only comparison.** Use existing redacted template, draft and exact-version reads. Resolve step order, enabled state and lookup returns before each gate. Compare full nested paths, types, groups, table children and required flags. Distinguish supported, missing, incompatible and unknown. Test repeated keys in different groups, multiple gates, downstream producers and ambiguous custom outputs.
- [x] **2.4 Display advisories.** Show the selected version and any candidate draft separately. Give each finding a field path and recovery action. Keep the server result authoritative. Do not disable publication solely because extraction contains extra fields. Never downgrade an existing blocking finding.
- [x] **2.5 Verify.** Assert A and B can share the same ID. A new F draft or published F v2 leaves both pins untouched. The warning on A persists until a compatible version is selected. Test an unavailable comparison, an ineligible dependency, a stale response and operator denial. Check that comparison sends no mutation requests.
- [x] **Phase 2 complete** after 2.1–2.5 pass and existing manual selection remains usable during advisory failures.

## Phase 3 — Reuse fields, preview and publish separately

Depends on Phase 2. Covers R3–R5 and A3–A8.

- [x] **3.1 Choose a source inside Review Forms.** Make **Use extraction fields** optional. Select a saved pipeline revision or published version, then an extraction task. Show source identity, current target draft, its base and usage. Support a new independent form or an existing draft. Keep previous draft edits visible.
- [x] **3.2 Preview additions.** Map known text, numeric, Boolean, object and table structures conservatively. Preserve integer vs decimal and required vs optional. Show unrepresentable fields, renames, changed types and collisions for manual resolution. Never copy arbitrary parameters, instructions, paths or credentials. A preset uses the same reviewed additions.
- [x] **3.3 Apply to working form only.** Support selecting additions, cancelling, applying twice and undoing before save. Preserve existing customisations, rule bindings, nested paths and unrelated fields. Recheck source revision and target revision before reuse. On conflict retain work and require a refreshed comparison. Use the normal explicit form save with its expected revision.
- [x] **3.4 Preview within Review Forms.** Use local synthetic examples, including long text, a missing price and multiple rows. Identify provisional vs saved order and exact version. Check that preview causes no network writes, uploads, claim changes, real register reads or provider calls. Keep every preview interaction separate from the working draft.
- [x] **3.5 Confirm each publication independently.** The form summary lists usage, current revision and proposed changes. The pipeline summary lists template, revision, enabled tasks, diff, selected versions, server findings and advisories. Preserve existing expected-revision checks and safeguards against archived or unchanged publication. Prevent double submits. Never predict IDs or select the latest version automatically.
- [x] **3.6 Verify partial success and recovery.** Publish F v2. Reload after a simulated lost response, reconcile history and verify no duplicate version. Fail A's save or publish, confirm A and B remain pinned to v1, then explicitly select F v2 and release only A. Verify earlier reviews, accepted work and watch bindings remain unchanged.
- [x] **3.7 Verify document independence.** Compare and reuse a legal contract configuration with nested parties, typed lists and repeating obligations. Preview long text and optional blanks using field types alone. Verify that no invoice-specific fields or labels are introduced and no provider or existing configuration changes.
- [x] **Phase 3 complete** after all seven items pass, including manual creation, manual field entry and publication without importing from a pipeline.

## Phase 4 — Regression and packaged Windows release gate

Depends on Phase 3. Covers A1–A10. A source-only pass is insufficient.

- [x] **4.1 Browser regression.** Exercise both pages at the observed 1082 × 1025 Edge window, 1366 × 768, wide desktop, narrow viewport and 200% zoom. Cover both sidebar states, keyboard-only operation, focus, reduced motion, readable contrast and screen-reader labels. Compare the existing shell, unrelated pages and operator access against Phase 0.
- [x] **4.2 Offline workflow regression.** Verify old assignments resolve their original IDs and new intake uses the selected A version. Check required no-match remains blocked, optional skip still requires its existing conditions, matching review completes once, and duplicate completion cannot resume twice. Compare approved values and downstream JSON, CSV and artifact registration against the baseline. Keep operator and worker code unchanged.
- [x] **4.3 Update admin guidance and run release suites.** Document independent ownership, advisory limits, actual save semantics, saved order and two-step release. Run focused, full, type, CSS and portable checks. Record commands, counts, skips, baseline differences and redacted evidence.
- [x] **4.4 Package and smoke-test.** Run the Windows checks below on a clean release checkout that includes new tracked assets. Confirm packaged resources and offline startup, login, paused binding and restart. Use an isolated Windows test environment with port 8765 available. Never point this test at a running user installation.
- [x] **4.5 Exercise the packaged UI in Edge.** In a separate disposable installation, use synthetic configuration and the existing login flow. Open both independent admin nodes. Create F standalone, share v1 between A and B, edit A, reproduce the missing table, compare and apply once, preview and publish F v2. Confirm neither pin changed. Return to A, explicitly select v2, validate and publish A. Restart the EXE and verify A uses F v2, B uses F v1, usage history is accurate, unchanged shell links work and no editor asset is missing. No live provider or cloud key required.
- [x] **4.6 Final scope review and recovery.** Review changed paths and generated styles. Check that no production runtime assets outside the two editors changed except scoped compiled CSS. On regression revert the affected editor assets as a matched build and retest the previous UI against a disposable copy. Preserve all saved drafts, published versions and accepted work. Do not roll back the database or automatically repin consumers.
- [x] **4.7 Resolve outdated test expectations.** Verify the explicit form confirmation and named-route selection in the broader browser suites.
- [x] **Phase 4 complete.** The verification log includes the packaged EXE hash and Edge result.

## Phase 5 — UAT remediation

Phase 4 and the 16 December Edge UAT are complete. Preserve existing saved
order semantics, server validation and all version assignments.

- [x] **5.1 Upgrade safety.** Version the full editor module graphs and isolate the editor stylesheet. Verify a previously used profile loads working controls without a hard refresh.
- [x] **5.2 Linked form layout.** Wrap the action group and protect title, status and focus at the original Edge size, including unsaved edits and both panels.
- [x] **5.3 Publication.** Expose exact-version differences from every step and at validation. Provide a gate shortcut, lead with the summary, collapse the diff and keep publication advisory.
- [x] **5.4 Editing.** Improve table naming, order feedback, column count, repeated entry, version names, drawer actions and keyboard focus after rename.
- [x] **5.5 Release evidence.** Update guidance, verify a synthetic shared form and a non-invoice configuration, rebuild styles and the isolated EXE, check Edge and record results.
- [x] **Phase 5 complete** after all checks above.

## Phase 6 — Admin follow-up from the 17–18 December Edge walkthrough

See the [Phase 5 acceptance report](uat-admin-usability-2026-12-17.md).
These findings are separate from the completed release checks.

- [x] **6.1 Nested field navigation.** Expand each parent and position the target below the sticky header. Test linked and standalone forms with nested tables and groups, both library states and unsaved edits.
- [x] **6.2 Refresh comparison.** Confirm the refreshed revision and explain deselections. Verify that changed source fields cannot be applied from a stale selection.
- [x] **6.3 Column editing.** Reduce repeated scrolling, keep the library status readable and test the review sample at a narrow operator pane width. Group repeated advisories by source and check all differences remain visible before publication.
- [x] **6.4 Verification.** Update the admin guides, rebuild CSS and the isolated Windows EXE, exercise the upgrade in Edge and record regression results.
- [x] **Phase 6 complete** after all checks above.

Persistent custom order and changes to Human Review require a separate scope decision.

## Verification commands

Run in PowerShell from the repository root. Run each focused group when its phase changes the corresponding area.
Run new test paths once created. Rebuild CSS whenever required by repository
guidance and before inspecting packaged assets.

### Editors and comparison

```powershell
npm run build:css
.\.venv\Scripts\python.exe -m pytest -v test\visual\test_pipeline_controller_modules.py test\visual\test_pipeline_metadata_visual.py test\visual\test_glm_ocr_pipeline_editor.py test\visual\test_liteparse_pipeline_editor.py test\visual\test_pipeline_cleanup_visual.py
.\.venv\Scripts\python.exe -m pytest -v test\visual\test_schema_editor_modules.py test\visual\test_schema_editor_regressions.py test\visual\test_schema_review_visual.py test\visual\test_business_rules_editor_visual.py test\visual\test_lookup_editor_visual.py
.\.venv\Scripts\python.exe -m pytest -v test\visual\test_admin_editor_usability.py test\visual\test_admin_field_comparison.py
```

### Versioning, security and workflow preservation

```powershell
.\.venv\Scripts\python.exe -m pytest -v test\integration\test_versioned_schema_api.py test\integration\test_versioned_pipeline_api.py test\integration\test_versioned_pipeline_phase13.py test\integration\test_versioned_admin_route_matrix.py test\security\test_versioned_configuration_security.py
.\.venv\Scripts\python.exe -m pytest -v test\workflow\test_versioned_workflow_execution.py test\integration\test_review_pause_resume.py test\integration\test_lookup_review.py test\integration\test_review_business_validation_api.py test\integration\test_pipeline_selection_upload_api.py
```

### Release

```powershell
.\.venv\Scripts\python.exe -m pytest -v test\tools\test_documentation_structure.py test\tools\test_portable.py test\tools\test_portable_key.py
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
git diff --check
```

### Windows packaging

Follow the [packaging prerequisites](../docs/it-support/deployment-and-upgrades.md#build-and-verify-the-exe).
The default smoke script uses a disposable directory and covers provisioning
and restart. It does not exercise the editor UI. Perform 4.5 separately with
a synthetic placeholder for initial setup and no live extraction.

```powershell
.\.venv\Scripts\python.exe -B -m tools.portable.build
.\.venv\Scripts\python.exe -B -m tools.portable.smoke
.\.venv\Scripts\python.exe -B -m tools.smoke_admin_editors --exe .\dist\DocFlow.exe
Get-FileHash .\dist\DocFlow.exe -Algorithm SHA256
```

## Verification log

| Phase | Status | Evidence to record |
| --- | --- | --- |
| 0 | Passed | Baseline inventory, fixtures, existing failures and version IDs |
| 1 | Passed | Responsive layouts, keyboard paths, focus, revision and editor parity |
| 2 | Passed | Shared usage, exact dependency and advisory matrix |
| 3 | Passed | Merge, preview isolation, publication and conflict recovery |
| 4 | Passed | 2,274 passed, 6 skipped. Packaged Edge, restart, layout and scope checks passed. See Phase 4 below. |
| 5 | Passed | 2,277 passed, 6 skipped. Packaged upgrade in Edge, shared contract form, layout checks and both restarts passed. |

Use only sanitised synthetic evidence. Never retain credentials, tokens, live
customer files, raw extraction output or the user's runtime database.

## Implementation evidence

**Baseline** — The 20 focused suites below passed before implementation (133 tests).
The new shared fixture and six temporary Chromium captures passed separately.
A and B both reference F v1. A's saved draft alone adds five paths which the
old validation and diff UI did not enumerate as missing from F. The visual
server seeds a watch binding, accepted work, open review and unrelated versions.
The business rules and lookup suites supply separate rule and matching/missing
register fixtures. The API suites cover canonical definitions and unchanged publication.
Existing local edits in app.css and test_schema_review_visual.py, the output
folder and three planning files were present before implementation.

**Control map** — Shell links, keyboard navigation, create/import/export,
metadata, availability, archive and cleanup retain their existing destinations.
Pipeline draft actions move to the guide, with ordering and reset in Draft,
provider controls, file browsing and advanced JSON in Step Parameters, and live
steps, validation, diff, bindings and YAML below. Review Forms keeps the library,
field outline, pattern tests, rules and metadata. Validation joins the form
header. History, findings, usage and canonical preview remain in the form page.

**Phase 1** — The editor groups and initial layout test passed (78).
The follow-up drawer cancellation, keyboard columns, duplicate and failed-save
checks passed after fixing expansion on rename. npm run build:css succeeded.
Review of the CSS diff caught an unused DaisyUI selector from a variable
name. The variable has been renamed for the next build.

**Phase 2** — Five comparison, round-trip, unavailable-read and delayed
response tests passed. Network checks exclude the shell's session refresh.
A separate shared-form SQLite integration test passed after publishing F v2.
Both consumers still reference the same v1. The complete explicit upgrade
through the browser is exercised in Phase 3.

**Phase 3** — All manual and linked editor journeys passed. The shared-form
test reads a real saved draft, compares an exact published version, cancels,
applies, undoes, reapplies, previews, and publishes against temporary SQLite.
It recovers a lost publication response using the returned version history.
A failed pipeline save keeps both v1 pins intact. A subsequent explicit upgrade
creates A v2 with F v2. A v1, B v1, an accepted A document, an open F review
and a watch folder assigned to A v1 keep their previous IDs.

A separate browser journey uses a configured legal contract and different
task keys. It checks optional integer, boolean, text, scalar list, object and
table structures through comparison, preview, save and validation. Field
names and document types do not drive the new features. The pre-existing
editable invoice example on a new LlamaCloud Split step stays unchanged.
Unsupported shapes require manual review. No live model calls were made.

During verification the earlier one-click business-rule tests needed the new
confirmation step. They now verify invalid edits cannot reach confirmation.
Multiple forms exposed a named-route lookup issue. Resolving the file
extension against the stable key fixed it. Pyright identified an unchecked
optional fixture draft, which is now asserted before use.

**Commands executed from the repository root** — 201 distinct focused tests
passed across the groups below. The first three groups covered 198 cases.
The last group repeated affected cases and included three additional tests.
The CSS build removed only two obsolete utility rules. Pyright reported zero
errors or warnings. The build reported stale Browserslist data and pytest
reported an AnyIO deprecation warning. Full release, package and live Edge
verification are deferred to Phase 4.

```powershell
.\.venv\Scripts\python.exe -m pytest -q --tb=short test/visual/test_pipeline_controller_modules.py test/visual/test_pipeline_metadata_visual.py test/visual/test_glm_ocr_pipeline_editor.py test/visual/test_liteparse_pipeline_editor.py test/visual/test_pipeline_cleanup_visual.py test/visual/test_schema_editor_modules.py test/visual/test_schema_editor_regressions.py test/visual/test_business_rules_editor_visual.py test/visual/test_lookup_editor_visual.py test/visual/test_admin_field_comparison.py test/visual/test_admin_editor_usability.py
.\.venv\Scripts\python.exe -m pytest -q --tb=short test/visual/test_schema_review_visual.py test/integration/test_new_ui_routes.py test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m pytest -q --tb=short test/integration/test_versioned_schema_api.py test/integration/test_versioned_pipeline_api.py test/integration/test_versioned_pipeline_phase13.py test/integration/test_versioned_admin_route_matrix.py test/security/test_versioned_configuration_security.py test/workflow/test_versioned_workflow_execution.py test/integration/test_review_pause_resume.py test/integration/test_lookup_review.py test/integration/test_review_business_validation_api.py test/integration/test_pipeline_selection_upload_api.py
.\.venv\Scripts\python.exe -m pytest -q --tb=short test/visual/test_admin_field_comparison.py test/visual/test_admin_editor_usability.py test/visual/test_schema_editor_regressions.py test/tools/test_documentation_structure.py
npm run build:css
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
git diff --check
```

## Phase 4 release verification — 16 December 2026

**Scope and recovery.** The clean build used disposable local commit
`934bebfea483b405bcaca46b920469ca53318179` on `73b5427`. Its 16 changed files
are the two editor templates, their JavaScript and styles. All 117 tracked
web files matched the packaged runtime archive byte for byte, including all
six new modules. The existing operator tooltip changes in the development
copy of app.css were excluded. The Tailwind build removed only the unused
`content-end` and `lg:grid-cols-[minmax(14rem,1fr)_2fr_auto]` rules.
The application shell, operator pages, API, database, worker, provider
integrations and configuration formats are unchanged.

Keep the previous EXE and back up DocFlowData with the app stopped before
switching builds. If a regression occurs, test the previous matched build
against an isolated copy of current data first. Preserve drafts, published
versions and accepted documents. Leave database history and version
assignments in place. Never run both builds against the same data folder.

**Regression results.** The two focused groups passed 61 and 47 cases
respectively, with some overlap. The full suite ran in three disjoint groups
with 2,076 nonvisual passes, 82 and 116 visual passes, six skips and no failures
(2,280 collected). The skips cover two opt-in live LlamaCloud checks, optional
Nano OCR and three Windows permission tests. The only pytest warning was the
AnyIO plugin's deprecated pytest import. Pyright returned zero errors and warnings. The CSS build warned of stale
Browserslist data. The documentation structure check passed all 17 cases.
The broader test runs exposed stale form publication and file-name
expectations. The updated tests exercise explicit confirmation and route key
normalisation. Operator access restrictions and existing navigation passed.

The offline tests verified original and new document assignments. A required
lookup with no match blocked completion. Skipping an optional lookup required
a reason. A corrected review resumed once, a duplicate returned HTTP 409, and
the registered JSON and CSV exports matched the approved values. These tests
use synthetic data. No live providers or customer documents were used.

**Windows candidate.** The offline standard smoke check passed first launch,
administrator authentication, the paused binding and restart. The EXE is
117,953,024 bytes. Its SHA-256 is
`37961259E154F219079161C2FE38FA6AAB41D12F27CD698CAE92B7C2593272FF`.
The unsigned copy in `dist/admin-phase4-37961259/DocFlow.exe` matched this
hash. The same directory contains `DocFlow.exe.sha256` and `edge-smoke.txt`.
The installed EXE and the previous top-level dist files were left in place.

**Packaged Edge 159.0.4402.55 passed.** A standalone contract form v1 was
shared by A and B. Only A gained an obligations table. Review Forms detected
the missing fields and previewed two rows with four configured columns.
Publishing form v2 left both pipelines on v1. After explicitly upgrading
and publishing A, a restart confirmed A v2 used form v2, B v1 used form v1
and all three historical references remained correct. The separate admin
links, Upload navigation, asset loads and JavaScript error checks passed.

Headless Edge covered 1082 × 1025, 1366 × 768, 1920 × 1080, 390 × 844
and native 200% zoom with both sidebar states and reduced motion enabled.
Keyboard focus, accessible names, live status roles and page width passed.
The sampled enabled actions and status text measured 14.68:1 after CSS
transitions settled. The harness waits for the editors and transitions
without changing the content security policy. This is automated coverage.
No manual screen reader session or live document submission was performed.

**Commands.** Run from the repository root. Run each full-suite group in a
separate PowerShell session. The build and standard smoke commands used
the clean disposable checkout and the repository virtual environment.

```powershell
.\.venv\Scripts\python.exe -m pytest -q --tb=short test/tools/test_portable.py test/tools/test_portable_key.py test/tools/test_documentation_structure.py test/integration/test_lookup_review.py test/integration/test_review_pause_resume.py test/integration/test_versioned_pipeline_phase13.py test/workflow/test_versioned_workflow_execution.py
.\.venv\Scripts\python.exe -m pytest -q --tb=short test/integration/test_admin_release_preservation.py test/integration/test_versioned_pipeline_phase13.py test/integration/test_business_validation_acceptance.py test/integration/test_generic_business_validation_acceptance.py test/integration/test_lookup_pipeline.py
npm run build:css
.\.venv\Scripts\python.exe -m pytest -q --tb=short test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
git diff --check
git -C build/admin-phase4-1216 diff --check HEAD^ HEAD
```

```powershell
.\.venv\Scripts\python.exe -m pytest -q --tb=short -rs -p no:cacheprovider --ignore=test/visual | Tee-Object -FilePath build/admin-phase4-tests0.txt; exit $LASTEXITCODE
.\.venv\Scripts\python.exe -m pytest -q --tb=short -rs -p no:cacheprovider test/visual -k "test_admin or test_app_icons or test_business or test_config or test_frontend or test_generic or test_glm or test_human or test_journey or test_liteparse or test_lookup" | Tee-Object -FilePath build/admin-phase4-tests1.txt; exit $LASTEXITCODE
.\.venv\Scripts\python.exe -m pytest -q --tb=short -rs -p no:cacheprovider test/visual -k "not (test_admin or test_app_icons or test_business or test_config or test_frontend or test_generic or test_glm or test_human or test_journey or test_liteparse or test_lookup)" | Tee-Object -FilePath build/admin-phase4-tests2.txt; exit $LASTEXITCODE
```

```powershell
Push-Location build\admin-phase4-1216
..\..\.venv\Scripts\python.exe -B -m tools.portable.build
..\..\.venv\Scripts\python.exe -B -m tools.portable.smoke
Pop-Location
.\.venv\Scripts\python.exe -B -m tools.smoke_admin_editors --exe build\admin-phase4-1216\dist\DocFlow.exe
Get-FileHash build/admin-phase4-1216/dist/DocFlow.exe -Algorithm SHA256
Get-FileHash .\dist\admin-phase4-37961259\DocFlow.exe -Algorithm SHA256
```

## Phase 5 release verification — 17 December 2026

**Scope.** The [Edge findings](uat-admin-usability-2026-12-16.md) led to changes
in the Pipeline and Review Forms pages. Both remain independent admin nodes.
The versioned stylesheet and all editor module imports share the same asset
version. The production option label changed to **Table (list of objects)**.
The stored type is still `List[Any]`. There is no document-type condition,
new API, database migration, change to the operator screen or automatic
version switch. The existing save operation still sorts fields by key.
Draft move controls now explain the effect before a save.

**Windows candidate.** Disposable build commit
`e0f5106dd12b326b868859bcfa24156ff0a8a3f0` on the Phase 4 build changed
only 14 web files. All 118 web files in the runtime ZIP matched the clean
copy byte for byte. The existing unrelated reviewer tooltip edit in the
working copy was excluded. The earlier EXE and installed data were left
in place. The Phase 4 recovery instructions above still apply.

The packaged candidate is `dist/admin-phase5-6B41A23B/DocFlow.exe`.
Both the build and release copies have SHA-256
`6B41A23B01418EB39867FF485D1C5A87A2344291C290A8F9391C4B92FEF0EFD5`.
The standard offline smoke test verified first login, a paused watch folder
and retention of credentials and the binding across restart. The release
folder includes both smoke logs and a checksum.

**Upgrade check.** Headless Edge 159.0.4402.55 loaded both old editors
using the Phase 4 EXE. After replacing only the temporary executable and
signing in again, the same browser context retained its cache and the app
retained its test database. There was no hard refresh. A synthetic contract
form was shared between two pipelines. Adding an obligations table and four
columns produced a five-field advisory before entering the gate and at the
top of the publish dialog. The full diff stayed collapsed. The gate shortcut
opened the correct step. Reuse, Undo availability, preview and return
worked. Publishing the form left both consumers on v1. After changing only
A and restarting, A used v2, B used v1 and historical references were intact.

The unsaved linked form fit with the library open and closed at 1062 × 940.
Layouts passed at 1082 × 1025, 1366 × 768, 1920 × 1080, 390 × 844 and
native 200% zoom with reduced motion. Sampled text contrast was 14.68:1.
Chromium checked linked and standalone forms, repeated column entry,
keyboard focus, drawer labels, refresh requests, exact version names,
unavailable comparisons and reopening the publish dialog after viewing its
diff. No live provider, existing user profile or customer PDF was used.
The earlier invoice result remains a Phase 4 observation. Operator table
scrolling and durable custom field order remain outside this change.

**Regression checks.** The final nonvisual run passed 2,076 tests and
skipped optional Nano OCR, two live LlamaCloud checks and three Windows
permission tests. The two disjoint visual groups passed 84 and 117 tests.
Focused groups passed 54 and 23 checks with overlap. The separate
refresh check passed. The initial run caught a stale source assertion for
the old option label. The corrected test still verifies the stored value
and the full option order. Pyright returned zero errors and warnings.
Tailwind rebuilt successfully with an outdated Browserslist data warning.
The pytest run reported an AnyIO plugin deprecation warning.

**Commands.** Run each test command from the repository root in its own
PowerShell session. For the packaged checks, run the build first and then
each smoke check separately on a free port 8765.

```powershell
npm run build:css
.\.venv\Scripts\python.exe -m pytest -q --tb=short -p no:cacheprovider test/visual/test_admin_editor_usability.py -x *> build/phase5-editor.log; exit $LASTEXITCODE
.\.venv\Scripts\python.exe -m pytest -q --tb=short -p no:cacheprovider test/tools/test_documentation_structure.py test/visual/test_ui_performance_assets.py test/visual/test_schema_editor_regressions.py test/visual/test_admin_editor_usability.py test/integration/test_admin_release_preservation.py *> build/phase5-targeted.log; exit $LASTEXITCODE
.\.venv\Scripts\python.exe -m pytest -q --tb=short -p no:cacheprovider test/pipeline_visual_editor_prototype/test_production_parameter_parity.py test/visual/test_admin_editor_usability.py *> build/phase5-parity.log; exit $LASTEXITCODE
.\.venv\Scripts\python.exe -m pytest -q --tb=short -p no:cacheprovider test/visual/test_admin_editor_usability.py::test_reuse_preview_and_independent_release *> build/phase5-refresh.log; exit $LASTEXITCODE
.\.venv\Scripts\python.exe -m pytest -q --tb=short -p no:cacheprovider -rs --ignore=test/visual *> build/phase5-nonvisual.log; exit $LASTEXITCODE
.\.venv\Scripts\python.exe -m pytest -q --tb=short -p no:cacheprovider -rs test/visual -k "test_admin or test_app_icons or test_business or test_config or test_frontend or test_generic or test_glm or test_human or test_journey or test_liteparse or test_lookup" *> build/phase5-full1.log; exit $LASTEXITCODE
.\.venv\Scripts\python.exe -m pytest -q --tb=short -p no:cacheprovider -rs test/visual -k "not (test_admin or test_app_icons or test_business or test_config or test_frontend or test_generic or test_glm or test_human or test_journey or test_liteparse or test_lookup)" *> build/phase5-full2.log; exit $LASTEXITCODE
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
git diff --check
git -C build/admin-phase4-1216 diff --check HEAD^ HEAD
Push-Location build\admin-phase4-1216; ..\..\.venv\Scripts\python.exe -B -m tools.portable.build *> ..\phase5-build.log; exit $LASTEXITCODE
.\.venv\Scripts\python.exe -B -m tools.smoke_admin_editors --exe build\admin-phase4-1216\dist\DocFlow.exe --previous-exe dist\admin-phase4-37961259\DocFlow.exe *> build/phase5-edge.log; exit $LASTEXITCODE
Push-Location build\admin-phase4-1216; ..\..\.venv\Scripts\python.exe -B -m tools.portable.smoke *> ..\phase5-smoke.log; exit $LASTEXITCODE
Get-FileHash build/admin-phase4-1216/dist/DocFlow.exe -Algorithm SHA256
Get-FileHash dist/admin-phase5-6B41A23B/DocFlow.exe -Algorithm SHA256
```


## Phase 6 release verification — 18 December 2026

[Edge walkthrough findings](uat-admin-usability-2026-12-17.md) covered three
remaining issues. Changes affect only Pipeline and Review Forms. The application
still uses separate form and pipeline publication, explicit version selection,
key-sorted saves and the same validation, extraction and review services.

1. Nested outline links open the enclosing groups and tables and focus the key.
   Browser tests checked the heading and key with the library open and closed,
   unsaved edits and both ways of opening a form.
2. Refresh shows the saved draft revision or exact published version. It retains
   the task when available and rechecks the proposed fields by path and content.
   Tests cover changed fields, a new revision, a missing task, a failed request
   and stale additions at Apply and Save.
3. The four-column extraction example fits in the 1062 × 940 drawer. Both
   editors keep the core controls visible and put extra settings under
   **Column options**. The library badge stays on one line. Gate differences
   can collapse by source and still appear individually at publication.
   The optional 348 px preview uses synthetic examples and a locally scrollable
   table. It approximates clipping and width. The operator screen is unchanged.

The Windows build used disposable commit
`deaaae42e5e7a5cfce4df7c22a5a978d0b569459` on the Phase 5 build.
The 12 changed production files are the two templates, editor stylesheet
and editor modules. All 118 web assets in the runtime archive matched that
copy byte for byte. The unrelated operator tooltip edit was excluded.

The isolated candidate `dist/admin-phase6-22B3CFA1/DocFlow.exe` matches the
build SHA-256 `22B3CFA15C257D608E44B609981D25AA304AA55E8CCDA50BADBDC5B6D5DC26D4`.
The same folder contains the checksum, Edge log and portable smoke log.
No existing installation, prior release, operator data or main Git index was changed.

Headless Edge 159.0.4402.70 reused the Phase 5 cache and temporary database.
The synthetic contract journey verified refresh, nested navigation, column
options, keyboard scrolling and independent publication. Both pipelines
remained on v1 when v2 of the shared form was published. After moving only
the first pipeline to v2, both selections and historical references survived
restart. Four viewport sizes and 200% zoom passed. The separate portable
smoke verified login and retained the paused folder binding after restart.
No live extraction, invoice submission or manual acceptance run was performed.

The full regression suite passed in three disjoint runs (2,076 + 87 + 117
= 2,280 passes, six skips). The skips covered an optional OCR package, two
live provider tests and three platform-specific permission tests. Pyright
returned zero errors or warnings. Tailwind rebuilt with an outdated Browserslist
data warning. Pytest reported an AnyIO deprecation warning. One early test
used a script evaluation blocked by the content security policy. The corrected
assertion checks the scroll position directly. All four column checks passed.
The focused editor and preservation run passed 48 tests, followed by 19
documentation and gate checks. These overlap the full suite.

### Phase 6 verification commands

Run each command that exits in its own PowerShell session from the repository
root. Use the clean disposable build copy for packaging. Run the EXE checks
one at a time on port 8765.

```powershell
npm run build:css
.\.venv\Scripts\python.exe -m pytest -q --tb=short -p no:cacheprovider test/visual/test_admin_editor_usability.py -k 'outline or keyboard_columns or linked_form_header' *> build/phase6-nav.log; exit $LASTEXITCODE
.\.venv\Scripts\python.exe -m pytest -q --tb=short -p no:cacheprovider test/visual/test_admin_editor_usability.py -k "refresh or stale_source or target_revision or reuse_preview" *> build/phase6-refresh.log; exit $LASTEXITCODE
.\.venv\Scripts\python.exe -m pytest -q --tb=short -p no:cacheprovider test/visual/test_admin_editor_usability.py -k "drawer or linked_form_header or reuse_preview or legal_contract" *> build/phase6-colscheck.log; exit $LASTEXITCODE
.\.venv\Scripts\python.exe -m pytest -q --tb=short -p no:cacheprovider test/visual/test_admin_editor_usability.py test/visual/test_schema_editor_regressions.py test/visual/test_ui_performance_assets.py test/integration/test_admin_release_preservation.py test/pipeline_visual_editor_prototype/test_production_parameter_parity.py *> build/phase6-focused.log; exit $LASTEXITCODE
.\.venv\Scripts\python.exe -m pytest -q --tb=short -p no:cacheprovider test/tools/test_documentation_structure.py test/visual/test_admin_editor_usability.py::test_linked_form_and_usage test/visual/test_admin_editor_usability.py::test_publication_leads_with_form_differences *> build/phase6-group.log; exit $LASTEXITCODE
.\.venv\Scripts\python.exe -m pytest -q --tb=short -p no:cacheprovider -rs --ignore=test/visual *> build/phase6-full0.log; exit $LASTEXITCODE
.\.venv\Scripts\python.exe -m pytest -q --tb=short -p no:cacheprovider -rs test/visual -k "test_admin or test_app_icons or test_business or test_config or test_frontend or test_generic or test_glm or test_human or test_journey or test_liteparse or test_lookup" *> build/phase6-full1.log; exit $LASTEXITCODE
.\.venv\Scripts\python.exe -m pytest -q --tb=short -p no:cacheprovider -rs test/visual -k "not (test_admin or test_app_icons or test_business or test_config or test_frontend or test_generic or test_glm or test_human or test_journey or test_liteparse or test_lookup)" *> build/phase6-full2.log; exit $LASTEXITCODE
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe *> build/phase6-types.log; exit $LASTEXITCODE
Push-Location build\admin-phase4-1216; ..\..\.venv\Scripts\python.exe -B -m tools.portable.build *> ..\phase6-build.log; exit $LASTEXITCODE
.\.venv\Scripts\python.exe -B -m tools.smoke_admin_editors --exe build\admin-phase4-1216\dist\DocFlow.exe --previous-exe dist\admin-phase5-6B41A23B\DocFlow.exe *> build/phase6-edge.log; exit $LASTEXITCODE
Push-Location build\admin-phase4-1216; ..\..\.venv\Scripts\python.exe -B -m tools.portable.smoke *> ..\phase6-smoke.log; exit $LASTEXITCODE
Get-FileHash build/admin-phase4-1216/dist/DocFlow.exe -Algorithm SHA256
Get-FileHash dist/admin-phase6-22B3CFA1/DocFlow.exe -Algorithm SHA256
git -C build/admin-phase4-1216 diff --check HEAD^ HEAD
git diff --check
```
