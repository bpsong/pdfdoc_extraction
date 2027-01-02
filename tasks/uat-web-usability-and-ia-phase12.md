# Phase 12 acceptance review · 27 December 2026

[PRD](prd-web-usability-and-ia.md#a12--gateway-timeouts-and-release-recovery) · [Checklist](tasks-web-usability-and-ia.md#phase-12--gateway-timeouts-and-release-recovery) · [Phase 11 assessment](uat-web-usability-and-ia-phase11.md)

**Pass for the Phase 12 scope.** A12.1–A12.4 passed locally. OP-10,
AD-09 and OP-11 are resolved. No outstanding blocker was identified
in these workflows. The Phase 11 settings client rollout guidance remains in effect.

## Scope and method

The starting point was the working tree containing the completed Phase 11
changes. The Phase 11 report records the earlier results. Local Chromium
used disposable SQLite databases, synthetic documents, an operator and
two admin tabs. The operator began with an active claim, revision 0 and
70.00. Page size began at 25 with no settings versions or update events.

For the committed case, Playwright forwarded the write once, checked the
successful response and substituted an HTML gateway error. For the other
case it intercepted the request before forwarding. Fresh authenticated
reads verified persistence independently of UI messages. Four tests failed
before the changes, one for the operator save, two for admin Refresh and
Save Settings, and one for keyboard recovery after release.

## Findings and acceptance

| Criterion | Before | Verified behavior |
| --- | --- | --- |
| A12.1 · OP-10 | A 504 after storing 72 left local 70 marked **No changes**. Reload showed 72. | The page checks the claim and draft, identifies stored 72 and keeps 70 unsaved. Stay, canceled reload and close preserve the edit. The second explicit save restores 70.00 on reopen. |
| A12.2 · AD-09 | After committing 87 and receiving 504, Refresh or Save silently replaced the admin's intended 25. | Both show the named comparison. Escape and Cancel preserve 25. Using the saved value adopts 87. Keeping 25 requires a separate conditional PUT with expected 87. |
| A12.3 · OP-11 | A lost release reply instructed the operator to copy disabled controls. | The focused alert explains keyboard copying. The read-only list labels the supplier, amount and quantity with row context. No previous draft submission is required. |

The shared browser helper treats missing HTTP status and HTTP 502, 503
and 504 as uncertain write outcomes for these two save flows. Neither
flow automatically resubmits. An unverified draft stays protected and
read-only. A settings refresh that confirms the previous baseline leaves
the new local edit unsaved. Definite validation rejections remain editable.
Tests that formerly used 503 as a stand-in for rejection now use 422.

- **Operator.** Matching values, typing through a delayed verification,
  nested fields, claim transfer, expiry, newer revisions and failed reads
  were covered. Recovery left the clipboard sentinel intact until manual
  selection. Copying returned the full supplier text and nested quantity 3
  separately. Zero, false and blank remained distinct. Typing and paste
  could not alter them. Reload after release showed an unclaimed item.
  Session expiry returned to login. Failed ownership verification blocked
  file adoption, revalidation, repeated release, saving and completion.
- **Admin.** A fresh read failure prevented a blind save. Comparison left
  unrelated edits intact. In an additional race at both zoom levels, a
  second admin saved 43 after the first chose to keep 25. Save showed 43
  and 25 again. Starting at 25, the three commits to 87, 43 and 25 produced
  exactly three new versions and events. Choices produced none.

## A12.4 · Visual comparison and journeys

The [local evidence index](../output/playwright/web-usability-ia/phase-12/index.md)
contains the before and after images, baseline links, measurements and
request observations. The generated directory is ignored by Git. The
[operator guide](../docs/operator/reviewing-extracted-data.md#save-progress-complete-or-hand-over)
includes the release alert. The [admin guide](../docs/admin/accounts-and-settings.md#change-application-settings)
covers recovery choices.

Reviewed **124 current captures** comprising 20 before, 56 after and 48
journey views. Compared steps 07 and 11 at 1366 × 768, 390 × 844 and
1920 × 1080 against Phases 0, 7, 8, 9, 10 and 11. Compared actual 200%
tab zoom from 1366 × 768 (683 CSS pixels wide with native scrollbars)
with available Phase 9–11 zoom views. Phase 12 before captures supplied
the precise failure states absent from earlier baselines.

The first visual pass identified a missing focus outline on the release
alert. The final captures show the same outline as draft recovery. Long
values and dialog choices wrap. Measurements show no page-wide horizontal
overflow. The active amount retained focus during verification. Native
warning dialogs were checked by browser events. Checked alert and status
semantics, tab order, selection, and contrast using the existing palette
(13.35:1 for recovery text, 8.71:1 for alert text and 7.90:1 for the focus
outline against white).

Both role journeys passed at 100% and 200%. The operator checked invoice
and split uploads, mixed child outcomes, draft 72, completion at 75 and a
single export. All eight admin destinations denied operator access.
The admin checked keyboard catalog selection, form and pipeline
publication, retained assignments, a separate folder edit, settings,
accounts and audit history.

## Regression record

Counts overlap. Do not add focused runs to the full suite.

| Check | Result |
| --- | --- |
| Initial reproduction → focused retest | 4 expected failures → 7 passed including the uncommitted gateway cases |
| Review, lookup and API | 85 passed |
| Settings, API and governance | 30 passed |
| Editor, asset and documentation | 46 passed |
| Routes, lookup adoption, release, keyboard recovery, typing and concurrent settings | 49 passed |
| Visual fixture runs | 4 before, 4 after, 2 final operator recaptures, 2 competing-writer runs and 3 journey tests passed |
| Full suite, first run | 2,365 passed, 2 failed and 6 skipped in 22m 56s |
| Reconciled by test ID after rerun | 2,367 passed, 6 skipped, no unresolved failures. All 287 tests under `test/visual/` passed. |
| Static and documentation checks | Pyright clean, CSS rebuilt with no vendor diff, 16 release graphs valid, 17 documentation tests passed, links checked across 14 files, whitespace clean |

The full run initially reported two outdated route assertions for the
Phase 11 JavaScript URLs. Both passed after updating their expected
versions. A separate rerun excluding `test/visual/` passed 2,080 and
skipped six. Its 2,086 IDs were all in the original 2,373. Only the two
route results changed. The full run began before the last focus outline,
wording and recovery test refinements. The focused 49-test run and operator
recaptures checked those changes. The skips cover one real Nano OCR check, two live LlamaCloud
checks and three filesystem permission cases. Pytest reported an anyio
deprecation warning and the CSS build reported stale Browserslist data.

## Commands

From the repository root in PowerShell. The two asset bump commands record
implementation steps. The reproduction subset now expects to pass.

```powershell
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_pending_work_visual.py -k "(lost_draft_reply and 70 and 504) or (lost_settings_reply and 504) or (keyboard_recovery and release)"
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump human-review gateway-1
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump admin-dashboard gateway-1
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_pending_work_visual.py -k "(lost_draft_reply and 70 and 504) or (lost_settings_reply and 504) or gateway_before or (keyboard_recovery and release)"
npm run build:css
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_pending_work_visual.py test/visual/test_schema_review_visual.py test/visual/test_lookup_review_visual.py test/integration/test_review_ui_api.py
.\.venv\Scripts\python.exe -m pytest -v test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api test/integration/test_api_edge_paths.py test/visual/test_admin_governance_visual.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_admin_editor_usability.py test/visual/test_ui_performance_assets.py test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/integration/test_new_ui_routes.py test/visual/test_lookup_review_visual.py test/visual/test_pending_work_visual.py::test_release_recovery test/visual/test_pending_work_visual.py::test_keyboard_recovery test/visual/test_pending_work_visual.py::test_type_across_save test/visual/test_pending_work_visual.py::test_settings_write_race
undefined
.\.venv\Scripts\python.exe -m pytest -q test/tools/test_documentation_structure.py
git diff --check
git status --short
```

Local evidence helpers use the Phase 11 journey fixtures with the Phase 12
capture scenarios. The before run used the original working tree. The
committed browser regressions require none of these local helpers.

```powershell
$d = 'output/playwright/web-usability-ia/phase-12'
$env:SIDE='before'; .\.venv\Scripts\python.exe -m pytest -vs --tb=short $d/test_capture.py
$env:SIDE='after'; .\.venv\Scripts\python.exe -m pytest -vs --tb=short $d/test_capture.py
$env:SIDE='after'; .\.venv\Scripts\python.exe -m pytest -vs --tb=short $d/test_capture.py -k operator
.\.venv\Scripts\python.exe -m pytest -v --tb=short $d/test_operator.py $d/test_admin.py
$env:SIDE='after'; .\.venv\Scripts\python.exe -m pytest -vs --tb=short $d/test_race.py -k admin
.\.venv\Scripts\python.exe $d/sheet.py
.\.venv\Scripts\python.exe $d/links.py
.\.venv\Scripts\python.exe $d/results.py
```

## Limits

Gateway responses were simulated. This review did not exercise a deployed
proxy, production data, live processing providers, other browser engines
or screen reader speech output. The existing settings API migration and
cross-store crash recovery considerations from Phase 11 still apply.
Phase 12 changes browser behavior only.
