# Phase 11 acceptance review · 26 December 2026

[Requirements](prd-web-usability-and-ia.md#a11--editing-continuity-and-concurrent-update-safeguards) · [Checklist](tasks-web-usability-and-ia.md#phase-11--editing-continuity-and-concurrent-update-safeguards) · [Previous assessment](uat-web-usability-and-ia-phase10.md)

**Pass for the Phase 11 scope.** OP-08, AD-08 and OP-09 are closed. A11.1–A11.4 passed locally. No remaining release blocker was found in these workflows. Coordinate client upgrades before deploying the settings API.

## Reproduction and outcomes

The starting point was commit `5327887`. Isolated Chromium sessions used synthetic documents, disposable SQLite databases and separate admin tabs. Request barriers allowed the next user action to happen at a specific point in a save. The initial keyboard fixture was corrected to target an editable field. The original UI still failed the focus check.

| Criterion | Before | Verified outcome |
| --- | --- | --- |
| A11.1 · OP-08 | Starting at 70, submit 72 and type 7. The reply replaced the input, formatted 7.00 and moved focus to the page. Typing 5 missed the field. | The same input receives 5 and shows 75 with Unsaved changes. The database retains 72 until the second explicit save. Reopen shows 75.00. Two writes, no release or completion. A lost response followed by verification preserves typing too. |
| A11.2 · AD-08 | Both tabs read 25. B saved 43 after A checked freshness. A's delayed 87 overwrote 43 and added a second event. | The delayed PUT returns 409 and preserves 43 with one event and version. The named comparison retains 87 locally. Cancel and Escape preserve the conflict. Adopting 43 or keeping 87 sends no write. Explicit Save adds one event and version. Another change to 49 before Save triggers another comparison. |
| A11.3 · OP-09 | Disabled corrections were skipped by Tab after an unverified save. | A focused alert explains recovery. Tab and Shift+Tab reach labeled read-only corrections. Ctrl+A and Ctrl+C copied a long value and nested quantity 3 separately. The initial clipboard sentinel remained unchanged until manual copying. Zero, false and empty stay distinguishable. Typing and paste cannot mutate the values. |

Additional cases covered rejection, empty and decimal input, selection, matching values, nested fields, tabbing away, business validation, Preview Diff and lookup exclusion. Failed reads, expired or transferred claims and changed revisions retained the reload safeguard. Stay, discard and session expiry were checked. Save, completion, release and revalidation remain blocked during unresolved recovery.

Independent SQLite writers exercised conflicting multi-field updates, unrelated edits and equal values. Failure injection covered audit, file and commit errors. A forced commit failure exposed a stale YAML file during implementation. The service now restores the previous bytes and in-memory configuration on rollback. Tests also cover authentication, operator denial, CSRF, invalid requests and redaction.

## A11.4 · Visual and journey checks

The local [evidence index](../output/playwright/web-usability-ia/phase-11/index.md) pairs the originals and links the journey captures. Generated evidence is ignored by Git. The maintained guides include [keyboard recovery](../docs/operator/reviewing-extracted-data.md) and [the settings comparison](../docs/admin/accounts-and-settings.md).

- Inspected 28 before and 52 after captures, plus 48 journey views. Compared steps 07 and 11 with the matching Phase 0, 7, 8, 9 and 10 views, available zoom views and the post-10 review. The archived build supplied missing timing states. Earlier releases provide layout and navigation references.
- Compared 1366 × 768, 390 × 844 and 1920 × 1080 plus native Chromium 200% zoom from 1366 × 768 with scrollbars. The zoom viewport measured 683 CSS pixels wide. Replaced blank zoom captures and repeated the admin captures after a background tab produced the wrong dimensions.
- No page-wide horizontal overflow. The active row stayed visible. Keyboard focus, selection and scroll measurements supplemented screenshots where the caret was intermittent. Long values and dialog actions wrapped within the available width. Checked dialog names and descriptions, focus return, alert and status semantics. Recovery text contrast was 13.35:1, alert text 8.71:1 and the focus outline against white 7.90:1.
- At 100% and 200%, the operator used the four destinations, uploaded invoice and split fixtures, checked a failed child and one in review, reopened 72, completed 75 and verified one export. All eight admin routes denied operator access.
- The admin checked catalog keyboard navigation, form v2, published references, existing batch and folder assignments, a separate folder edit, settings and audit. Publication preserved existing pins. Account secret fields stayed blank.

## Verification

Run from the repository root in PowerShell. Focused counts overlap the full suite.

| Check | Result |
| --- | --- |
| Review and API | 63 passed |
| Settings, API and governance | 30 passed on the final run |
| Editors, assets and documentation | 46 passed |
| Additional review validation, timing and lookup checks | 15 passed, 20 deselected |
| Role journeys | 3 passed |
| CSS and release graphs | Rebuild succeeded, generated vendor CSS unchanged, 16 graphs valid |
| Pyright | 0 errors, warnings or information messages |
| Full suite | 2,344 passed, 6 skipped, 1 warning in 18m 55s |
| Documentation and links | 17 tests passed, 14 files checked with no missing links or anchors |
| Working tree | Diff whitespace check passed. Pre-existing edits remain local. |

The six skips covered one real Nano OCR case, two live LlamaCloud checks and three filesystem permission scenarios. These cases are outside the Phase 11 workflows.

The full run began before the final rollback and validation refinements. Focused settings and browser tests were repeated after those edits. The frontend build reported outdated Browserslist data. Pytest reported an anyio deprecation warning.

```powershell
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_pending_work_visual.py -k "type_across or keyboard_recovery or settings_write_race"
.\.venv\Scripts\python.exe -m pytest -q --tb=short test/services/test_admin_settings_service.py -k 'simultaneous or rollback'
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump human-review continuity-1
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump admin-dashboard continuity-1
npm run build:css
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_pending_work_visual.py test/visual/test_schema_review_visual.py test/visual/test_lookup_review_visual.py test/integration/test_review_ui_api.py
.\.venv\Scripts\python.exe -m pytest -v test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api test/integration/test_api_edge_paths.py test/visual/test_admin_governance_visual.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_admin_editor_usability.py test/visual/test_ui_performance_assets.py test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_review_business_validation_visual.py test/visual/test_pending_work_visual.py test/visual/test_lookup_review_visual.py -k 'draft_edit_continuity or keyboard_recovery or type_across or review_claim or lookup_review or settings_write_race or lost_settings'
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
git diff --check
git status --short
.\.venv\Scripts\python.exe -m pytest -q test/tools/test_documentation_structure.py
```

The first two commands are reproduction subsets. The following local capture helpers supplement the committed regression tests and require the ignored evidence directory.

```powershell
$d = 'output/playwright/web-usability-ia/phase-11'
.\.venv\Scripts\python.exe $d/baseline.py
foreach ($side in 'before','after') {
    $env:SIDE = $side
    .\.venv\Scripts\python.exe -m pytest -vs --tb=short $d/test_capture.py
    .\.venv\Scripts\python.exe -m pytest -vs --tb=short $d/test_capture.py -k admin
}
.\.venv\Scripts\python.exe -m pytest -v --tb=short $d/test_operator.py $d/test_admin.py
.\.venv\Scripts\python.exe $d/sheet.py
.\.venv\Scripts\python.exe $d/links.py
```

## Deployment considerations

Coordinate the browser and API release. The [settings contract](../docs/reference/api-contracts.md#admin-settings-updates) requires a typed `expected` value per submitted key. Older clients and stale bundles omitting it receive HTTP 400. Refresh the UI and update any direct callers before rollout. Resolve 409 responses explicitly.

This assessment covers local Chromium and simulated service failures. It excludes production deployment, live external processing, other browser engines and assistive technology speech output. A sudden process or machine failure between YAML replacement and SQLite commit can still interrupt cross-store consistency. Exception rollback cannot guarantee crash recovery across both stores.
