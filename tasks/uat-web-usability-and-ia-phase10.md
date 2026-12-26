# Phase 10 acceptance review

25 December 2026 · [Requirements](prd-web-usability-and-ia.md#a10--interrupted-saves-keyboard-focus-and-publication) · [Checklist](tasks-web-usability-and-ia.md#phase-10--interrupted-saves-keyboard-focus-and-publication) · [Original findings](audit-web-usability-and-ia-final.md) · [Local evidence](../output/playwright/web-usability-ia/phase-10/index.md)

**Go for GitHub main · 26 December 2026.** A10.1–A10.5 passed.
The four findings that held the release on 24 December are closed.
The scope covers the usability work, tests and separable guide updates.
Pre-existing documentation, media and deployment changes remain local.

## Findings and results

| Criterion | Before the fix | Verified behavior |
| --- | --- | --- |
| A10.1 · OP-06 | Save 72, type 70 and lose the accepted reply. The page said No changes. Reload silently restored 72. | The page checks ownership, expiry, revision and the submitted corrections. It reports stored 72, keeps local 70 and warns on queue navigation, release, reload and close. Explicit Save Draft restores 70 in two writes total. |
| A10.2 · AD-06 | After an accepted 25 to 87 update lost its reply, typing 25 and saving restored 87 without a choice. | Save and Refresh identify Default Page Size, local 25 and saved 87. Escape and Cancel retain the warning. Taking 87 or keeping 25 sends no update. A separate save sends only page size. Both tabs reopen at 25 after two writes and two audit events. |
| A10.3 · OP-07 | Stay and Escape left focus on the body. | Both restore the open menu and visibly focused Sign out. The claim and 79 survive. Discard signs out once without a review write. The authenticated read then returns 401. |
| A10.4 · AD-07 | At double zoom the save notice and scrolling content could hide publication actions. | Details scroll separately. Cancel and Publish version remain visible with the notice present and after it clears. The technical comparison expands without pushing the actions below the viewport. |

A second draft test kept 75. Matching 72 needed one write. Failed reads,
expired or transferred claims and competing revisions retained the correction
and blocked further writes pending reload. A rejected save still allows clean
reversion. No automatic retry was added. In the separate two-tab settings
case the other admin changed timeout from 60 to 43. The local application
name survived and the audit counted the other tab's update separately.

## Visual comparison and journeys

[Local index](../output/playwright/web-usability-ia/phase-10/index.md) includes 48 before views, 76 after views and
48 journey views. Each PNG has adjacent JSON with viewport, scroll width
and focus. The captures use synthetic documents, disposable SQLite and local
providers. No production database or live service was used.

- Compared 1366 × 768, 390 × 844 and 1920 × 1080 with steps 07, 11 and 14
  from Phases 0, 7 and 8. Phase 9 covered 07 and 11. The final audit and
  matched pre-fix runs supply publication and lost-response comparisons.
  Earlier review views lacked the recovery guidance. The new alert leaves
  the amount editable after verification. The settings comparison retains
  Phase 9's layout with wrapped choices on mobile.
- Repeated both roles at actual Chromium 200% tab zoom from 1366 × 768.
  The viewport measured 683 CSS pixels wide with native scrollbars.
  No page-wide horizontal overflow was measured. Narrow review screens
  require vertical scrolling between guidance and the amount. The pre-fix
  zoomed reopen image shows the preview pane. The recorded input value
  and reload event log establish the original failure.
- Checked keyboard order, accessible names, alert and status roles, and
  browser warning events. Sampled contrast ratios were 8.71 for review
  guidance, 14.68 for settings text, 7.90 for Sign out and Cancel focus
  and 7.68 for publication focus. No screen reader or other browser was
  tested. Native prompts were verified by events outside the page image.
- Operator journeys covered ordinary and split uploads, one failed child,
  reopening 72, completing at 75 and verifying one export per reviewed
  document. After switching roles, all eight admin links returned 403
  for the operator.
- Admin journeys covered catalog, validation, reuse, independent form
  and pipeline publication, intake, settings, accounts and audit. Form v2
  left existing references on v1. Only the explicitly published pipeline
  adopted v2. Existing assignments survived publication. A separate
  folder edit changed future intake only.
- The focused geometry test uses a reduced CSS viewport and replays the
  production save toast. The end-to-end journey uses a real draft save.
  Settings keep the existing read-before-write contract. A simultaneous
  write between the read and update remains possible.

## Verification commands

Run from the repository root. The before run and version bumps document
the original sequence. Capture scripts and raw evidence are local and
ignored by Git. The regression tests under `test/` are self-contained.

```powershell
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_admin_editor_usability.py::test_publication_actions_at_zoom test/visual/test_pending_work_visual.py -k "lost or signout or actions_at_zoom"
$env:SIDE='before'; .\.venv\Scripts\python.exe -m pytest -vs --tb=short output/playwright/web-usability-ia/phase-10/test_states.py
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump human-review recovery-1
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump admin-dashboard recovery-1
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump pipeline-config recovery-1
npm run build:css
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_pending_work_visual.py test/visual/test_schema_review_visual.py test/visual/test_lookup_review_visual.py test/integration/test_review_ui_api.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_admin_governance_visual.py test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_admin_editor_usability.py test/visual/test_pipeline_metadata_visual.py test/integration/test_new_ui_routes.py test/visual/test_ui_performance_assets.py test/tools/test_documentation_structure.py
$env:SIDE='after'; .\.venv\Scripts\python.exe -m pytest -vs --tb=short output/playwright/web-usability-ia/phase-10/test_states.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short output/playwright/web-usability-ia/phase-10/test_operator.py output/playwright/web-usability-ia/phase-10/test_admin.py
.\.venv\Scripts\python.exe -m pytest -vs --tb=short output/playwright/web-usability-ia/phase-10/test_zoom.py
.\.venv\Scripts\python.exe output/playwright/web-usability-ia/phase-10/sheet.py
.\.venv\Scripts\python.exe output/playwright/web-usability-ia/phase-10/links.py
.\.venv\Scripts\python.exe -m pytest -v test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe output/playwright/web-usability-ia/phase-10/candidate.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short output/playwright/web-usability-ia/phase-10/candidate/test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
git diff --check
git status --short
```

## Results

The initial regression selection had 11 failures and one existing pass.
The settings tests exposed an Escape dismissal that could be treated as a
choice. Only explicit selections now resolve the comparison. The publication
test runs before the shared draft is replaced by a later publication.

- Focused groups passed with 53 review and API cases, 12 settings cases
  and 85 editor, route, asset and documentation cases. Four pre-fix and
  four post-fix capture runs, three journey tests and one keyboard and
  geometry test at actual 200% zoom passed. Both action bottoms stayed
  below 354 CSS pixels in a 384-pixel-high viewport.
- The full run on 25 December had 2,330 passes, six skips and one failure.
  The documentation check reached the link to this report before the file
  existed. All 17 documentation tests passed after creation and again on
  26 December. Only affected checks were rerun. The six skips covered one
  local OCR case, two live LlamaCloud cases and three permission cases.
  AnyIO emitted a pytest deprecation warning.
- The isolated publication copy also passed all 17 documentation tests.
  It uses the unchanged local historical archive because Git export can
  alter line endings and invalidate its byte-level snapshot checks.
- CSS rebuilt with a Browserslist data warning. All 16 frontend release
  graphs passed. Pyright reported zero errors, warnings or information
  messages. Local links, anchors and the Git whitespace check passed.
