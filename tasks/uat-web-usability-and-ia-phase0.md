# Phase 0 — DocFlow usability baseline

22 December 2026 · HEAD `53f06e3` · [Delivery checklist](tasks-web-usability-and-ia.md)

## Inventory

At entry, Git listed 26 modified documentation and config-check reference files
and 12 untracked entries including both planning documents, admin guide assets,
history and earlier review evidence. The exact starting list is in
`output/playwright/web-usability-ia/phase-0/status-before.txt`. No application
source or test edits were present.

Both accounts land on `/app/upload` from `/login`. The active sidebar link uses
visual styling. Batch, split and extraction pages select Upload & Process,
including when reached from Reports. Review details select Review Queue.
Admin pages select their matching destination. The numbers below refer to
the original walkthrough and the checklist's phase mapping.

| Current destination | URL | Access | Actions and audit cases |
| --- | --- | --- | --- |
| Upload & Process | `/app/upload` | Both | 01–02 sign in, choose version, upload. 04–05 follow batch and split. 09 inspect extraction and clear alerts. 10 admin landing |
| Review Queue | `/app/review` | Both | 06–07 filter, claim, split, preview, save, release, complete and inspect history |
| Failures | `/app/failures` | Both | 08 inspect failure, segment and PDF |
| Reports | `/app/reports` | Both | 03 open batch, inspect history, refresh |
| Overview | `/app/admin` | Admin | 11 inspect health and save settings |
| Users | `/app/admin/users` | Admin | 18 change either account password |
| Pipeline | `/app/admin/pipeline` | Admin | 12, 14 edit, compare, validate, publish, archive and clean up |
| Watch folders | `/app/admin/watch-folders` | Admin | 15 assign version, inspect health and control intake |
| Review Forms | `/app/schemas` | Admin | 13 edit, reuse, preview and publish forms |
| Task Catalog | `/app/admin/tasks` | Admin | 16 search, inspect and open editor |
| Validation | `/app/settings/validation` | Admin | 17 check configuration, global pipeline, forms and pasted YAML |
| Audit Log | `/app/admin/audit` | Admin | 19 filter and inspect events |

## Reproduction

Run from the repository root. The local capture test uses the existing
`visual_app` and `shared` pytest fixtures with a temporary SQLite database,
local PDFs, a loopback FastAPI server and isolated Chromium contexts. No
production settings, running watcher or provider are needed. The fixture
creates two enabled folder assignments, including Consumer-A, and two
watch_binding.created events. Consumer-A and Consumer-B reference Shared
v1. A's revision 3 adds one table with four columns. Its server check passes
while the empty global pipeline fails. The review, mixed batch and historical
completion are separate records.

The baseline uses Chromium 159.0.8154.6 with native scrollbar space.
Screens 01–09 cover login and operator work. Screens 10–19 use admin.
Keep role and scenario fixed when comparing future builds. The three widths
share one temporary database. The laptop run claims invoice.pdf and later
runs continue that same claim. A fresh run creates a new database.

```powershell
.\.venv\Scripts\python.exe -m pytest -v -s --tb=short output\playwright\web-usability-ia\phase-0\test_phase0.py
```

The test and its output are local, Git-ignored artifacts. Preserve the original
before folder before repeating the command. For a fresh checkout use the
fixtures and steps in this record and the phase checklist. The test asserts
current behavior, including known defects. A changed result needs inspection.
Gray masks cover local paths and technical payloads. No real PDF or credential
is part of the screenshots.

## Results and ownership

[Open the local screenshot index](../output/playwright/web-usability-ia/phase-0/index.md).
Each row links to an initial viewport or a named interaction state in
`before/{1366,390,1920}/`. Each directory includes `metrics.json`.
A0 passed for baseline coverage. The failures below remain open for the
indicated phases. Phase 7 repeats both journeys together.

