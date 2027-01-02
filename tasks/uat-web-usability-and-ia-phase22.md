# Phase 22 verification — Delayed responses and shared settings

2 January 2027 · [Checklist](tasks-web-usability-and-ia.md#phase-22--regression-hardening) · [Acceptance criteria](prd-web-usability-and-ia.md#a22--regression-hardening) · [Local evidence index](../output/playwright/web-usability-ia/phase-22/index.md)

**Local regression sign-off passed.** All five findings met A22.1–A22.6.
The Phase 22 release hold is lifted. Roll out the timeout comparison
with any client that explicitly changes the review-gate timeout.

## Decisions by finding

### R1 · OP-25 · Manual Split · Passed for both roles

Tab A saved page 1 at revision 2. B replaced it with page 3 and received
202 at revision 3. After the delayed acknowledgement, A read the current
item before unlocking. It showed pages 1–3 and 4, Decision saved and the
correct View processing link. Reload matched. A sent only the draft.

The split fixture leaves continuation for explicit verification. One
resume produced the expected two child IDs or the original unsplit ID.
A newer draft kept local choices visible with an exit warning. Release,
expiry and transfer disabled edits. A failed verification read left Check
status usable by keyboard. Dropped draft replies retained Phase 21 recovery.
The mixed batch journey exercised normal background dispatch.

### R2 · AD-27 · Shared timeout · Passed for admin

After saving 45, the full submission with threshold 0.96 and stale 60
returned 409 and changed nothing. A threshold-only patch retained 45.
The reverse order and same-value retry passed. With a gate read paused,
the other connection attempted `BEGIN IMMEDIATE` and waited until the
first writer finished. Both GETs, stored settings and saved YAML agreed.
Each effective update produced one version and event. Rejected and
identical updates produced none. File replacement and commit failures
preserved the prior file, memory and SQLite state.

With a read-only startup snapshot, active 60 and saved 45 coexisted until
restart. The original claim retained 60 minutes and a new claim used 45.
Invalid legacy values, bounds, CSRF and operator denial passed. Integrations
changing the timeout must supply the
[saved integer comparison](../docs/reference/api-contracts.md#shared-timeout-in-review-gate-rules).
Threshold-only clients need no change.

### R3 · AD-28 · Folder identity · Passed for admin and denied access

Refresh resolved the new leaf name on the same binding without a reload.
A delayed, missing or failed label left the authorized ID and links usable.
A later success replaced the fallback. An older reply could not restore
the original name. Page 2, the batch links and focus survived. No parent
path appeared. Operator denial stopped polling without listing folders
and All reports worked.

### R4 · OP-26 · Human Review · Passed for both roles

After a committed 200 was dropped, Check status retrieved 75.00 and
focused Review complete. Typing 99 and invoking the disabled button made
no change. The item and History agreed. Each offline workflow produced
one completion event, one resume job and one CSV containing 75.

Tested abort before delivery, 502/503/504, early open reads, late commit,
two failed reads, changed revision or claim, definite rejection and
expired session. Corrections remained visible. Lookup tests retained the
selected record, skip and replacement-file proposal, then showed accepted
evidence. The page hides earlier draft retry advice during verification.

### R5 · SH-09 · Task history · Passed for both roles

The original suite on `81e56fd` had 2,462 passes, one operator pickup
failure and six skips. At 1017 × 883 the deterministic reproduction
recorded button → filename → button. After the fix the sequence ended
on the filename. Enter opened the batch once. Escape, settled Close,
a different focus choice, reorder, a removed opener and late detail
responses passed. The original operator case passed on five fresh
fixtures in order, with exit codes 0, 0, 0, 0, 0. Its assertion is unchanged.

## Visual comparison

Isolated Chromium sessions used native scrollbars, synthetic PDFs,
disposable YAML and SQLite, same-account tabs and separate admin clients.
Compared 108 matched pairs and 48 additional after views at 1366 × 768,
390 × 844, 1920 × 1080 and real 200% zoom from 1366 × 768 (683 CSS pixels).
The index also includes 48 standard journey and 14 lost-reply workflow
views. The [original review](../output/playwright/web-usability-ia/review-81e56fd/review.md)
compares `81e56fd` with `5327887`. R1 and R3 were new, R2 extended a YAML
overwrite to SQLite, and R4 and R5 reproduced on both revisions.

Each cell counts available equivalents across Phase 0 and 7–21 out of 16.
The index marks missing equivalents. Older views establish layout and
navigation. Only matched cases establish the effect of delayed replies.

| Step | 1366 | 390 | 1920 | 200% | Visual result |
| --- | ---: | ---: | ---: | ---: | --- |
| 03 · Reports | 4 | 4 | 4 | 2 | Visible focus stayed on the wrapped filename and Enter reached processing. |
| 05 · Manual Split | 15 | 4 | 4 | 14 | The marker and range list reflected the accepted decision. Keyboard recovery reached View processing. |
| 07 · Human Review | 16 | 14 | 14 | 13 | The editable error state gave way to protected entries, keyboard verification and accepted values. |
| 11 · Settings | 16 | 16 | 16 | 13 | The conflict dialog retained the edit and showed saved 45. The restart notice and audit rows remained visible. |
| 15 · Watch Folders | 15 | 4 | 4 | 14 | Long names and the fallback ID wrapped while the same batch links remained visible. |

The initial split verification text measured 2.75:1 on the light background.
Reusing the dark review error style raised it to 7.42:1. The review notice
measured 10.22:1. Both Check status controls showed a 2 px keyboard outline.
Messages remained after transient notices cleared. Checked live regions,
control states, focus order and scroll widths. No after view introduced
page-wide horizontal scrolling. PDF scrolling stayed within the viewer.
Blank PDF pages in the split fixture are intentional. Reviewed contact sheets
of all captures and inspected changed states at full resolution.

### Role journeys

- **Operator at 100% and 200%.** Uploaded an invoice, reopened draft 72
  from extraction 70, accepted 75 and verified the export and corrected
  result. One child deliberately failed and the other continued. The
  assigned pipeline version stayed pinned.
- **Admin at 100% and 200%.** Published the form and pipeline, checked
  unchanged assignments until explicit upgrade, inspected intake and
  audit history, then confirmed denial of eight admin destinations
  after switching to operator.

## Commands and results

Run from the repository root in Windows PowerShell. Local drivers and
logs live under ignored output. Log redirection is omitted below.

### Initial failures and corrections

Each finding failed on the original build. Folder seeding pushed the
initial focus fixture off the recent list. Using the ID of a visible
batch reproduced the actual race for both roles. The first capture's
string polling was blocked by CSP and replaced with a close-event promise.

The first Human Review assertions expected unformatted 75 and simulated
401 with a still-valid cookie. The checks now require 75.00 after acceptance
and expire the session. The folder test initially fulfilled an already
handled route. It now holds a resolved GET in the browser. One standalone
run passed 21 cases and failed the initial folder-name assertion. SQLite
had selected a different valid synthetic binding. The test now compares
the exact name from the selected binding and all 20 batch destinations.
The lookup probe originally used a control assertion on a disabled fieldset. It now
checks the fieldset property and all contained inputs and buttons. That
investigation also exposed stale draft advice, corrected and retested.

The combined journey command passed the three standard cases. The two
supplemental cases reused the first server's configuration and could not
select their new pipeline. Both passed in fresh processes.

```powershell
$d='output/playwright/web-usability-ia/phase-22'
$b='output/playwright/web-usability-ia/phase-20'
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/integration/test_admin_review_split_settings_api.py::test_gate_prevents_stale_timeout test/visual/test_delayed_responses.py -k "not admin or gate"
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_delayed_responses.py::test_immediate_filename_focus
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_delayed_responses.py -k "review or cookie"
.\.venv\Scripts\python.exe -m pytest -xv --tb=short test/visual/test_delayed_responses.py::test_lost_review_completion[admin]
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_delayed_responses.py -k "not delayed_draft"
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_delayed_responses.py -k "folder or filename"
.\.venv\Scripts\python.exe -m pytest -v --tb=short -p no:cacheprovider $d/lookup.py test/visual/test_delayed_responses.py::test_delayed_draft[operator-skip] test/visual/test_delayed_responses.py::test_delayed_draft[admin-skip] test/visual/test_schema_review_visual.py::test_review_field_recovery test/visual/test_dashboard_recovery.py::test_report_focus
.\.venv\Scripts\python.exe -m pytest -v --tb=short -p no:cacheprovider $d/lookup.py test/visual/test_delayed_responses.py::test_lost_review_completion
```

### Regression checks

The focused groups overlap with the full suite. Counts are separate.

| Group | Result |
| --- | --- |
| Split recovery, UI, integration and two-tab cases | 63 passed |
| Settings service, integration and visual checks | 46 passed |
| Folder reports, management and bindings | 18 passed |
| Human Review and lookup | 96 passed |
| Reports and journeys | 13 passed |
| Shared review, settings and editor groups | 107, 46 and 46 passed respectively |
| Asset, module, route and portable tests | 75 passed |
| Additional lookup and failed-draft recovery | 4 passed |
| New delayed-response suite | 22 passed on the final standalone run, including the binding-specific assertion |
| Full pytest | 2,491 passed, 6 skipped, 1 warning in 34 min 10 s. Exit code 0. |
| Pyright and frontend | 0 errors and warnings, 16 release graphs valid, CSS rebuilt with no bundle diff and an outdated Browserslist data notice |
| Documentation | 17 passed. Local file and anchor checks passed, including all 567 links in the visual index. All three guide images matched their captures. |
| Windows package and Edge | Passed twice, including the rebuild after the lookup message correction. Edge 159.0.4402.78 checked four widths, 200% zoom, keyboard and contrast. Restart preserved credentials, the binding, both exact version selections and usage history. |

```powershell
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump manual-split-review recovery-22
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump human-review recovery-22
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump reports recovery-22
npm run build:css
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_split_recovery.py test/visual/test_manual_split_ui.py test/integration/test_manual_split.py test/visual/test_delayed_responses.py::test_delayed_draft
.\.venv\Scripts\python.exe -m pytest -v test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/integration/test_admin_review_split_settings_api.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api test/visual/test_review_effective_settings.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_report_availability.py test/visual/test_watch_folder_management_visual.py test/integration/test_watch_folder_management_api.py test/services/test_ingress_binding_service.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_pending_work_visual.py test/visual/test_review_integrity.py test/visual/test_lookup_review_visual.py test/integration/test_review_ui_api.py test/services/test_review_service.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_journey_lookup.py test/visual/test_dashboard_recovery.py test/visual/test_document_work_visual.py test/integration/test_reports_api.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_pending_work_visual.py test/visual/test_schema_review_visual.py test/visual/test_lookup_review_visual.py test/integration/test_review_ui_api.py
.\.venv\Scripts\python.exe -m pytest -v test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api test/integration/test_api_edge_paths.py test/visual/test_admin_governance_visual.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_admin_editor_usability.py test/visual/test_ui_performance_assets.py test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m pytest -v test/tools/test_portable.py test/tools/test_portable_key.py test/visual/test_ui_performance_assets.py test/visual/test_human_review_modules.py test/visual/test_operator_page_modules.py test/integration/test_new_ui_routes.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_delayed_responses.py
$results = foreach ($run in 1..5) {
    .\.venv\Scripts\python.exe -m pytest -v test/visual/test_journey_lookup.py::test_operator_can_pick_up_review_and_find_batch *> $d/repeat$run.log
    [pscustomobject]@{ Run = $run; ExitCode = $LASTEXITCODE }
}
$results
if ($results | Where-Object ExitCode -NE 0) { throw "Review pickup or batch navigation failed." }
.\.venv\Scripts\python.exe -m pytest -v -rs
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
```

### Visual evidence and journeys

Use the before side on the pre-fix build. The after side includes the
contrast and keyboard verification repeats. The drivers use disposable
fixtures and start their own servers.

```powershell
$env:PYTHONPATH='.'
foreach ($side in 'before','after') {
    foreach ($role in 'admin','operator') {
        foreach ($mode in 'split','human','focus','folder') {
            .\.venv\Scripts\python.exe -u $d/capture.py $side $mode $role
        }
    }
    .\.venv\Scripts\python.exe -u $d/capture.py $side admin admin
}
.\.venv\Scripts\python.exe -u -c "import sys,pytest; from pathlib import Path; sys.path.insert(0,'$b'); import journey; journey.root=Path('$d'); raise SystemExit(pytest.main(['-sv','--tb=short','-p','no:cacheprovider','$b/test_operator.py','$b/test_admin.py','$d/lost.py']))"
.\.venv\Scripts\python.exe -u -c "import sys,pytest; from pathlib import Path; sys.path.insert(0,'$b'); import journey; journey.root=Path('$d'); raise SystemExit(pytest.main(['-sv','--tb=short','-p','no:cacheprovider','$d/lost.py::test_lost[operator]']))"
.\.venv\Scripts\python.exe -u -c "import sys,pytest; from pathlib import Path; sys.path.insert(0,'$b'); import journey; journey.root=Path('$d'); raise SystemExit(pytest.main(['-sv','--tb=short','-p','no:cacheprovider','$d/lost.py::test_lost[admin]']))"
.\.venv\Scripts\python.exe $d/compare.py
Copy-Item $d/after/390/operator-split-failed.png docs/operator/assets/split-verify-draft.png
Copy-Item $d/after/390/operator-human-failed.png docs/operator/assets/review-check-status.png
Copy-Item $d/after/390/folder-fallback.png docs/admin/assets/folder-binding-id.png
```

### Isolated Windows package

The candidate uses tracked application files plus the changed modules
and web assets. Run this block in its own PowerShell process so its Git
environment is local to the candidate. The smoke tests use a temporary
installation and browser profile. The normal distribution and installed
data are untouched.

```powershell
git archive --format=zip --output="$d/candidate.zip" HEAD modules main.py standard_step web tools requirements.txt
if ($LASTEXITCODE) {exit $LASTEXITCODE}
.\.venv\Scripts\python.exe -m zipfile -e $d/candidate.zip $d/candidate
if ($LASTEXITCODE) {exit $LASTEXITCODE}
git diff --name-only HEAD -- modules web | ForEach-Object {Copy-Item -LiteralPath $_ -Destination (Join-Path "$d/candidate" $_) -ErrorAction Stop}
$env:GIT_DIR=(git rev-parse --absolute-git-dir)
$env:GIT_WORK_TREE=(Resolve-Path "$d/candidate").Path
.\.venv\Scripts\python.exe -B -c "from pathlib import Path; from tools.portable import build; build.ROOT=Path('$d/candidate').resolve();print(build.build())"
.\.venv\Scripts\python.exe -B -c "import os,socket; from tools.portable.smoke import main; s=socket.socket();s.bind(('127.0.0.1',8765));s.close();os.chdir('$d/candidate');main()"
.\.venv\Scripts\python.exe -B -m tools.smoke_admin_editors --exe $d/candidate/dist/DocFlow.exe
```

### Documentation and handoff

```powershell
.\.venv\Scripts\python.exe $d/links.py
.\.venv\Scripts\python.exe -m pytest -v test/tools/test_documentation_structure.py
git diff --check
git status --short
```

## Limits

The skips were one opt-in Nano OCR case, two live LlamaCloud cases and
three Windows permission cases. The warning is AnyIO's deprecated pytest
`CallSpec2` import. The full run overlapped the contrast and prior-draft
message checks. The final 22-case standalone run included those assertions
and the binding-specific fixture correction. Pyright passed again.

The checks use offline synthetic inputs and controlled delays. They do
not measure live interruption frequency, certify screen-reader behavior
or exercise external OCR providers. There was no production deployment.
A lost reply followed only by open reads cannot prove that a late commit
is impossible. The editor stays protected and Check status performs
reads only. An administrator can verify the item before further action.
