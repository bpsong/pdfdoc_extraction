# Phase 20 acceptance review · 1 January 2027

[Requirements](prd-web-usability-and-ia.md#a20--unsaved-split-protection-and-consistent-recovery) · [Checklist](tasks-web-usability-and-ia.md#phase-20--unsaved-split-protection-and-consistent-recovery) · [Phase 19](uat-web-usability-and-ia-phase19.md)

**A20.1–A20.7 passed locally. No Phase 20 release blocker remains.** This phase changes
browser interactions in five production features. The application routes,
request formats, document processing, storage, permissions, claim rules,
manual saves, publication rules and polling intervals are unchanged.

## Findings and decisions

| Finding | Before | Local acceptance evidence |
| --- | --- | --- |
| OP-22 · A20.1 | Release silently removed the boundary after page 3. | Pass. Stay and Escape send no write and return focus to Release. Both roles retained pages 1, 2–3 and 4 as three documents. Discard sent one release even on repeated activation. Reclaim restored only the saved page 1 boundary at the original revision. |
| SH-05 · A20.2 | Switching from 25 to 10 left 1–25 visible after a failed request. Next skipped to 11–20. | Pass. Both roles saw the failed selection and unavailable counts. Both page buttons stayed disabled until Retry loaded 1–10 of 33 at offset 0. Next then requested offset 10. |
| AD-21 · A20.3 | A failed first overview left loading indicators, zeros and an unverified draft label. | Pass. Persistent guidance and dashes replaced unknown data. Seven settings remained usable. Refresh restored actual counts including zero published versions. A later failure marked retained information as potentially out of date. Reads produced no settings PUT, version or settings event. |
| AD-22 · A20.4 | An older overview reduced three events to two while settings still showed the new timeout. | Pass. After the older reply, three events, one published version and the latest settings event remained. The active timeout was 60 minutes, saved timeout 45, with restart guidance. The independent page-size edit stayed at 42. |
| AD-23 · A20.5 | After offset 20 failed, both folder views skipped to 40. | Pass. Both views requested 0, 20 (503), 20, 40. Each traversal returned 20, 20 and 3 entries covering the same 43 IDs once. Reverse traversal also passed. |
| SH-06 · A20.6 | Reports Refresh moved keyboard focus to the page body. | Pass. Both roles retained focus on Refresh after successful and failed requests. Tab reached the notification button and Shift+Tab returned to Refresh. Moving focus during a read was respected. |

## Additional regression checks

- Manual Split keeps selections after rejection, cancellation before delivery
  and a reply dropped after the server accepted the release. If ownership
  cannot be confirmed, **Claim** verifies it before further editing. This
  prevents a second automatic release or an implicit save. Reverting to
  the saved boundary permits direct release. Renewal, conflicting revisions,
  leaving with edits and continuation with and without splitting were covered.
- Status, ownership, document search, pipeline, sorting and Clear filters
  used the same first-page recovery. A separate failed return from a review
  retained the pipeline and retried page 2. The 13- and 23-item checks covered
  repeated errors, superseding input, both directions, focus and announcements.
- Dashboard checks included independent and combined failures, interrupted
  reads, expired sessions, late errors, late successes and a save overlapping
  Refresh. Each explicit settings change added one version and one settings
  event. The second save archived the previous version, leaving one published.
- Rapid activity requests, switching folders during a delayed read, empty
  batches and an events-only page were covered. A visibility-triggered
  refresh retained the confirmed folder offset and focused batch. Reordered
  reports preserved the focused link. Closing task history returned to the
  same batch after a background read.

## Visual comparison and role journeys

Local evidence is under `output/playwright/web-usability-ia/phase-20/`.
Use the [local index](../output/playwright/web-usability-ia/phase-20/index.md)
to open individual screenshots. The `pair-*` sheets compare
before and after. The `compare-*` sheets align earlier views. The
`audit19` sheet covers all 34 original review images. Adjacent JSON records
viewport geometry, focus and live announcements where applicable.

The matched captures used 1366 × 768, 390 × 844, 1920 × 1080 and Chromium
tab zoom of 200% from 1366 × 768 (683 CSS pixels wide). The local set has
124 before and 180 after screenshots, plus 48 journey views. New dialog,
focus, marker, range, failed release and final-page views fill gaps in the
before set. Earlier phases did not exercise every failure. These are
state and layout comparisons, not pixel equality tests.

| Walkthrough step | Historical evidence used |
| --- | --- |
| 03 · Reports | Phases 0 and 7 at the three standard sizes. The audit and matched captures supply the failure and zoom comparisons. |
| 05 · Manual Split | Phases 0 and 7 plus available desktop and zoom boundary views from the role journeys. |
| 06 · Review Queue | Phases 0, 7, 14 and 17–19 where available. The Phase 19 audit adds failed selections. |
| 11 · Overview & Settings | Phase 0 and every phase from 7 to 19 at standard sizes. Available zoom views and the audit supplement the two-tab captures. |
| 15 · Watch Folders | Phases 0 and 7 plus available intake drawers from the admin journeys. The audit and matched captures show activity pagination itself. |

The index marks unavailable equivalents. The narrow-screen pass caught
overflow from long unavailable labels and an unrelated loading panel below
filtered folder results. Unknown metrics now use dashes under an explicit
warning. Only the requested folder report is visible. The final captures
showed no page-wide horizontal overflow. The PDF viewer can scroll internally.
Both dialog choices, Retry, page controls and keyboard focus remained usable.

The operator journey ran at 100% and 200% with a local extraction adapter.
It verified upload, a standard invoice and a split PDF, two children including
one intentional extraction failure, a draft reopened at 72 from an extracted
70, completion at 75 and one CSV export at 75 for each successful document.
The admin journey checked publication of a named form and pipeline,
unchanged assignments until an explicit folder upgrade, existing document
pins, audit history and sign-out. The operator saw four navigation links
and received HTTP 403 on all eight admin destinations at both zoom levels.

## Commands and results

Run from the repository root in PowerShell with the repository environment.
The local evidence helpers are ignored. The maintained pytest regressions
run without them. The following tests first reproduced the failures on
the pre-change screens. The last command isolated the delayed response.

```powershell
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_manual_split_ui.py::test_split_release
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_review_recovery.py::test_failed_query
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_dashboard_recovery.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_dashboard_recovery.py::test_late_overview
```

The five feature versions, CSS build and release verification used

```powershell
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump manual-split-review recovery-20
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump review-queue recovery-20
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump admin-dashboard recovery-20
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump reports recovery-20
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump watch-folders recovery-20
npm run build:css
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
```

The build passed and the release checker validated all 16 feature graphs.
The focused commands below cover the Phase 20 groups and shared Phase 11
checks, grouping overlapping suites once.

```powershell
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_manual_split_ui.py test/integration/test_manual_split.py test/integration/test_review_ui_api.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_review_recovery.py test/visual/test_review_integrity.py test/visual/test_review_effective_settings.py test/visual/test_document_work_visual.py test/integration/test_reports_api.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_admin_governance_visual.py test/visual/test_pending_work_visual.py test/services/test_admin_settings_service.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_watch_folder_management_visual.py test/integration/test_watch_folder_management_api.py test/integration/test_watch_folder_binding_api.py test/services/test_ingress_binding_service.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_dashboard_recovery.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_schema_review_visual.py test/visual/test_lookup_review_visual.py test/services/test_admin_settings_edge_cases.py test/integration/test_api_edge_paths.py test/visual/test_admin_editor_usability.py test/visual/test_ui_performance_assets.py test/visual/test_operator_page_modules.py test/visual/test_frontend_phase8.py test/integration/test_new_ui_routes.py test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
.\.venv\Scripts\python.exe -m pytest -v
```

The focused groups passed with 44, 30, 98, 12, 6 and 142 tests respectively.
These runs overlap the full suite. Pyright reported zero errors, warnings
or information messages.

```powershell
$d = 'output/playwright/web-usability-ia/phase-20'
foreach ($side in 'before','after') {
    foreach ($mode in 'split','queue','admin','folder') {
        .\.venv\Scripts\python.exe -u -c "import runpy;runpy.run_path('$d/capture.py')" $side $mode
    }
}
.\.venv\Scripts\python.exe -m pytest -v --tb=short $d/test_operator.py $d/test_admin.py
.\.venv\Scripts\python.exe $d/compare.py
.\.venv\Scripts\python.exe $d/links.py
.\.venv\Scripts\python.exe -m pytest -q test/tools/test_documentation_structure.py
git diff --check
git status --short
```

Capture each side on its corresponding revision. All three journey tests
passed. During verification the fixture was corrected to use the seeded
folder ID, assign the synthetic queue to a real test pipeline and provide
the disposable pipeline alias. The race harness now controls delivery
explicitly. A preliminary full run was stopped after correcting the
expected published count and expanding the return-path checks.
The next run exposed two documentation failures. The five audience guides
now retain the required verification disclaimer. All 17 documentation
checks passed on rerun. The complete suite was restarted with these guides.

The final full run finished in 28 min 6 s with **2,442 passed, 6 skipped
and 0 failures**. The skips were one opt-in Nano OCR test, two live
LlamaCloud tests and three filesystem permission tests excluded on Windows.
The single warning concerns the deprecated pytest CallSpec2 alias imported
by AnyIO. The local link check and whitespace review passed. The four
guide screenshots matched the synthetic 390 px captures.

## Limits

Local Chromium, synthetic PDFs, isolated accounts and disposable YAML and
SQLite only. The extraction adapter returned known data. No real customer
files, production database, live provider or deployment were used. Keyboard
and live-region checks do not establish screen-reader compatibility.
The intentionally blocked global configuration and failed child demonstrate
failure handling. They are expected fixture states.