| Step | Observed before-state | Acceptance target and test owner |
| --- | --- | --- |
| 01 | Sign In defaults to admin. Operator lands on Upload & Process with four links. | P4 make account choice clear and retain the landing and access rules. |
| 02 | Three versioned choices are legible. Staging one invoice enables Start below the laptop viewport. | P4 keep selection, count and action easy to find together. |
| 03 | Reports leads with aggregates. Some captions clip and the second filename barely enters the laptop viewport. Opening a batch selects Upload. | P4 make batch history and the return path explicit and let captions wrap. |
| 04 | At 79%, the review link works. A failed child shows 100% and another awaits review at 38%. Row actions require scrolling. | P2 distinguish progress from outcome and label the global alert action. P4 retain batch context. |
| 05 | Green Success and one successful child appear while the nonfailed child needs review. Download All is disabled. | P2 identify split versus child status and explain download availability. P4 clarify return navigation. |
| 06 | Claim works. Searching missing.pdf zeros the counters and shows No review items. Narrow actions are offscreen. | P4 distinguish filtered emptiness and keep the action reachable beside the filename. |
| 07 | With Approved blank, submission shows a transient schema error and focus returns to the body. Preview 70 → 72, then Back to Queue. Search clears, the claim remains and Continue shows 70.00 without warning. | P1 identify the blocking field, distinguish preview from saved work and protect unsaved edits. P4 cover queue context. |
| 08 | The alert distinguishes original and child, but the task key is technical and narrow content overlaps. | P2 explain the failure and recovery with readable file and segment context. |
| 09 | Historical Completed still shows two Pending labels and a global clear action. A separate reviewed result correctly shows 70 → 75, Corrected and Reviewed. | P2 avoid misleading fallbacks, explain alert scope and preserve comparison. P4 expose the batch return path. |
| 10 | Admin lands on the same upload screen with all twelve links. Group headings are faint. Current destination is styled visually. | P4 distinguish document work, setup and checks and expose current location programmatically. |
| 11 | Save is at the top while Non-secret Settings starts at y=766 on laptop, earlier than the original 829 but still below usable view. | P6 expose settings near the heading and place Save with its fields. |
| 12 | Maintenance actions precede the selected task. Step 2 identifies Shared v1 and lists five technical path differences. | P5 prioritize editing and explain one added table with four columns. |
| 13 | Search schemas uses different terminology. Opening the linked form shows both consumers. A local addition shows Unsaved. Undo and Return restore the correct pipeline context. | P5 use consistent form labels and preserve usage, dirty state and return behavior. |
| 14 | Consumer-A revision 3 passes validation. Publication confirmation lists five advisory differences despite zero blockers. | P5 separate advisory changes from blockers and preserve confirmation. |
| 15 | Two assignments show Enabled despite stale or absent activity. Short status words wrap awkwardly. | P5 distinguish intake state, version and recent activity without breaking words. |
| 16 | Search for manual, focus the status filter and press Tab. Focus moves to BODY on desktop and SECTION on narrow, skipping selection. Clicking works. Add in Pipeline opens a generic editor link. | P3 provide keyboard selection, visible focus and accurate navigation wording. |
| 17 | Configuration and global checks show pipeline draft blocked. The global fallback lacks an extraction source while the named draft in 14 passes. | P3 name each checked source and keep findings and remedies in view. |
| 18 | Two separate password cards identify accounts. Users implies broader management and the actions omit session consequences. | P6 name each target and explain verification and sign-out effects before submission. |
| 19 | Two watch_binding.created events show the same admin target. Details require horizontal scrolling on laptop. | P6 distinguish affected objects where data permits and keep details reachable. |

## Layout measurements

CSS pixels at initial scroll position. Width pairs give content / available
space. The last two rows measure local containers independently of the page.

| Measurement | 1366 × 768 | 390 × 844 | 1920 × 1080 |
| --- | ---: | ---: | ---: |
| Enabled Start top | 957 | 1369 | 933 |
| Second batch filename top, rounded | 764 | 1534 | 764 |
| Settings heading top, rounded | 766 | 1245 | 750 |
| Reports page | 1370 / 1351 | 836 / 375 | Fits |
| Validation configuration page | 1425 / 1351 | 515 / 375 | Fits |
| Validation global page | 1446 / 1351 | 527 / 375 | Fits |
| Failures page | Fits | 499 / 375 | Fits |
| Overview page | Fits | 484 / 375 | Fits |
| Users page | Fits | 381 / 375 | Fits |
| Audit page | Fits | 483 / 375 | Fits |
| Queue table | 1092 / 1092 | 832 / 249 | 1646 / 1646 |
| Audit table | 768 / 707 | 768 / 381 | 1086 / 1086 |

Other captured pages had no document-width overflow. This alone does
not rule out local clipping, as the queue demonstrates.

## Verification record

```powershell
git status --short
.\.venv\Scripts\python.exe -m pytest -v test\visual\test_schema_review_visual.py::test_operator_visual_login_hides_and_blocks_admin_surfaces test\visual\test_admin_editor_usability.py::test_linked_form_and_usage test\visual\test_manual_split_ui.py
```

- Three focused tests passed in 28.60 s. The local capture command under
  Reproduction passed one test in 122.86 s after fixing a masking selector
  in the local harness. Both runs reported an AnyIO pytest deprecation warning.
- Operator requests to all eight admin destinations returned 403. Admin
  could open each. Disposable server startup, browser closure and server
  teardown completed without errors.
- Reviewed all 115 captures across 38 states per size and one extra narrow
  review field view. Pillow verified PNG integrity and viewport dimensions.
  The blank synthetic PDF page is intentional. Masks prevent assessment of
  exact private path wrapping and raw payload formatting.
- No upload processing, publication, alert clearing or password changes
  were attempted in the walkthrough. The confirmation was dismissed.
  Chromium observations cover selected keyboard paths. Screen reader,
  zoom and formal contrast checks remain unverified. No after-images exist.
  Full pytest, Pyright and CSS build were skipped for documentation-only work.
