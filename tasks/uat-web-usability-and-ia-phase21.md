# Phase 21 acceptance review · 1 January 2027

[Checklist](tasks-web-usability-and-ia.md#phase-21--manual-split-recovery-and-information-accuracy) · [Requirements](prd-web-usability-and-ia.md#a21--manual-split-recovery-and-information-accuracy) · [Local visual index](../output/playwright/web-usability-ia/phase-21/index.md)

**A21.1–A21.8 passed locally.** All seven findings are closed, including
OP-23 and OP-24. No Phase 21 release blocker remains. Changes are confined
to the browser, regression tests and documentation. The processing engine,
storage, review APIs, permissions and continuation rules are unchanged.

## Findings and decisions

| Finding | Observed before the change | Verified outcome |
| --- | --- | --- |
| OP-23 · A21.1 · Both roles | Removing the second boundary after a lost save reply showed a clean two-document plan. Storage had three documents and leaving raised no warning. | Pass. The page compares against the verified revision. Stay and Escape preserved the edit and returned focus to Release. Saving explicitly restored the two-document plan on reload. Discard sent one release and reclaim restored boundaries 1 and 3. |
| OP-24 · A21.2 · Both roles | With the decision committed and processing pending, the page still allowed an edit and another confirmation. | Pass. An uncertain decision blocks editing, saving, release and confirmation. Enter or Space on Check status only reads the item. Both split and skip showed Decision saved and linked to the correct batch after verification and on reload. |
| SH-07 · A21.3 · Both roles | A failed initial report claimed zero batches and failures while tables still said loading. | Pass. Dashes, unavailable rows and Refresh guidance persisted after the notice expired. The recovered fixture showed four batches and one failure. A later failure marked retained results out of date. An empty SQLite summary showed real zeros. |
| AD-24 · A21.4 · Admin | A new audit entry appeared beside Saved 60 after a second tab saved 45. | Pass. The overview advanced from two to three events. The settings panel identified 60 as last known and preserved the unsaved page size of 42. Recovery showed active 60, saved 45 and restart guidance. Refresh added no PUT, configuration version or audit event. |
| AD-25 · A21.5 · Admin | Folder identity was missing and identical times and statuses obscured individual batches. | Pass. Both views name the authorized folder or fall back to its binding ID. Twenty distinct link names matched the destination IDs. The folder label omits parent directories. |
| AD-26 · A21.6 · Admin | Next replaced a full final page with an empty page. | Pass. At 20 and 40 the last rows and page number remained visible, Next was disabled and focus stayed with a usable control. An events-only third page remained reachable in the dialog. The report ended with the batches. |
| SH-08 · A21.7 · Operator | A denied folder URL offered another attempt. | Pass. One 403 displayed administrator guidance without folder details. Visibility changes did not retry. Enter on All reports opened the unfiltered report. Expired sessions returned to login, a missing folder cleared old rows and a 503 remained retryable. |

### Checks on existing behavior

- The split cases ran with both accounts. Starting from revision 1, the
  first save produced 2, the interrupted save produced 3 and an explicit
  correction produced 4. The discard branch preserved its last saved
  revision. Rejection, a change of owner, renewal, an aborted send,
  conflicting revisions, tab close and repeated failed reads were exercised.
  An unchanged early read never unlocked an uncertain final decision.
- The pending-decision fixture accepted the write through the existing
  service and interrupted delivery before continuation. The browser made
  one completion request. Resuming once sent two distinct child IDs for
  a single boundary or just the original ID for skip. The integration
  cases separately checked duplicate resume protection.
- Both folder views covered 0, 1, 19, 20, 21, 40 and 43 batches. Checks
  included reverse traversal, a delayed response after switching folders,
  failed page reads, keyboard focus and 41 configuration events. The
  report obtains the optional folder name only after an authorized
  activity read. Permissions, API contracts and page size are unchanged.
- Additional checks covered summary refresh and row focus, task-history
  return, non-overlapping polling, initial and partial settings failures,
  out-of-order reads and same-field conflicts.

## Visual comparison and role journeys

The [local evidence index](../output/playwright/web-usability-ia/phase-21/index.md)
identifies each source. A missing equivalent is a gap in historical coverage.
The post-Phase 20 review and fresh pre-change captures supply the failure
states. Older journey screens provide layout context only.

| Step | 1366 × 768 | 390 × 844 and 1920 × 1080 | 200% tab zoom from 1366 × 768 |
| --- | --- | --- | --- |
| 03 · Reports | 0, 7, 20 | 0, 7, 20 | 20 |
| 05 · Manual Split | 0, 7–8, 10–20 | 0, 7, 20 | 7–8, 10–20 |
| 11 · Settings | 0, 7–20 | 0, 7–20 | 9–20 |
| 15 · Watch Folders | 0, 7–8, 10–20 | 0, 7, 20 | 7–8, 10–20 |

The first mobile pass revealed a long disabled decision label extending
outside its button. Decision and retry actions now span the narrow grid.
The processing link appears after confirmation. End-of-list focus stays by
the report controls. The before and after sets include different states
where actions became unavailable or recovery added a new step.

The index includes 112 before, 176 after and 48 journey screenshots.
The 133 available historical comparisons cover all requested phases across
the four steps. The additional review images are separate. No page-wide
horizontal overflow was measured in the final captures. Long IDs wrapped,
the focused status check was reachable at 200% and the end message stayed
beside the pager. Errors remained understandable after the notices cleared.

**Separate cosmetic observation.** The existing split summary uses the
plural “boundaries” even when only one is selected. The count, markers and
page ranges were correct. This wording is outside the seven findings.

- **Operator at 100% and 200%.** Uploaded the ordinary and split fixtures,
  checked a saved boundary, mixed child outcomes and the processing history.
  The extraction value was 70, the reopened draft was 72 and completed
  review and CSV both showed 75. The pipeline version stayed pinned.
- **Admin at 100% and 200%.** Published a named review form and pipeline.
  Existing assignments stayed pinned until an explicit folder upgrade.
  Verified the audit event, settings, role change and a blocked global
  configuration. Navigation exposed twelve links to admin and four to
  operator. All eight admin-only destinations denied operator access.

## Commands and results

Before editing the UI, the initial ten split and eight reporting and
settings cases failed. Three additional cases covered changed claims for
each role and folder error recovery. The focused runs below passed 56,
26, 108, 47 and 101 tests respectively. The nine report tests passed again
after extending the assertions to every metric and a real empty summary.
The shared Phase 11 files were distributed across the groups. Counts overlap
the full run. Pyright returned zero diagnostics and all 16 release graphs
validated. Rebuilding Tailwind produced no vendor CSS change.

The initial full run was stopped to correct the test browser context used
for closing a tab and the expected focus at the end of a folder report.
The replacement run collected 2,469 cases. Additional assertions for
narrow split buttons and summary metrics were run in the focused suites
after that collection. The five guide images matched their local captures.

**Full suite · 2,463 passed, 6 skipped, 0 failed in 31 min 18 s.**
The skips were one opt-in Nano OCR check, two live LlamaCloud checks and
three permission tests excluded on Windows. AnyIO emitted one warning
about the deprecated pytest CallSpec2 alias. All 17 documentation checks,
the local links and anchors, and the whitespace check passed. Both
journeys passed in three harness tests.

```powershell
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_split_recovery.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_report_availability.py
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump manual-split-review recovery-21
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump admin-dashboard recovery-21
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump reports recovery-21
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump watch-folders recovery-21
npm run build:css
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_split_recovery.py test/visual/test_manual_split_ui.py test/integration/test_manual_split.py test/integration/test_review_ui_api.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_report_availability.py test/visual/test_dashboard_recovery.py test/visual/test_document_work_visual.py test/visual/test_frontend_phase8.py test/integration/test_reports_api.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_review_recovery.py test/visual/test_admin_governance_visual.py test/visual/test_pending_work_visual.py test/services/test_admin_settings_service.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_watch_folder_management_visual.py test/integration/test_watch_folder_management_api.py test/integration/test_watch_folder_binding_api.py test/services/test_ingress_binding_service.py test/integration/test_new_ui_routes.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_schema_review_visual.py test/visual/test_lookup_review_visual.py test/services/test_admin_settings_edge_cases.py test/integration/test_api_edge_paths.py test/visual/test_admin_editor_usability.py test/visual/test_ui_performance_assets.py test/visual/test_operator_page_modules.py test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_report_availability.py
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v
```

The local harness lives under ignored output. Run each capture mode on its
corresponding implementation. The before captures predate the UI changes.
The commands below group the individual invocations by side. The journeys
reuse the Phase 20 driver with the output redirected to Phase 21.

```powershell
$d='output/playwright/web-usability-ia/phase-21'
$b='output/playwright/web-usability-ia/phase-20'
foreach ($side in 'before','after') {
    foreach ($mode in 'split','complete','folder','reports','admin') {
        .\.venv\Scripts\python.exe -u -c "import runpy;runpy.run_path('$d/capture.py')" $side $mode
    }
}
.\.venv\Scripts\python.exe -u -c "import sys,pytest; from pathlib import Path; sys.path.insert(0,'$b'); import journey; journey.root=Path('$d'); raise SystemExit(pytest.main(['-q','--tb=short','-p','no:cacheprovider','$b/test_operator.py','$b/test_admin.py']))"
.\.venv\Scripts\python.exe $d/compare.py
Copy-Item $d/after/390/operator-split-confirm-lost.png docs/operator/assets/split-check-status.png
Copy-Item $d/after/390/operator-reports-first.png docs/operator/assets/reports-unavailable.png
Copy-Item $d/after/390/admin-timeout-failed.png docs/admin/assets/timeout-last-known.png
Copy-Item $d/after/390/admin-watch-identity.png docs/admin/assets/folder-batch-links.png
Copy-Item $d/after/390/admin-reports-empty.png docs/admin/assets/folder-batches-end.png
.\.venv\Scripts\python.exe $d/links.py
.\.venv\Scripts\python.exe -m pytest -q test/tools/test_documentation_structure.py
git diff --check
git status --short
```

## Limits

These checks used local Chromium, synthetic PDFs, disposable YAML and
SQLite, controlled interruptions and an offline extraction adapter. No
production database, customer files, external OCR provider or deployment
was involved. Keyboard and live-region checks do not certify screen-reader
behavior. The failed child and blocked global configuration are intentional
test states.

A lost final reply followed only by unchanged open reads cannot establish
that a late write is impossible. The page keeps that decision locked.
Check status again or have an administrator verify the batch before
acting. There is no automatic write or continuation retry.
