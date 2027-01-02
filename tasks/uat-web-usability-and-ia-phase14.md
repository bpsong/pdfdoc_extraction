# Phase 14 acceptance review · 27 December 2026

[Requirements](prd-web-usability-and-ia.md#a14--numeric-input-integrity-and-validation-consistency) · [Checklist](tasks-web-usability-and-ia.md#phase-14--numeric-input-integrity-and-validation-consistency) · [Phase 13 results](uat-web-usability-and-ia-phase13.md)

**Ready for rollout under the Phase 11 settings client guidance.**
A14.1–A14.3 passed locally. OP-13 and AD-11 are closed for the tested
workflows. The production hold for OP-13 is lifted.

## A14.1 · OP-13 · Human Review

In the Phase 13 working tree, entering 2.5 over quantity 2 showed **No
changes**. Entering 3.5 submitted 3 on both Save Draft and Complete
Review. The browser interpreted 2e1 as 2. These were separate tests
on synthetic invoices with an operator claim at revision 0.

The editor now checks the complete input before sending a correction.
Invalid quantities remain visible, with the row number and an instruction
to enter a whole number. Save Draft, Complete Review, Preview Diff and
business revalidation focus the affected field. Checks verified no invalid
requests, the original claim and revision, and the canceled browser exit.
Reverting to 2 cleared the error. A separate Approved change remained dirty.
The draft reopened at 20 for 2e1. A corrected quantity of 3 and decimal
unit price of 4.75 survived completion and reopening.

A second test typed 4.5 in row 2 while a save of 4 was pending. The
field retained focus. Removing row 1 moved the error to row 1 with the
correct label. After an uncertain release the keyboard recovery entry
selected exactly 4.5. The [operator guide](../docs/operator/reviewing-extracted-data.md#enter-the-right-kind-of-value)
explains what to do if a document contains a legitimate fraction.

## A14.2 · AD-11 · Overview & Settings

Before the change, 87.5 and 87.9 both stored 87. A timeout of 12.9
stored 12. The browser reported success in all three cases.

| Updated browser action | Page size | Timeout | New versions | New events |
| --- | ---: | ---: | ---: | ---: |
| Initial read | 25 | 60 | 0 | 0 |
| Try 87.5 and 87.9 | 25 | 60 | 0 | 0 |
| Try 87 alongside 12.9 | 25 | 60 | 0 | 0 |
| Correct and save both | 87 | 12 | 1 | 1 |

Both controls retain rejected edits. Tests also covered blank, zero and
negative values, Refresh, canceled exit, correction, an unchanged save
and reload. Invalid values caused no PUT. Direct fractional requests
returned HTTP 400 and named the invalid key. Service tests verified
unchanged settings, versions and audit records for rejected mixed patches.
The existing positive-integer rule applies to updates without changing
other consumers of the shared configuration reader. See the
[settings guide](../docs/admin/accounts-and-settings.md#change-application-settings)
and [API contract](../docs/reference/api-contracts.md#admin-settings-updates).

## A14.3 · Visual checks and role journeys

The [local evidence index](../output/playwright/web-usability-ia/phase-14/index.md)
contains 40 before views, 64 after views and 48 journey views. It is
generated under ignored output. Compare steps 07 and 11 across Phases
0, 7, 8, 9, 10, 11, 12 and 13 at 1366 × 768, 390 × 844 and 1920 × 1080.
Available Phase 9–13 zoom views provide additional comparisons at 200%
Chromium tab zoom from 1366 × 768 with native scrollbars. The effective
viewport width was 683 CSS pixels. Phase 14 supplied the matched numeric
cases absent from earlier phases.

The first mobile pass showed a temporary success notification over part
of the quantity warning. The claim now uses the live announcement region
and existing visible claim summary. Rechecking immediately after claim
showed the complete warning. The admin outline now matches the review
outline. Both use associated field descriptions and persistent text.
The line-item table scrolls locally. No measured page-wide overflow.

Operator journeys covered upload, split, a failed child alongside a review,
draft reopening at 72, completion at 75 and a single export per reviewed
document. Admin journeys covered keyboard catalog navigation, validation,
form and pipeline publication, unchanged assignments until a separate
folder edit, settings, accounts and history. The operator received 403
at each of the eight admin destinations.

## Test record

Focused groups overlap the full suite.

| Check | Outcome |
| --- | --- |
| Original failures | 5 failed before changes, all 5 passed after |
| Numeric browser cases including business validation | 4 passed |
| Settings and API | 32 passed |
| Editor, asset and documentation group | 46 passed |
| Capture cases | 4 before and 4 after passed, 4 passed again after visual corrections |
| Journeys | 3 passed at 100% and 200% |
| Review and API | 103 passed |
| Full suite | 2,382 passed, 6 skipped, 1 warning in 24 min 27 s |
| Static checks | Pyright clean, 16 asset graphs validated, 17 documentation tests passed, local links in 14 files and diff checks passed |
| CSS build | Passed with an outdated Browserslist notice |

Skips covered one real Nano OCR scan, two live LlamaCloud tests and
three filesystem permission checks. The warning concerned the AnyIO pytest
plugin's deprecated CallSpec2 import. The full run started before the final
focus and claim presentation adjustments. Focused browser tests, captures
and both journeys passed again with the final changes.

## Verification commands

Run from the repository root. The two bump commands record the release
steps taken during implementation. The first subset ran before and after
the change.

```powershell
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_pending_work_visual.py test/services/test_admin_settings_service.py test/integration/test_pipeline_dry_run.py -k "integer_review or integer_settings or admin_summary_and_settings_api"
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump human-review numeric-1
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump admin-dashboard numeric-1
npm run build:css
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_pending_work_visual.py test/visual/test_review_validation_visual.py -k integer
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_pending_work_visual.py test/visual/test_schema_review_visual.py test/visual/test_lookup_review_visual.py test/integration/test_review_ui_api.py test/visual/test_review_validation_visual.py
.\.venv\Scripts\python.exe -m pytest -v test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api test/integration/test_api_edge_paths.py test/visual/test_admin_governance_visual.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_admin_editor_usability.py test/visual/test_ui_performance_assets.py test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
git diff --check
git status --short
.\.venv\Scripts\python.exe -m pytest -q test/tools/test_documentation_structure.py
```

Local captures used ignored helpers adapted from Phase 13. The before
command ran on the original working tree. The committed test suite does
not depend on these helpers.

```powershell
$d = 'output/playwright/web-usability-ia/phase-14'
$env:SIDE='before'; .\.venv\Scripts\python.exe -m pytest -vs --tb=short $d/test_capture.py
$env:SIDE='after'; .\.venv\Scripts\python.exe -m pytest -vs --tb=short $d/test_capture.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short $d/test_operator.py $d/test_admin.py
.\.venv\Scripts\python.exe $d/sheet.py
.\.venv\Scripts\python.exe $d/links.py
```

## Limits and rollout

The checks used local Chromium, temporary SQLite databases, generated
documents and offline providers. They establish keyboard focus, accessible
descriptions and live-region behavior in the browser. Screen reader speech,
other browser engines, production gateways and live providers were outside
this run. Existing [Phase 11 settings client guidance](uat-web-usability-and-ia-phase11.md#deployment-considerations)
and [Phase 13 delayed request limits](uat-web-usability-and-ia-phase13.md#limits-and-rollout)
still apply. No deployment was performed.
