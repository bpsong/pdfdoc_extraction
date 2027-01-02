# Phase 13 acceptance review · 27 December 2026

[Requirements](prd-web-usability-and-ia.md#a13--delayed-writes-and-line-item-recovery) · [Tasks](tasks-web-usability-and-ia.md#phase-13--delayed-writes-and-line-item-recovery) · [Phase 12 results](uat-web-usability-and-ia-phase12.md)

**Ready for rollout under the Phase 11 settings client guidance.** A13.1–A13.3
passed locally. AD-10 and OP-12 are closed for the tested workflows.
No production deployment was performed.

## Reproduction

The baseline was the local working tree with Phase 12 complete. Playwright
used local Chromium, synthetic documents, temporary SQLite state, an operator
claim at revision 0 and two admin tabs. Before the changes, both delayed
settings cases lost their warning and the removed-row check found no recovery
entry. These three tests failed as expected before implementation.

## A13.1 · AD-10 · Overview & Settings

The simulated gateway returned a 504 before the application received the PUT.
Two authenticated reads completed before the original request was forwarded
once. Both returned 25. The old UI cleared the warning and subsequently
adopted 87 with **No changes to save**.

The updated UI keeps the warning for each unresolved field, including after
an unrelated save. Refresh and Save Settings compare the intended 25 with
the late 87. Cancel and Escape retain the local value and return focus.
Stay and canceled browser exits preserve work. With no eventual commit,
the admin may keep checking or explicitly discard local edits when leaving.

| Step | Stored page size | New versions | New events |
| --- | ---: | ---: | ---: |
| Timeout and two matching reads | 25 | 0 | 0 |
| Delayed commit | 87 | 1 | 1 |
| Use saved value, or Keep my edit before saving | 87 | 1 | 1 |
| Explicit save of 25 with expected 87 | 25 | 2 | 2 |

In a separate two-tab run at both zoom levels, another admin saved 43 after
the first chose to keep 25. The next comparison exposed 43. Only the three
effective writes (87, 43 and 25) created events and versions. Failed reads,
dismissed close, deliberate discard and expiry were checked independently.

## A13.2 · OP-12 · Human Review

Removing the only row with quantity 2 sent `line_items: []`. Before the
change there were no remaining inputs to copy. Recovery now lists the
local removal and **Table cleared**. Manual copy returned the full entry
without deleted content. Discarding and reloading restored the stored row.

Row identity lives in memory for this editor only. Tracking the last
acknowledged, submitted and current row order keeps duplicate rows and
shifted cells distinct. Tests cover first, middle and last removals, adding
then undoing, a mixed replacement, a blank cell and zero. A pending save
contained a new row with quantity 6. The operator removed it and replaced
the table during the request. Recovery distinguished original, submitted
and current positions. Delivering the held draft once produced revision 1
and the original submitted quantity 6 on reload. A separate case committed
before timeout and then lost the verification read.

Read-only entries preserve tab order, selection and accessible field and
row names. The clipboard stayed untouched until manual copy. The existing
claim, lookup, submission and exit protections still apply. See the
[operator guide](../docs/operator/reviewing-extracted-data.md#worked-correction)
and [admin guide](../docs/admin/accounts-and-settings.md#change-application-settings).

## A13.3 · Visual verification and role journeys

The [local evidence index](../output/playwright/web-usability-ia/phase-13/index.md)
links 28 before and 56 after views plus 48 journey captures, 132 in total.
The two guide excerpts are additional. The generated evidence directory is
ignored by Git.

- Compared steps 07 and 11 with Phases 0, 7, 8, 9, 10, 11 and 12 at
  1366 × 768, 390 × 844 and 1920 × 1080. Compared available Phase 9–12
  zoom views with actual 200% Chromium zoom from 1366 × 768, 683 CSS pixels
  wide with native scrollbars. The Phase 13 before run supplied exact
  timing and row states missing from earlier phases.
- Checked warning text, dialog actions, focused alerts, selected row
  summaries, cleared and reopened tables, mixed edits and save outcomes.
  The table keeps its own scroll region on narrow screens. No measured
  page-wide overflow. Recovery text and the focus outline retain the
  Phase 12 contrast values of 13.35:1 and 7.90:1 against their backgrounds.
- Operator journeys verified invoice and split processing, one failed
  child and one waiting for review, saved 72, completion at 75 and one
  export. The operator was denied access to all eight admin destinations.
- Admin journeys verified catalog keyboard navigation, form and pipeline
  publication, preserved assignments, a separate folder edit, settings,
  accounts and audit history at 100% and 200% zoom.

## Test record

Focused runs overlap the full suite.

| Check | Result |
| --- | --- |
| Initial regression subset | 3 expected failures before changes |
| Delayed updates and prior settings cases | 15 passed |
| Row tracking, delayed commits and unrelated save | 9 passed |
| Browser captures, races, journeys and guide excerpts | 4 before, 4 after, 2 races, 3 journeys and 2 guide tests passed |
| Settings and API | 30 passed |
| Review and API | 92 passed |
| Editors, assets and documentation | 46 passed |
| Full suite | 2,376 passed, 6 skipped, 1 warning in 23 min 42 s |
| Static and documentation checks | Pyright clean, 16 asset graphs validated, 17 documentation tests passed, links in 14 files verified, CSS build and diff checks passed |

Skips covered one real Nano OCR scan, two live LlamaCloud checks and three
filesystem permission checks. The full run also covered 502, 503, 504,
dropped replies, definite rejection, CSRF, completion locks and lookup
exclusion. No automatic retries or duplicate writes were observed.

Two early assertions expected a blank unit price while the fixture initialized
it to 0.00. The revised test explicitly clears that control and keeps a
separate numeric zero. Pyright identified two optional test payloads and
passed after explicit type checks. The CSS build reported outdated
Browserslist data. Pytest reported an anyio deprecation warning.

## Verification commands

Run from the repository root. The bump commands record implementation steps.
The initial regression subset should pass on the updated tree.

```powershell
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_pending_work_visual.py -k "late_settings_commit or removed_row_recovery"
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump human-review reconcile-1
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump admin-dashboard reconcile-1
npm run build:css
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_pending_work_visual.py -k "late_settings_commit or gateway_before_write or settings_write_race or lost_settings_reply or settings_exit"
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_human_review_modules.py test/visual/test_pending_work_visual.py -k "row or late_settings_commit or pending_setting_survives"
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_pending_work_visual.py test/visual/test_schema_review_visual.py test/visual/test_lookup_review_visual.py test/integration/test_review_ui_api.py
.\.venv\Scripts\python.exe -m pytest -v test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api test/integration/test_api_edge_paths.py test/visual/test_admin_governance_visual.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_admin_editor_usability.py test/visual/test_ui_performance_assets.py test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
git diff --check
git status --short
.\.venv\Scripts\python.exe -m pytest -q test/tools/test_documentation_structure.py
```

Local capture helpers below require the ignored evidence directory.
The before command was run against the original Phase 12 working tree.
The repository regression tests do not depend on these helpers.

```powershell
$d = 'output/playwright/web-usability-ia/phase-13'
$env:SIDE='before'; .\.venv\Scripts\python.exe -m pytest -vs --tb=short $d/test_capture.py
$env:SIDE='after'; .\.venv\Scripts\python.exe -m pytest -vs --tb=short $d/test_capture.py
$env:SIDE='after'; .\.venv\Scripts\python.exe -m pytest -vs --tb=short $d/test_race.py -k admin
.\.venv\Scripts\python.exe -m pytest -v --tb=short $d/test_operator.py $d/test_admin.py
$env:SIDE='after'; .\.venv\Scripts\python.exe -m pytest -v --tb=short $d/test_guides.py
.\.venv\Scripts\python.exe $d/sheet.py
.\.venv\Scripts\python.exe $d/links.py
```

## Limits and rollout

No API, database, permissions, workflow or retry changes. A read alone
cannot prove that an earlier request finished. The warning may persist
if a request never arrives. Discarding local edits cannot cancel an
in-flight request. A definitive request outcome would require a separate
server-side design. The existing [Phase 11 settings client guidance](uat-web-usability-and-ia-phase11.md#deployment-considerations)
still applies. Timing was simulated locally. Production gateways, live
providers, other engines and screen reader speech were outside this check.
