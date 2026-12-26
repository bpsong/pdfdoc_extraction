# Phase 9 · Protecting unsaved work

24 December 2026 · [PRD A9](prd-web-usability-and-ia.md#a9--unsaved-work-and-concurrent-interaction-safeguards) · [Checklist](tasks-web-usability-and-ia.md#phase-9--unsaved-work-and-concurrent-interaction-safeguards) · [Local evidence](../output/playwright/web-usability-ia/phase-9/index.md)

The [subsequent release audit](audit-web-usability-and-ia-final.md) found
two open blockers involving lost save replies. The results below describe
the original Phase 9 scenarios.

## Findings and results

The original four failures were reproduced before the application changed. The first eleven regression cases failed on that build. The new tests use disposable SQLite data, synthetic invoices, a temporary server and Chromium. They hold real responses after server acceptance, reject requests before writing and simulate a dropped reply separately. The operator and admin capture journeys use separate logins.

| Finding | Before | Verified outcome |
| --- | --- | --- |
| OP-04 · Release | One pending release accepted 78 over 70 and left Save Draft available. Reclaim returned 70. | Release announces progress. The editor, nested controls and lookup decisions are disabled. Attempts to edit, save, complete or repeat release produced one release and no other review writes. Reclaim showed 70 or the previously saved 71. |
| OP-05 · Save Draft | One draft stored 72. Returning to 70 and reloading raised no warning and opened 72. | Reload and close requested a native warning. Staying retained 70. A second tab read 72 while the first showed 70 as unsaved. A second explicit save reopened at 70 without a warning. |
| AD-04 · Concurrent settings | Both tabs started at page size 25 and timeout 60. B saved 43. Refresh in A kept 87 but still showed 60. Saving A undid B’s edit. | With Refresh, without it and with an older response delivered last, both tabs reopened at 87 and 43. A sent only `ui.page_size`. Two actual saves produced exactly two settings audit events. |
| AD-05 · Leaving settings | Account Passwords silently dropped 87 and returning showed 25. | Stay and Escape kept 87, feedback and keyboard focus. Discard followed the link or signed out once without a second prompt or a settings write. Returning showed 25. |

### Operator recovery

- Stay cancels release. Explicit discard takes effect after confirmed release. A rejected request with the same active claim retains the edits and restores Release focus. An expired claim, a missing lock after a lost reply or unavailable ownership information leaves the local form read-only with instructions to copy edits and reload.
- The form compares the current values with both the acknowledged draft and the submission in flight. Back to Queue, Release and duplicate submission stay blocked during save. A later edit to 73 also survived. Rejection and claim conflicts kept recovery guidance. A rejected save with pending CSV decisions retained the proposed selection and skip through revalidation. A successful draft still saves fields only.
- Existing checks covered nested rows, diff preview, completion feedback, reopening and the queue return. The operator login could neither see nor access admin surfaces.

### Administrator recovery

- Page size 89 versus 93 opened a labelled comparison. Cancel kept the conflict pending. Keep my edit preserved 89 and the separate timeout edit of 47 until a subsequent explicit save. Use saved value accepted 95 without a write. Matching changes to 96 needed no prompt or write.
- Failed freshness checks prevented the PUT. Rejected page size zero retained the field and validation guidance. Reload, history and tab close requested native protection after user interaction. Reversion and successful saves cleared it. Lost authentication redirected to login and logout left the settings API unauthorized.
- A keyboard check caught focus returning to the document when the account menu closed. The controller now reopens the focus-driven menu before restoring Sign out focus. The retained regression covers this path.

**Concurrency limit.** The latest settings read and the partial update are separate requests. A same-field write committed between them can still be overwritten. The check covers changes committed before the read. Server contracts, review locks, validation, role enforcement, publication and manual saving are unchanged.

## Visual comparison

[Phase 0](uat-web-usability-and-ia-phase0.md), [Phase 7](uat-web-usability-and-ia-phase7.md) and [Phase 8](uat-web-usability-and-ia-phase8.md) provide 18 reference views of steps 07 and 11. The [image index](../output/playwright/web-usability-ia/phase-9/index.md) pairs 56 before and 112 after views. The new timing states use Phase 9’s own before run. Files under `output/` are local and ignored by Git.

- Captures cover 1366 × 768, 390 × 844 and 1920 × 1080 with scrollbars enabled. Actual Chromium tab zoom at 200% from 1366 × 768 gave a 683 CSS pixel viewport at device pixel ratio 2. Adjacent JSON measurements showed no document overflow. Contact sheets and targeted full-size views were inspected. Blank PDF pages belong to the synthetic fixture.
- Step 07 retained the review actions, draft status and responsive split/stacked layout. Progress, disabled fields, conflict alerts, recovery, unsaved 70 and saved 70 were inspected separately. Narrow and zoomed views use vertical scrolling to move between the header and fields.
- Step 11 retained the grouped settings and minutes label. The second tab is identified by `11-b-`. The comparison kept the field and both values together, with the choices wrapping on mobile. Rejection feedback remained readable below the inputs. The temporary configuration path was hidden for captures. The normal-width admin before views were recaptured using the pre-change controller in a browser route, with the same failing values as the original run.
- Keyboard checks covered Tab, Shift+Tab, Enter, Escape, initial and restored focus and accessible labels. Progress used a status region and recovery used an alert. Computed contrast ranged from 5.59 to 14.68 for sampled text and measured 7.90 for dialog focus outlines. Browser chrome is outside the screenshots. Playwright recorded and dismissed `beforeunload` events on protected actions. Native dialogs depend on browser support and prior interaction. No screen reader or live deployment was tested.

## Verification commands

Run from the repository root in PowerShell. The local capture scripts use the existing synthetic fixtures. The retained regression file runs independently of the ignored evidence directory.

```powershell
.\.venv\Scripts\python.exe -m pytest -vs --tb=short output/playwright/web-usability-ia/phase-9/test_before.py
.\.venv\Scripts\python.exe -m pytest -vs --tb=short output/playwright/web-usability-ia/phase-9/test_before.py -k 2-admin
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_pending_work_visual.py
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump human-review safeguards-1
.\.venv\Scripts\python.exe -m tools.frontend_release_check bump admin-dashboard safeguards-1
npm run build:css
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_human_review_modules.py test/visual/test_schema_review_visual.py test/visual/test_review_validation_visual.py test/visual/test_lookup_review_visual.py test/visual/test_operator_feedback_visual.py test/integration/test_review_ui_api.py
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_admin_governance_visual.py test/services/test_admin_settings_service.py test/services/test_admin_settings_edge_cases.py test/integration/test_pipeline_dry_run.py::test_admin_summary_and_settings_api
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_document_work_visual.py test/integration/test_new_ui_routes.py test/visual/test_ui_performance_assets.py test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
.\.venv\Scripts\python.exe -m pytest -v test/visual/test_lookup_review_visual.py
.\.venv\Scripts\python.exe -m pytest -v test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m pytest -vs --tb=short output/playwright/web-usability-ia/phase-9/test_masked.py -k 1-admin
.\.venv\Scripts\python.exe -m pytest -vs --tb=short output/playwright/web-usability-ia/phase-9/test_after.py
.\.venv\Scripts\python.exe -m pytest -vs --tb=short output/playwright/web-usability-ia/phase-9/test_contrast.py
.\.venv\Scripts\python.exe -m pytest -vs --tb=short output/playwright/web-usability-ia/phase-9/test_keyboard.py
.\.venv\Scripts\python.exe output/playwright/web-usability-ia/phase-9/sheet.py
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
.\.venv\Scripts\python.exe output/playwright/web-usability-ia/phase-9/links.py
git diff --check
```

- Focused checks covered 12 pending-work cases, 52 review and operator cases, 12 admin cases and 61 shared cases. The guide rerun covered 17 cases already included in the shared group. The lookup test initially expected the old validation summary after a simulated rejection. It now verifies the recovery message and follows Revalidate before checking the findings. Both widths passed on rerun.
- Capture checks passed for both roles at both zoom levels. Dedicated contrast and sign-out keyboard checks passed. A broad field selector was narrowed to avoid matching the conflict dialog. The second tab was explicitly activated and resized to capture the correct viewport.
- The CSS build succeeded with a Browserslist data warning. All 16 release graphs passed. The guide checks caught missing verification wording in two footers. Both were restored and all 17 documentation checks passed.
- The first full run collected the earlier lookup assertions and the next caught the two guide footers. The final full run passed **2,320 tests**, with **6 skipped** and **1 warning**. The skips were one optional real Nano OCR check, two live LlamaCloud checks and three permission tests on Windows. The warning came from AnyIO's use of a deprecated pytest type. No live provider was invoked.
- Pyright reported zero errors, warnings or information messages. Local link, anchor and diff checks passed. Git reported line-ending conversion notices on the existing Windows worktree. No files were staged or committed.
