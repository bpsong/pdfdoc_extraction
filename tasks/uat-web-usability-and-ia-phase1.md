# Phase 1 — Protect unfinished review work

22 December 2026 · [Checklist](tasks-web-usability-and-ia.md) · [Baseline](uat-web-usability-and-ia-phase0.md)

The operator's next decision after changing 70 to 72 is explicit. Stay keeps
72 editable. Discard and leave retains the claim and restores the previous
saved value on return. Save Draft followed by Continue review reopens 72.00.

## Comparison with step 07

[Before images](../output/playwright/web-usability-ia/phase-0/index.md) · [After images](../output/playwright/web-usability-ia/phase-1/index.md)

| Case | Phase 0 | Phase 1 result and evidence |
| --- | --- | --- |
| A1.1 · Edit and preview | Claim information and an unlabelled comparison | 07-review, 07a-edit and 07c-preview show No changes, Unsaved changes and Original / Your change. Reverting a row edit returns to clean. Neither preview nor revalidation acknowledges a save. |
| A1.2 · Exit | 07d-return and 07e-reopened silently lost 72 | 07d-warning starts on Stay. 07d-stay preserves 72 and restores focus to Back to Queue. Tests cover sidebar, explicit navigation, Release, reload dismissal, expiry and read-only history. Only explicit Release returns ownership. |
| A1.3 · Save | Claim persisted while the change disappeared | 07d-saving, 07d-failed and 07e-reopened cover a held request, simulated 503 with editable 72 and a successful retry followed by reopening. A separate delayed real response for 72 preserves the newer unsaved 73. Reverting to 72 restores Draft saved. |
| A1.3 · Lookups | Proposals excluded from draft storage | 07f-lookup and 07f-selection show the field-only save guidance and proposed record 2. The save control describes exclusions. Lookup conflicts, skip and adoption still use existing checks. |
| A1.4 · Blocked completion | 07b-blocked exposed a clipped temporary server error with focus on the page body | 07b-blocked shows “Choose True or False for Approved” with focus on the select after 5.1 seconds. 07b-nested identifies Quantity, Row 1 and minimum 1. 07b-recovery shows the message cleared and focus retained after entering 2. |
| A1.4 · Recovery | No durable fallback on plain forms | Browser tests exercised the supplier format, False versus missing, a simulated unknown error and retry. The fallback received focus. The successful retry sent one completion request and returned to the queue without a leave warning. Integration coverage verified continuation from the next task. |

## Visual checks

Chromium 159.0.8154.6, native scrollbar space, operator account and disposable
SQLite fixtures. The invoice matches the Phase 0 fixture. The extra lookup case
uses the synthetic CSV fixture. The synthetic PDF has an intentionally blank
page with evidence highlights. No provider, operational data or live watcher
was used.

- 13 states at 1366 × 768, 390 × 844 and 1920 × 1080, plus a laptop divider
  capture. The keyboard Right Arrow widened the PDF pane and Left Arrow restored
  it. The PDF and form stack at 390. No document-wide horizontal overflow.
- Narrow screens exposed a clipped Add Row button, a compressed list value,
  and an overlong boolean prompt. These now wrap or fit. The table scrolls
  within a named, focusable region. The browser's prefix-pattern hint now
  agrees with the server for the fixture's valid Acme supplier.
- Calculated contrast for the new status, inline error, focus outline, failed
  save and lookup guidance was 10.76, 8.01, 7.90, 8.71 and 10.22 to 1
  respectively against the sampled light backgrounds. This was a targeted
  keyboard and visual review. Screen readers, other engines and zoom were
  outside this pass.

## Verification commands

From the repository root in PowerShell. The two capture scripts and images
are local to this workspace and ignored by Git. The regression tests under
`test/` run independently of them.

```powershell
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump human-review review-edits-1
npm run build:css
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v test\visual\test_human_review_modules.py test\visual\test_review_validation_visual.py test\visual\test_review_business_validation_visual.py test\visual\test_lookup_review_visual.py test\visual\test_schema_review_visual.py::test_modular_review_editor_saves_reclaims_and_completes_synthetic_item
.\.venv\Scripts\python.exe -m pytest -v test\integration\test_review_ui_api.py test\integration\test_review_pause_resume.py test\integration\test_lookup_review.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_schema_review_visual.py::test_review_field_recovery test/visual/test_schema_review_visual.py::test_review_draft_race_and_expiry test/visual/test_schema_review_visual.py::test_review_exit_choices test/visual/test_review_validation_modules.py test/visual/test_ui_performance_assets.py test/integration/test_new_ui_routes.py test/visual/test_operator_feedback_visual.py::test_review_completion_shows_pending_feedback
.\.venv\Scripts\python.exe -m pytest -q --tb=short test/visual/test_schema_review_visual.py::test_review_exit_choices test/visual/test_schema_review_visual.py::test_review_draft_race_and_expiry test/visual/test_operator_feedback_visual.py::test_review_completion_vocabulary_and_independent_panes
.\.venv\Scripts\python.exe -m pytest -v -s --tb=short output/playwright/web-usability-ia/phase-1/test_capture.py output/playwright/web-usability-ia/phase-1/test_proposal.py
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
git diff --check -- web test docs/operator/reviewing-extracted-data.md
```

The three main pytest runs passed 17, 27 and 65 tests. The three-test
confirmation repeated the exit and save race checks and added the independent
pane check, for **110 distinct repository tests**. Both local capture tests
passed. All 40 PNGs were opened and checked for integrity and dimensions.
Every measured state fit both the page and editor width. The narrow pane
measured 251 / 251 CSS pixels after constraining tooltips, down from 467 / 251
during the first pass. The wide line-item table retains its own scrollbar.

The CSS build succeeded with unchanged vendor output. All 16 feature graphs
passed. Pyright reported zero errors and warnings after correcting the test
dialog callback. Diff whitespace checks passed. Non-blocking warnings concerned
the AnyIO pytest import, outdated Browserslist data and Git line endings.
The full pytest suite was not run for this focused UI phase.

The existing plain-review endpoint sends some schema findings as text.
Only recognized paths are associated with controls. Unrecognized failures
receive generic guidance. The server remains authoritative. No API, persistence,
validation rule, claim duration, lookup contract or workflow behavior changed.
