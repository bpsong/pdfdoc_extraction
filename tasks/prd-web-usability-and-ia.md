# PRD — DocFlow web usability and information architecture

| Item | Decision |
| --- | --- |
| Status | Phases 0–22 complete · [Phase 22 verification](uat-web-usability-and-ia-phase22.md) · Local regression sign-off passed |
| Regression review · 2 January 2027 | [All five findings closed](#a22--regression-hardening) · [Timeout client guidance](../docs/reference/api-contracts.md#shared-timeout-in-review-gate-rules) |
| Post-Phase 20 review | [All seven findings](#a21--manual-split-recovery-and-information-accuracy) closed · OP-23 and OP-24 passed for both roles |
| Latest review | [Phase 17 verification](uat-web-usability-and-ia-phase17.md) · [Phase 16 verification](uat-web-usability-and-ia-phase16.md) · [Phase 15 verification](uat-web-usability-and-ia-phase15.md) · [Phase 15 checklist](tasks-web-usability-and-ia.md#phase-15--numeric-editing-continuity-and-display-integrity) · [Phase 14 results](uat-web-usability-and-ia-phase14.md) · [Phase 14 checklist](tasks-web-usability-and-ia.md#phase-14--numeric-input-integrity-and-validation-consistency) · [Phase 13 results](uat-web-usability-and-ia-phase13.md) · [Phase 13 checklist](tasks-web-usability-and-ia.md#phase-13--delayed-writes-and-line-item-recovery) · [Phase 12 results](uat-web-usability-and-ia-phase12.md) · [Phase 11 client rollout notes](uat-web-usability-and-ia-phase11.md) |
| Final review | [Independent audit and release criteria](audit-web-usability-and-ia-final.md) following [Phase 9 verification](uat-web-usability-and-ia-phase9.md) |
| Product | Production DocFlow AI web application |
| Users | Operator and administrator |
| Evidence | 21 December usability audit, 19 walkthrough steps and 41 screenshots |
| Follow-up | [Phase 7 verification](uat-web-usability-and-ia-phase7.md) and subsequent review of operator and admin edge cases |
| Delivery | [Phased implementation and verification checklist](tasks-web-usability-and-ia.md) |

## Problem Statement

An operator changed an invoice amount from 70 to 72, previewed the difference
and returned to the queue. **Continue review** reopened the claim with 70.
The screen gave no warning that leaving would discard the edit. In another
batch a failed child showed 100% progress, and the only child still awaiting
review counted as successful.

An administrator validated a named pipeline successfully. **Check pipeline
draft** in Validation Center then reported a missing extraction task. It had
checked a different configuration. The label concealed which one, and the
result ran off the right edge of a laptop screen.

These incidents share a usability problem. People cannot always tell what is
saved, what a status describes, or which records an action affects. Finding a
previous batch, an application setting or an audit target also requires knowing
how the application is organized.

### Follow-up findings

The Phase 7 journeys passed for the scenarios tested. The follow-up reproduced
an outdated review comparison, a failed-save warning after reverting, and
conflicting failure counts for an all-failed split. Admins could lose edits
on Refresh, see findings for earlier YAML and receive retry guidance for a
syntax error. Phase 8 addressed those cases and three naming inconsistencies.

The final review exposed four additional cases in steps 07 and 11. An
operator could type a correction while Release was pending or lose a
reversion on reload while Save Draft was pending. In two admin tabs, saving
page size after Refresh restored an older review lock timeout. Navigating
away from settings also discarded local edits without warning.

After Phase 19, releasing a manual split silently discarded a new boundary
while keeping the saved draft. Both accounts could see queue controls for
different queries together and lose keyboard focus on report refresh.
Admins could skip folder activity, see zero events when the overview failed
or see an older response replace the latest activity after a settings save.

The post-Phase 20 review found that a lost reply could make an unsaved
split plan look saved or a final decision look editable. A failed read
could leave reports showing zero failures or settings showing an old
timeout as current. Admins also encountered indistinguishable folder
batches and an empty last page. Operators were told to retry a folder
report their account cannot access. Both standard journeys still passed.

The 2 January review compared `81e56fd` with `5327887`. A delayed successful
split save could hide a later final decision. A stale review-gate update
could now overwrite the saved timeout in SQLite as well as YAML. A refreshed
report could retain a previous folder name. Two problems also occurred on
the parent commit. A lost Human Review completion reply invited further
edits, and closing Task history could take focus away from a batch link.
The servers rejected the conflicting review submissions in these tests.

## Solution

Put the decision, its scope and the next action together. Use the explicit
save state in Review Forms and the original/final comparison in Extraction
Results as patterns. Preserve the two account types and all twelve destinations.

### Proposed navigation

| Group | Destinations in display order | Access |
| --- | --- | --- |
| Document work | Upload & Process, Review Queue, Batches & Reports, Failures | Both accounts |
| Administration | Overview & Settings, Account Passwords | Admin |
| Workflow configuration | Pipelines, Review Forms, Watch Folders, Task Catalog | Admin |
| Checks and history | Configuration Checks, Admin Audit Log | Admin |

Both accounts still land on Upload & Process. **Batches & Reports** is the
existing Reports page. **Overview & Settings** contains the existing settings.
Use these names in the sidebar, headings, links and guides. Specific detail
pages retain their own titles and show their relationship to the parent area.
Review history, batch history and administrative changes remain distinct.

## User Stories

1. As an operator, I want to know whether a correction is saved so I can safely leave a claimed review.
2. As a reviewer, I want a blocked completion to identify the exact field or row and the correction required so I can finish using the keyboard.
3. As a reviewer, I want to distinguish a saved correction from a proposed lookup decision so I know what I must re-enter.
4. As an operator, I want to see which documents failed or need attention before reading the pipeline diagram.
5. As an operator, I want to distinguish a successful split from completed child processing so I check every outstanding child.
6. As an operator, I want to connect a failed segment to its original PDF and current batch state before resubmitting.
7. As a user, I want to know who will lose a notification when I clear it and whether the failure record will remain.
8. As an administrator, I want every check to identify its target so I know which configuration needs attention.
9. As a keyboard user, I want to select a catalog result and inspect its purpose without a mouse.
10. As a user, I want clear account choices and a recognizable current destination even when navigation is collapsed.
11. As an operator, I want to verify my pipeline version, file limits and selection before starting a batch.
12. As an operator, I want to find a previous submission by filename and return from its results to the correct batch.
13. As an operator, I want to distinguish an empty queue from a filtered list and understand whose account holds a claim.
14. As an administrator, I want routine editing controls near the selected step and maintenance actions clearly separated.
15. As an administrator, I want to see which table and columns a form lacks and which version the gate will use.
16. As an administrator, I want to preview and publish a shared form while keeping other pipelines on their assigned versions.
17. As an administrator, I want to distinguish an enabled folder from one that has recently been scanned.
18. As an administrator, I want to locate settings, understand their units and see which account a password change signs out.
19. As an administrator, I want to distinguish similar events by their affected resource without first reading raw JSON.
20. As a user on a laptop or a narrow screen, I want essential labels, actions and keyboard focus to remain visible.
21. As an operator, I want previews and save feedback to describe my current edits, even after a slow or unsuccessful request.
22. As an administrator, I want to refresh the overview without silently losing my settings edits.
23. As an administrator, I want to know whether findings still apply to my input and whether to correct it or retry a check.
24. As an operator, I want to know when release is in progress and whether I can still edit the review.
25. As an operator, I want my latest correction protected while a previous value is being saved, even if I undo that value.
26. As an administrator, I want to save my changes without overwriting updates made in another tab and resolve conflicting values deliberately.
27. As an administrator, I want to stay and finish editing or explicitly discard unsaved settings before leaving.
28. As an operator, I want to finish typing a correction when a previous save returns, without losing a keystroke or my place.
29. As an administrator, I want to compare competing edits even when another tab saves after my last check.
30. As an operator, I want to select and copy my corrections using the keyboard when the app cannot verify my claim or draft.
31. As an operator, I want to know which correction was stored when a gateway times out, even if I returned to the original value.
32. As an administrator, I want Refresh and Save Settings to preserve my intended change until I can compare it with the result of a timed-out save.
33. As a keyboard user, I want to copy the corrections still on screen when the application cannot confirm a release.
34. As an administrator, I want to preserve my intended setting if a timed-out update finishes after I check the saved value.
35. As an operator, I want to identify and copy which rows I added or removed before reloading an unverified review.
36. As an operator, I want to correct an invalid quantity before it changes the reviewed document.
37. As an administrator, I want to know which setting requires a positive whole number and keep my other edits while correcting it.
38. As an operator, I want switching Source to preserve my entry and the saved price to match the price I approved.
39. As an administrator, I want comparisons to distinguish unfinished entries from empty fields.
40. As an operator, I want to see which list values I changed before I save or complete a review, even when the list length stays the same.
41. As an operator or administrator, I want to know when a whole number is too large to enter accurately and how to correct it without losing other edits.
42. As an administrator, I want to know which timeout is active, when a saved change takes effect and whether operators can still claim reviews.
43. As a queue user, I want the configured page size on a fresh visit and my chosen size when returning from a review.
44. As a keyboard user, I want to keep my place when adding or removing review items and verify the remaining values before saving.
45. As an administrator, I want changing the queue page size to leave the review timeout untouched.
46. As an administrator, I want to correct an invalid legacy timeout without losing other edits or mistaking a rounded number for the stored value.
47. As an administrator, I want Refresh in an open tab to tell me whether a service restart applied my change.
48. As an operator, I want to verify which invoice lines remain when their quantities and prices match.
49. As a keyboard user of either account, I want to know which queue results loaded and continue from that page.
50. As an operator, I want to verify the remaining and replacement lines even when the row count, quantity and price stay the same.
51. As a queue user, I want to recover a failed page without skipping documents.
52. As an administrator, I want to see the latest saved timeout and my unsaved entry after I cancel a conflict dialog.
53. As a keyboard user, I want Retry to keep my place and announce which queue results loaded.
54. As an administrator, I want to know when settings failed to load and how to try again.
55. As a reviewer, I want to decide whether to discard unsaved split boundaries before handing over a claim.
56. As a queue user, I want to know which filters and page failed so I can resume at the first matching document.
57. As an administrator, I want to distinguish an unavailable overview from a genuine zero count while keeping access to settings.
58. As an administrator, I want the latest overview to stay visible when an earlier refresh finishes late.
59. As an administrator, I want to recover a failed folder activity page without overlooking batches or configuration changes.
60. As a keyboard user, I want report refresh to preserve my place so I can continue working.
61. As a reviewer, I want to compare my current boundaries with the verified draft after a lost save reply so I can hand over the intended plan.
62. As a reviewer, I want to know whether a split decision became final before I edit or submit it again.
63. As a user, I want to distinguish missing reports from a genuine count of zero.
64. As an administrator, I want to know when a displayed setting was last confirmed so I can judge whether restart guidance is current.
65. As an administrator, I want to identify the folder and the exact batch even when several batches finish in the same second.
66. As an administrator, I want to recognize the last page of folder activity without losing the entries I was inspecting.
67. As an operator, I want a route back to my reports when a folder link requires administrator access.
68. As a reviewer, I want a late draft reply to respect a decision made in another tab and show the accepted split plan.
69. As an administrator, I want changes to review rules to preserve a colleague's saved timeout unless I explicitly compare and change it.
70. As an administrator, I want Refresh to identify the current folder for the batches I am viewing.
71. As a reviewer, I want to check whether my corrections were accepted after a connection failure without submitting them twice.
72. As a keyboard user, I want Enter to open the filename I chose immediately after closing Task history.

## Acceptance criteria

The numbered groups below map directly to the [delivery phases](tasks-web-usability-and-ia.md).
Each phase includes its own visual checks. A screenshot alone cannot prove
persistence, permissions or action scope.

### A0 — Reproducible baseline

A disposable installation reproduces the audit cases for both roles or records
which have already changed. Each finding has a before-state, expected outcome
and test owner by phase. No test depends on private runtime data or an external
provider. The [operator guide](../docs/operator/README.md) and
[admin guide](../docs/admin/README.md) define the roles.

### A1 — Protect unfinished review work

- **A1.1** A claimed review distinguishes claim ownership, unsaved field changes,
  saving, saved draft and failed save. Previewing changes or revalidating never
  marks an edit saved. Reverting the edit restores the prior state. The comparison
  labels **Original** and **Your change** identify the two values.
- **A1.2** Leaving through Back to Queue, navigation or Release with unsaved work
  gives a clear choice to stay or discard before the action takes effect.
  Staying preserves the values and focus. Discarding follows the original action.
  Browser reload or close requests the standard browser warning where supported.
  A successful save or completion causes no spurious prompt.
- **A1.3** After saving 72, reopening shows 72. A failed save preserves the edit
  and an earlier response cannot mark a newer edit saved. Explain before saving
  that lookup selections, skip reasons and file adoption proposals are excluded
  from draft storage. Never imply that a claim saves corrections.
- **A1.4** A missing Approved value blocks completion and leaves a persistent
  message such as **Choose True or False for Approved**. Focus moves to the
  affected control or a linked summary. Nested errors identify the row and field.
  Unknown errors have a readable fallback. No raw validation list appears.
  Existing business checks, lookup conflict guidance and single completion remain intact.

### A2 — Make outcomes and alert scope unambiguous

- **A2.1** A mixed batch identifies failed and review-required documents before
  the stage diagram. Percentages retain their current values. A failed document
  at 100% still reads **Failed** and offers failure details. A completed historical
  document without step records says **No current step** and **No step history
  available**. Genuine pending and queued continuation states stay distinct.
- **A2.2** A split parent with one failed child and one waiting for review says
  **Split succeeded**, **1 child without a recorded failure** and **1 failed child**.
  The waiting row still says **Review required**. Identify the destination child
  or pages on a parent extraction link. Explain unavailable downloads. Preserve
  no-split, waiting, single-page and empty cases.
- **A2.3** Match original and failed segment names and page range across the
  batch and failure detail when available. Lead with the human task name and
  current-status guidance before suggesting resubmission. Keep technical evidence
  available. Extraction Results still separates extracted and final values,
  confidence, reviewed state and corrected state.
- **A2.4** Place the existing global clear action with the failure indicator on
  its current surface. Before activation it says **Clear failure alerts for
  everyone** and explains that records remain. Clearing changes the shared
  indicator only. It cannot retry work or erase a failure.

### A3 — Identify validation targets and make tasks keyboard accessible

- **A3.1** Each result names its actual source. Distinguish active configuration,
  pasted YAML, review form checks, a saved global pipeline draft and the active
  global pipeline fallback. **Check global pipeline configuration** explains
  where to validate a named pipeline. The editor identifies the template and
  revision. A global error cannot be mistaken for an editor publication block.
- **A3.2** Keep the full result, counts and first finding together. Long paths
  wrap without obscuring counts. At laptop width the status and first finding
  are readable without horizontal page scrolling. Preserve redaction.
- **A3.3** Search and filters have accessible names. A keyboard user can search
  for Manual Split, tab to the result, activate it with Enter or Space and reach
  its details. Lead with purpose. **Open pipeline editor** explains that the
  administrator must choose the task under Add task. Opening the link leaves
  the draft untouched.

### A4 — Improve navigation and everyday document work

- **A4.1** Use one **Sign in** label and describe the two account choices. The
  operator sees four document destinations and the admin sees all twelve.
  Expanded and collapsed navigation have accessible names, distinguishable
  icons, visible focus and a programmatic current location. A batch opened
  from history has a clear route back. Direct links also work.
- **A4.2** With three pipeline choices and one valid PDF at 1366 × 768, the
  selected version, file summary and start action can be seen together.
  Keyboard upload, file limits, cancellation and uncertain-transfer recovery
  retain their existing behavior.
- **A4.3** Recent Batches precedes metrics. The first two filenames are visible
  at 1366 × 768 in the audit fixture. Opening a batch and inspecting task
  history are clearly different actions. Split and extraction views link back
  to the correct batch when known. Metrics fit their cards. Refresh preserves
  focus and uses existing polling behavior.
- **A4.4** Label status and ownership separately. **Claimed by this account**
  reflects shared account ownership. No matches explains the active filters
  and how to clear them. An empty queue has a distinct message. Returning
  from a review restores the applicable filter context within the same signed-in
  journey and refreshes ownership. On narrow screens, each document's name,
  action, reason and ownership are readable together without sideways scrolling.

### A5 — Simplify configuration without changing release decisions

- **A5.1** The selected pipeline, published base, draft revision, save state
  and editing actions precede maintenance. Archive, cleanup and reset remain
  discoverable under **Pipeline maintenance**, with separate safeguards.
- **A5.2** Group a missing table and four columns under one readable summary
  while preserving all five differences, exact paths and advisory status.
  Separate **Ready to publish** from **Check review coverage** when appropriate.
  Blocking findings still prevent publication.
- **A5.3** Search uses **review forms** terminology. Draft, published version and
  historical usage count are distinct near form identity. The correct saved
  extraction source, selective additions, undo, sample preview, return to the
  selected gate and independent publication all remain available.
- **A5.4** A folder shows intake status, last scan or **No scan recorded**,
  health and the exact assigned version separately. An enabled folder can
  still be stale. Publishing does not change existing assignments.

### A6 — Clarify settings, passwords and administrative history

- **A6.1** Overview links directly to editable settings with Save Settings beside
  the fields. Use **Display** and **Review lock timeout (minutes)**. Distinguish
  global configuration history from named pipeline counts. Long paths and
  badges remain readable together.
- **A6.2** Each password action identifies the account, explains why the current
  administrator password is required and names whose sessions will end.
- **A6.3** Two same-minute folder events are distinguishable by readable action
  and authorized target where available. Time, actor and Details remain reachable.
  Retain the event code and existing redacted detail. Fall back to an available
  identifier or **Target unavailable** when the target is unknown.

### A7 — End-to-end acceptance

Both roles complete their documented journeys using synthetic data. All A1–A6
criteria pass at the agreed widths and with keyboard navigation. The operator
remains denied admin access. Existing workflow results, versions and assignments
match the baseline. Every audit step has a recorded result and accessible
evidence. Remaining limitations are explicitly documented.

### A8 — Usability stabilization and regression closure

The [Phase 8 checklist](tasks-web-usability-and-ia.md#phase-8--usability-stabilization-and-regression-closure)
extends A1–A7. Finding IDs refer to the follow-up review.

- **A8.1 · OP-01 · High.** Preview Diff describes the current correction.
  If a preview of 72 returns after the operator enters 75, it cannot display
  72 as **Your change**. A fresh preview shows **Original** 70 and **Your
  change** 75. Previewing leaves the draft, claim and save state unchanged.
- **A8.2 · OP-02 · Medium.** A failed draft save preserves the edit and
  recovery guidance. Returning to the last acknowledged values restores
  **No changes** or **Draft saved** and clears obsolete save errors. Keep
  unresolved claim conflicts visible and continue protecting outstanding
  corrections and lookup proposals on exit.
- **A8.3 · OP-03 · High.** For a successful split with two failed children,
  the attention banner, diagram, queue and Split Results agree that two
  children failed. The source says **Split succeeded** and contributes no
  extra failure. Genuine source failures remain visible. Preserve failure
  links, mixed outcomes, historical evidence and progress calculations.
- **A8.4 · AD-01 · High.** Refresh in Overview & Settings preserves unsaved
  fields or requires an explicit discard decision. Cancelling preserves
  values, focus and the unsaved indicator. A delayed refresh cannot overwrite
  newer edits. Refresh never saves settings. Clean refresh and explicit
  Save Settings retain their existing behavior.
- **A8.5 · AD-02 · High.** Editing pasted YAML or changing Strict or Import
  checks invalidates the previous pasted result or marks it visibly outdated,
  including counts, findings and raw details. A late response cannot restore
  it as current. Rechecking uses the latest text and options. Independently
  selected active, global and review form checks retain their own scope.
- **A8.6 · AD-03 · High.** Malformed YAML and invalid document structure
  produce persistent, actionable input guidance. Preserve the text for
  correction. Distinguish rejected input, completed checks with findings
  and service unavailability. Offer retry guidance for transient failures.
  Keep secrets, raw server exceptions and submitted snippets out of errors,
  announcements and evidence.
- **A8.7 · IA-01–03 · Low.** Label the sign-in picker **Account**, use
  **Watch Folders** in pipeline publication confirmation and **Application
  settings** for the editable section of Overview & Settings. Retain role
  descriptions, the existing account default, assignment guidance and the
  explanation of which settings are editable. Align guides and accessible names.
- **A8.8 · Verification.** Reproduce all six functional findings before the
  fixes and pass the corresponding automated regressions afterward. Verify
  all three labels, compare the affected audit steps at all three widths,
  repeat the affected journeys at 200% zoom and record results for both roles.
  Prior Phase 7 passes establish the comparison point for existing behavior.

### A9 — Unsaved work and concurrent interaction safeguards

The [Phase 9 checklist](tasks-web-usability-and-ia.md#phase-9--unsaved-work-and-concurrent-interaction-safeguards)
extends A1, A6 and A8. These criteria apply to Human Review and
Overview & Settings within the existing roles and manual-save workflow.

- **A9.1 · OP-04 · High.** Keep the existing choice to stay or discard
  unsaved work before release. Once release starts, show and announce
  progress. Prevent edits, lookup changes, duplicate release, save and
  completion until the result is known. Success shows the released state
  and retains only saved work on reclaim. A rejected release preserves local
  work and restores focus and permitted actions. If the outcome is uncertain
  or the claim changed, explain how to check ownership before editing again.
- **A9.2 · OP-05 · High.** Protect the latest values and unsaved lookup
  proposals throughout Save Draft. If the stored amount was 70, the operator
  submits 72 and returns to 70 before the reply, reload or close requests
  the browser warning where supported. Staying keeps 70. A successful reply
  for 72 leaves 70 visibly unsaved until explicitly saved. Retain in-app
  exit protection and existing failure and conflict guidance. A matching
  successful save or completion leaves no unnecessary warning.
- **A9.3 · AD-04 · High.** Refresh keeps edited settings and updates
  untouched fields. Saving only page size 87 preserves a timeout saved as
  43 in another tab, with or without Refresh. Before writing, check for
  newer saved values. If the same field changed to a different value,
  identify it, show both values and require an explicit choice to use the
  saved value or keep the local edit. Retain other edits. Choosing a value
  never writes it automatically. Equal values need no conflict prompt.
  An unsuccessful freshness check must preserve the edits and prevent a
  blind overwrite. Refresh, cancellation and unchanged submissions create
  no settings writes or update events.
- **A9.4 · AD-05 · Medium.** In-app navigation, including sign-out, offers
  **Stay** and **Discard and leave** when settings differ from the last
  acknowledged values. Stay or Escape preserves values, feedback and focus.
  Discard continues the intended action once without saving. Browser reload,
  close and history navigation request native protection where supported.
  Refresh follows A9.3. Save failures retain protection. A successful save
  or full reversion clears it.
- **A9.5 · Verification.** Reproduce each finding before the fix and verify
  recovery afterward with deterministic browser tests, request counts and
  persisted outcomes. Compare steps 07 and 11 at the three agreed widths
  and repeat both paths at 200% zoom. Preserve prior role, claim, validation,
  audit and publication behavior.

### Release checks after Phase 9

The [final audit](audit-web-usability-and-ia-final.md) found two release
blockers and two interaction issues. [Phase 10](tasks-web-usability-and-ia.md#phase-10--interrupted-saves-keyboard-focus-and-publication)
resolved all four. The [Phase 10 verification](uat-web-usability-and-ia-phase10.md)
supersedes the release hold. Earlier results remain valid for the scenarios tested.

### A10 — Interrupted saves, keyboard focus and publication

- **A10.1 · OP-06 · High · Release blocker · A1, A8.2, A9.2.**
  Starting at 70, an operator submits 72, returns to 70 and loses the
  response after the server stores 72. Keep 70 visible and protected.
  Announce that the outcome is unknown until verified, then distinguish
  local 70 from saved 72. Never report **No changes** while they differ.
  Preserve exit warnings until the values agree or the operator explicitly
  discards the edit. Allow a manual save against the verified claim and
  revision. Reopening must show 70 without an unnecessary warning. A failed
  read or changed claim or revision must retain the edit with safe recovery
  guidance and prevent an unchecked overwrite.
- **A10.2 · AD-06 · High · Release blocker · A6.1, A9.3–4.**
  After a lost reply to an accepted page size change from 25 to 87, explain
  the uncertain outcome. Preserve a deliberate return to 25 even though it
  matches the old baseline. Refresh or Save must reconcile with the server.
  If 87 is discovered while 25 is pending, identify the field and both
  values. Cancel preserves the edit and exit protection. **Use saved value**
  adopts 87. **Keep my edit** retains 25 for a separate manual save. No
  choice writes automatically. Preserve other edits and concurrent changes
  to untouched settings. Saving only 25 sends only that field and produces
  one additional audit event. Both tabs must reopen at 25.
- **A10.3 · OP-07 · Medium · A1.2.** From a dirty Human Review, cancel
  Sign out with either Stay or Escape. Restore visible keyboard focus to
  Sign out in the open account menu. Preserve 79, unsaved feedback, claim
  and session. Discard follows the intended logout exactly once without a
  second prompt, save, completion or release.
- **A10.4 · AD-07 · Low · A5.2.** At 200% browser zoom, keep Cancel and
  Publish version fully readable and operable while **Draft saved** is
  visible. Neither action may be obscured or clipped on opening, on focus
  or as the notice clears. Expanding Technical changes must allow scrolling
  within the dialog and keyboard access to every action. Preserve validation,
  explicit confirmation, immutable versions and existing assignments.
- **A10.5 · Verification.** Reproduce all four findings before changes.
  Demonstrate the corrected outcomes with retained regression tests,
  persisted values, request and audit counts, keyboard assertions and
  matched visual evidence. Repeat both role journeys. Record a fresh
  release decision after verifying all four criteria.

### A11 — Editing continuity and concurrent update safeguards

The review of commit `5327887` identified three gaps in steps 07 and 11.
Phase 10 verified completed edits and settings changes visible at the last
read. Phase 11 covers an edit in progress, a later competing write and
keyboard recovery. The earlier release record remains historical.

- **A11.1 · OP-08 · High · A1.3, A9.2, A10.1.** Start at 70 and submit
  72. While the reply is pending, replace the amount with the first digit
  of 75. Deliver the reply between 7 and 5. Without refocusing, the next
  keystroke must produce 75. Preserve the active control, unfinished input,
  caret or selection where supported, and scroll position. Do not format
  7 as 7.00 mid-entry. A verified recovery after a lost reply must behave
  the same way. Keep 72 stored and 75 visibly unsaved with exit protection
  until an explicit second save. Reopening then shows 75. A failed or
  unverifiable save must never silently discard the current input.
- **A11.2 · AD-08 · High · A9.3–4, A10.2.** Start with page size 25.
  Tab A checks and submits 87. Before A's update reaches persistence, B
  commits 43. Reject A's stale update atomically. Keep 43 stored and 87
  local, name the field and show both values in the existing comparison.
  Preserve other edits and exit protection. Cancel or Escape keeps the
  choice unresolved. **Use saved value** adopts 43. **Keep my edit**
  requires a separate Save Settings with a fresh comparison. A third
  change before that write must be detected too. No automatic retries.
  Reject the whole patch on a conflict. Preserve unrelated concurrent
  settings and treat an already equal value as unchanged. Only effective
  updates create a configuration version and an audit event, one each.
  A rejected patch must leave persisted and in-memory configuration intact.
- **A11.3 · OP-09 · Medium · A8.2, A10.1.** When save verification
  fails or the claim or revision changes, keep outstanding corrections
  available for keyboard-only inspection and selection before reload.
  Announce the problem and how to reach the read-only values. Identify
  fields, rows and columns, expose complete long values and distinguish
  empty, false and zero. A user can select and copy a specific correction
  without a pointer. Keep editing, Save Draft, Complete Review, Release
  and revalidation blocked. Preserve exit warnings and session expiry.
  Never copy automatically, store recovery data in browser storage or
  expose additional records. Keep lookup proposals excluded from drafts.
- **A11.4 · Verification.** Reproduce all three failures before implementation
  and retain automated browser, API and persistence regressions. Compare
  matched states at all three target sizes and actual 200% zoom. Verify
  keyboard operation, request counts, fresh reads, versions and audit
  events. Repeat both role journeys. Record a new release assessment.
  All four criteria passed in the [Phase 11 review](uat-web-usability-and-ia-phase11.md),
  resolving the OP-08 and AD-08 release blockers.

### A12 — Gateway timeouts and release recovery

The post-Phase 11 review reproduced three gaps in steps 07 and 11.
After a successful write, a simulated HTTP 504 left Human Review showing
**No changes** and let settings replace an intended correction. A dropped
connection already triggered reconciliation. Separately, uncertain release
instructed operators to copy disabled fields without a keyboard path.

- **A12.1 · OP-10 · High · A1.3, A9.2, A10.1, A11.1.** Start at 70,
  submit 72 and return to 70 while the response is pending. If the server
  stores 72 but the browser receives a gateway timeout, announce uncertainty
  and verify the draft, revision and claim. Keep local 70 visible and
  protected. Show stored 72 and unsaved 70 after verification. Never show
  **No changes** or drop exit protection while unresolved or different.
  Preserve ongoing typing and selection. Only a separate Save Draft may
  store 70. Reopen at 70 without a warning. If verification fails or
  ownership or revision changed, apply A11.3 read-only recovery.
- **A12.2 · AD-09 · High · A9.3–4, A10.2, A11.2.** Start at page size
  25 and commit 87 behind a gateway timeout. Announce an unconfirmed save.
  After the admin enters 25 again, both Refresh and Save Settings must
  compare local 25 with stored 87 by field name. Neither may replace 25
  silently or report **No changes to save**. Cancel and Escape retain the
  edit, exit warning and focus. **Use saved value** adopts 87. **Keep my
  edit** retains 25 for separate explicit submission. No choice writes.
  A failed read preserves local intent and prevents submission. A later
  competing change still triggers conditional conflict handling. Preserve
  unrelated settings and record one version and audit event per effective write.
- **A12.3 · OP-11 · Medium · A9.1, A11.3.** If release or ownership is
  uncertain and the UI advises copying edits, focus and announce instructions.
  Expose only the corrections already on screen as labeled, selectable,
  read-only values with row and column context. Tab and Shift+Tab reach and
  leave them. Ctrl+A then Ctrl+C copies only the chosen correction. Keep
  mutations blocked and never copy automatically or persist recovery data.
  Reload checks ownership. Confirmed release still discards unsaved edits,
  and a rejected release with verified ownership restores editing.
- **A12.4 · Verification.** Reproduce all three failures before changes.
  Test ambiguous gateway responses with and without a committed write,
  dropped connections and definite rejections. Verify requests, persistence,
  keyboard access and visual results using the [Phase 12 checklist](tasks-web-usability-and-ia.md#phase-12--gateway-timeouts-and-release-recovery).
  All four criteria passed in the [Phase 12 review](uat-web-usability-and-ia-phase12.md),
  resolving the OP-10 and AD-09 release blockers and the OP-11 recovery gap.

### A13 — Delayed writes and line item recovery

The post-Phase 12 review reproduced two gaps twice. In step 11, the
first recovery read returned the old page size before the original PUT
committed. A later Save replaced the local correction without comparison.
In step 07, deleting the only line item left no input for the recovery
list to display. The exit warning still worked.

- **A13.1 · AD-10 · High · A9.3–4, A11.2, A12.2.** Start at 25, submit
  87, time out, enter 25 again and Refresh while the server still returns
  25. Preserve the explicit local choice, visible uncertainty and exit
  protection across matching reads. When the original update later stores
  87, either Refresh or Save Settings must name the field and compare
  local 25 with saved 87. Never silently replace 25 or report **No changes
  to save** while unresolved. Cancel or Escape retains the edit and focus.
  **Use saved value** adopts 87. **Keep my edit** retains 25 for a separate
  conditional save. Only effective writes create versions and audit events.
  A failed read, unrelated edit or third writer must preserve these safeguards.
  If the update never commits, explain what is known and allow deliberate
  resolution or discard without forcing a retry or trapping the admin.
- **A13.2 · OP-12 · Medium · A1.3, A11.3, A12.1–3.** Remove the only
  Line items row (quantity 2), then interrupt Save Draft before it reaches
  the server. The read-only recovery list identifies Line items, original
  row 1 and the local removal even when the table says **No rows**.
  Distinguish added rows, individual removals and a cleared table from
  empty cells. Preserve the latest local changes, including edits made
  during a pending save. Renumbering must not turn unchanged rows into
  apparent edits. Clearly describe ambiguous changes without guessing row
  identity. Apply the same recovery when release is uncertain. Tab and
  Shift+Tab reach the labeled entries and Ctrl+A then Ctrl+C copies only
  the selected entry. Retain exit warnings, claim checks and mutation
  locks. Verify the saved result after reload before reapplying anything.
- **A13.3 · Verification.** Reproduce both gaps before implementation.
  Cover delayed commits for both roles, writes that never arrive, definite
  rejections and previously verified Phase 12 cases. Record independent
  persistence checks, keyboard behavior, matched visual evidence and both
  role journeys in the [Phase 13 checklist](tasks-web-usability-and-ia.md#phase-13--delayed-writes-and-line-item-recovery).
  [Phase 13 verification](uat-web-usability-and-ia-phase13.md) closed AD-10 and OP-12 on 27 December 2026.

### A14 — Numeric input integrity and validation consistency

The post-Phase 13 review found two existing conversion errors. In step 07,
Quantity showed a format warning for 3.5, yet both draft and completion
submitted 3. In step 11, saving 87.5 or 87.9 as the page size stored 87,
and a 12.9-minute lock timeout became 12. Both settings reported success.

- **A14.1 · OP-13 · High · Release blocker · A1.3–4, A8.2, A11.1, A13.2.**
  Start with Quantity 2 in Line items, row 1. Entering 2.5 must count as
  an outstanding edit. Keep 2.5 or 3.5 visible with exit protection.
  Save Draft and Complete Review must focus the first invalid control,
  name the row and field, explain that a whole number is required and
  send no write. Keep the claim, revision, other edits and stored 2 intact.
  Preview and revalidation must never present a truncated correction.
  Returning to 2 clears the error and restores the correct dirty state.
  Correcting to 3 allows a draft to reopen at 3 and completion to record
  exactly 3. Preserve valid decimal amounts and unit prices. Never interpret
  exponent input such as `2e1` as 2. If accepted, its numeric value is 20.
- **A14.2 · AD-11 · Medium · A6.1, A9.3–4, A11.2, A13.1.**
  Reject fractions in Default Page Size and Review lock timeout (minutes).
  Save Settings must identify and focus the first invalid setting, explain
  the positive whole-number requirement and send no PUT. Keep all edits
  and exit protection through Refresh. Never announce success on rejection.
  Direct fractional updates to `PUT /api/admin/settings` must return 400
  identifying the invalid field. Reject the entire patch, including any valid
  sibling edit, with no settings, version or audit changes. After correction,
  one effective conditional save must persist the exact integers and create
  one version and one audit event. Verify by reading back the settings.
- **A14.3 · Verification.** Both roles can find, understand and correct
  errors by keyboard. Associate persistent text with each invalid control,
  expose its invalid state and clear obsolete errors after correction.
  Verify request payloads, persistence and before/after views using the
  [Phase 14 checklist](tasks-web-usability-and-ia.md#phase-14--numeric-input-integrity-and-validation-consistency).
  [Phase 14 verification](uat-web-usability-and-ia-phase14.md) closed OP-13
  and AD-11 on 27 December 2026 and lifted the OP-13 release hold.

### A15 — Numeric editing continuity and display integrity

- **A15.1 · OP-14 · High · Release blocker.** On a two-place Unit price,
  entering 4.759, 4.754 or 5.999 must never show a different rounded price
  after changing Source. Retain the entry and identify the permitted precision,
  field and row. Block draft, preview, revalidation and completion until
  corrected. Valid prices must agree across preview, submission, persisted
  draft, reload and completion. Preserve fields permitting greater precision.
- **A15.2 · OP-15 · Medium.** Typing 3e in Quantity then switching Source
  among All, Hidden and Review only preserves the unfinished entry, warning
  and exit protection. Prevent redraws or pending replies from turning it
  into a saved blank. Distinguish an intentional clear. Keep recovery safe
  when the browser withholds incomplete text.
- **A15.3 · AD-12 · Medium.** With 3e entered and a second tab saving 42,
  Refresh must identify an unfinished entry and the saved 42. A cleared
  field is explicitly empty. Cancel and Keep preserve input. Use saved
  adopts 42. No choice automatically writes a setting.
- **A15.4 · SH-01 · Low.** Reject fractions such as 3.0000000000000001
  and 87.000000000000001 before browser rounding can make them appear
  integral or unchanged. Preserve valid integers, trailing zeros, supported
  exponents and existing settings API, authorization and audit rules.
- **A15.5 · Verification.** Follow the Phase 15 checklist for regression,
  persistence, keyboard and visual checks. Record a fresh release decision.

[Phase 15 verification](uat-web-usability-and-ia-phase15.md) closed OP-14,
OP-15, AD-12 and SH-01 locally on 28 December 2026. OP-14 no longer
blocks release. The existing client rollout guidance still applies.

### A16 — List comparisons and integer range guidance

The post-Phase 15 review found two remaining usability gaps in steps 07
and 11. Replacing the tag `urgent` with `standard` showed **1 item** on both
sides of Preview Diff, although the draft stored `standard`. Quantity and
Default Page Size rejected `9007199254740992` correctly but asked for a
whole number. Neither finding demonstrated data loss.

- **A16.1 · OP-16 · Medium · A1.1, A8.1, A15.1.** Preview Diff identifies
  the list, position and, for editable cells, the field. For Tags, show
  **Original** urgent and **Your change** standard. Make added, removed,
  replaced and cleared values distinguishable, including repeated values
  and the last removal. Use readable option labels and retain numeric
  comparisons. Counts may summarize the list. Compare positions explicitly
  where identities are unavailable. Do not infer which record moved.
  A preview leaves the claim, draft and unsaved state intact. Later edits
  invalidate stale previews. The next preview, saved draft, reopened values
  and completion agree.
- **A16.2 · SH-02 · Low · A1.4, A6.1, A14, A15.4.** For Quantity, Default
  Page Size and Review lock timeout, identify an out-of-range integer and
  explain the existing browser limit in plain language. For a positive
  overflow, give the maximum `9007199254740991`. Respect any stricter field
  limits. Keep fractional, unfinished, empty and minimum-value guidance
  appropriate to the actual error. Focus the first invalid control and
  associate its message with the field and row where applicable. Preserve
  the input, other edits and exit protection. Invalid attempts leave saved
  data, versions and audit history unchanged. Correcting the value clears
  the error and permits the existing save flow.
- **A16.3 · Regression and visual acceptance.** Complete the
  [Phase 16 checklist](tasks-web-usability-and-ia.md#phase-16--list-comparisons-and-integer-range-guidance).
  Verify keyboard access, readable long values and errors, request counts,
  persistence and both role journeys. Record evidence and outstanding risks.

[Phase 16 verification](uat-web-usability-and-ia-phase16.md) closed OP-16
and SH-02 locally on 29 December 2026. A16.1–A16.3 passed for both roles.

### A17 — Settings effectiveness and review editing accessibility

The post-Phase 16 review found five gaps in steps 06, 07 and 11. A saved
timeout of 9,999,999,999 minutes caused a claim to return HTTP 500 after
restart. A change from 60 to 30 minutes left new claims at 60 until restart.
Both queues opened at 25 after saving 10. List edits lost keyboard focus
and a positional comparison appeared to remove a retained tag.

- **A17.1 · AD-13 · High · Release blocker · A6.1, A16.2.** Define and
  enforce a common range of 1–525600 whole minutes (365 days). This
  bounds abandoned claims to one year and keeps the expiry representable.
  Use a 60-minute fallback for invalid startup values. Show the range at
  Review lock timeout and enforce it in the browser and all server
  settings write paths. Reject unsupported values
  before any partial save. Preserve other edits, the previous configuration,
  versions and audit history. A previously stored invalid timeout must
  produce actionable admin guidance and a documented safe recovery path.
  A claim must never return HTTP 500 from expiry overflow. Valid claims
  before and after restart retain existing ownership and renewal rules.
- **A17.2 · AD-14 · Medium · A6.1, A11.2.** Preserve the deployment's
  restart model. Show the saved and active timeout in minutes and state
  when IT must restart the service. Saving 30 while 60 is active shows
  both values after Save, Refresh and reopening. New claims last 60 minutes
  until restart, then 30. Clear the notice when values agree, including on
  reversion. Do not rewrite existing lock expiries.
- **A17.3 · AD-15 · Medium · A4.4, A6.1.** Explain that Default Page Size
  applies to fresh Review Queue visits for both roles. With 13 matching
  documents and a saved default of 10, display 10 then 3. The selector,
  request limit, range and rows agree. Support custom sizes such as 42.
  Explain the existing queue cap of 100 for larger preferences and use 25
  when unset. Keep explicit page choices and same-account return context
  ahead of the default. Never carry another account's choices across sign-in.
- **A17.4 · OP-17 · Medium · A1, A7.** Adding a tag or table row focuses
  its first editable control. Removal focuses the next item at that
  position, otherwise the previous item, otherwise Add or Add Row.
  Provide distinct accessible removal names with list and position.
  Keep focus visible and Tab order local. A blocked edit keeps focus on
  the invalid entry. Preserve unsaved values and existing recovery behavior.
- **A17.5 · OP-18 · Low · A16.1.** When list lengths differ, explain
  positional comparison in Preview Diff and make the resulting ordered
  values clear. Removing urgent from [urgent, standard] must visibly leave
  standard as the sole remaining value. Label a vacated position without
  implying the surviving value was deleted. Preserve duplicates, empty
  cells, clear-all, readable option labels and numeric comparisons.
  Preview remains read-only and makes no assumptions about row identity.
- **A17.6 · Verification.** Complete the [Phase 17 checklist](tasks-web-usability-and-ia.md#phase-17--settings-effectiveness-and-review-editing-accessibility).
  Verify effective behavior using fresh sessions, persisted lock timestamps,
  requests, keyboard navigation and matched visual evidence. Record the
  release decision with any unresolved risks.

[Phase 17 verification](uat-web-usability-and-ia-phase17.md) closed AD-13,
AD-14, AD-15, OP-17 and OP-18 locally on 30 December 2026. The restart
and claim checks passed. AD-13 no longer blocks release.

### A18 — Settings integrity and review verification

The post-Phase 17 review reproduced five additional cases in steps 06,
07 and 11. With a legacy timeout of `1.5`, saving only the page size wrote
one minute to configuration. A fresh claim after restart lasted one minute
instead of the 60-minute fallback. AD-16 blocked release for affected
installations pending an unrelated save and a restart check. The Phase 17
results remain the baseline.

- **A18.1 · AD-16 · High · A14, A17.1.** Validate the stored timeout before
  numeric conversion. Never turn `1.5` into a saved `1`. With only
  `ui.page_size` set to 42, preserve the original timeout in YAML and
  SQLite, including an absent override. If saving safely requires a
  correction, block the entire save with field guidance and retain all
  edits. No rejected write may change configuration, versions or audit
  history. After restart a new claim still lasts 60 minutes until an
  administrator explicitly corrects the invalid timeout and IT restarts.
- **A18.2 · AD-18 · Medium · A16.2, A17.1.** With `0`, `1.5`, `9999999999`
  or `9007199254740993` stored, Overview & Settings loads the other controls
  without HTTP 500. Distinguish invalid stored input from the active
  fallback. Never display or compare a rounded substitute. An authorized
  administrator can explicitly save 45 minutes without a false conflict.
  Show when IT must restart, then verify 45 on a fresh claim. Preserve
  real concurrent-change protection and the 1–525600 whole-minute limit.
- **A18.3 · AD-17 · Medium · A11.2, A17.2.** Keep the dashboard open while
  saving 30 from an active 60 and restarting. In-page Refresh must show
  active 30 and saved 30 and clear the reminder. Saving 60 again must show
  active 30 and saved 60 with the restart reminder. Refresh and save
  feedback agree with a newly opened tab and measured new claims. Keep
  local edits and existing lock expiries intact. If verification fails,
  tell the admin the active value is unconfirmed.
- **A18.4 · OP-19 · Medium · A16.1, A17.5.** For rows ABC and XYZ with
  quantity 2 and unit price 4.50, removing ABC must visibly leave XYZ in
  Preview Diff and removing XYZ must leave ABC. Include already visible
  read-only identifying values as context in the ordered result. Keep
  them read-only, compare positions without guessing identity and expose
  no hidden fields. Preview makes no write. Draft, reload and completion
  must agree with the chosen result.
- **A18.5 · OP-20 · Low · Both roles · A4.4, A7, A17.3.** With 13 results
  and 10 per page, keyboard Next and Previous announce 11–13 of 13 and
  1–10 of 13 respectively, once per successful change. When the initiating
  button becomes disabled, move focus to a visible results heading or
  enabled local control. Tab and Shift+Tab continue within the queue.
  Preserve filters, sort order, page size and account isolation. A delayed
  response must not steal focus after the user moves elsewhere.
- **A18.6 · Verification.** Complete the [Phase 18 checklist](tasks-web-usability-and-ia.md#phase-18--settings-integrity-and-review-verification).
  Verify persisted values, fresh locks, preview content, focus and live
  announcements alongside matching screenshots. Record each finding's
  outcome, remaining risks and the release decision.

[Phase 18 verification](uat-web-usability-and-ia-phase18.md) closed
AD-16 through AD-18 and OP-19 through OP-20 locally on 31 December 2026.
The blocked unrelated save preserved 1.5, the fresh claim lasted 60 minutes
after restart and an explicit repair took effect as intended. The AD-16
release block is lifted.

### A19 — Review accuracy and error recovery

The post-Phase 18 review found five gaps in audit steps 06, 07 and 11.
Two different completed reviews had identical previews. A failed queue
request could skip a page or leave keyboard users with an outdated range.
Admins saw stale timeout information after canceling a conflict and a
loading message after a failed initial read. Phase 18 remains the baseline.

- **A19.1 · OP-21 · Medium · A16.1, A18.4.** Start with read-only SKUs
  ABC and XYZ, each with quantity 2 and unit price 4.50. Remove either
  line and append a replacement with the same editable values and a blank
  SKU. Preview Diff must distinguish the two outcomes. Show the original
  and resulting positions, the surviving SKU and the empty identifier.
  Counts alone are insufficient. Use only fields visible in the editor,
  preserve read-only restrictions and avoid inferring identity. Preview
  makes no write. Saving, reopening and completing agree with the preview.
- **A19.2 · SH-03 · Medium · Both roles · A4.4, A17.3.** With 23 matches
  at 10 per page, fail the request for 11–20. Keep 1–10 as the last
  successful range and make the failed destination clear. Retry or a
  second Next requests offset 10 again. Only an additional Next after
  success reaches 21–23. Apply the same rule to Previous. Preserve the
  query, sort and page size. A superseded response cannot replace newer
  results or advance the range.
- **A19.3 · AD-19 · Medium · A9.3, A11.2, A18.3.** Start with active and
  saved timeout 60. Tab A enters 30 and tab B saves 45. In A, Refresh
  then Cancel must retain 30 as unsaved, identify 45 as saved and show
  active 60 with the restart reminder. Cancel leaves the conflict unresolved
  and creates no write. If A re-enters 60, preserve that intent relative
  to 45. Require an explicit choice before overwriting B's value. Neither
  conflict choice saves automatically. Retain unrelated edits and protect
  against subsequent changes in another tab.
- **A19.4 · SH-04 · Low · Both roles · A7, A18.5.** With 13 matches at
  10 per page, fail Next, then activate Retry by keyboard. On success,
  announce 11–13 of 13 exactly once and put visible focus on a local
  results or pagination control. Repeat in reverse for 1–10. Tab and
  Shift+Tab stay in the queue. Another failure keeps Retry reachable.
  Do not announce a failed or superseded range or take focus back from
  a user who has moved elsewhere.
- **A19.5 · AD-20 · Low · A6.1, A18.3.** If the first settings read fails,
  replace the loading placeholder and misleading zero count with a
  persistent, accessible error and a local Retry action. Keep Save disabled
  and runtime status unconfirmed until a successful read. Preserve any
  available overview information. Retry and dashboard Refresh must each
  recover the fields, key count and timeout guidance without reloading
  the page or submitting changes. Existing edits survive later read failures.
- **A19.6 · Verification.** Complete the [Phase 19 checklist](tasks-web-usability-and-ia.md#phase-19--review-accuracy-and-error-recovery)
  and record the outcome for each finding. Confirm existing workflow
  results, account boundaries and configuration safeguards still hold
  before recording a release decision.

[Phase 19 verification](uat-web-usability-and-ia-phase19.md) closed OP-21,
SH-03, AD-19, SH-04 and AD-20 locally. Failed page requests now display
the reason beside Retry so the temporary message cannot cover the pager.
Both role journeys passed at 100% and 200% zoom.

### A20 — Unsaved split protection and consistent recovery

The six findings below were identified after [Phase 19](uat-web-usability-and-ia-phase19.md).
They concern the current production screens in walkthrough steps 03, 05,
06, 11 and 15. OP-22 has priority because it can discard unfinished work.

- **A20.1 · OP-22 · High · Both roles · A1.2, A7.** Save a boundary after
  page 1, add one after page 3 and choose **Release**. Before any release
  request, explain that only the saved draft will remain. Offer **Stay**
  and **Discard and release**. Stay or Escape preserves both boundaries,
  the three-document plan, unsaved status, claim and focus on Release.
  Explicit discard releases once without saving or completing. Reclaiming
  restores only the saved boundary. A clean plan releases directly. Reverting
  to the saved boundaries leaves a clean plan. A failed release must not
  silently remove the selections or claim that release succeeded.
- **A20.2 · SH-05 · Medium · Both roles · A4.4, A19.2, A19.4.** With 33
  matches, change 25 rows per page to 10 and fail the first read. Identify
  the requested selection and failed first page. Keep any previous range
  clearly associated with its last successful query. Do not allow the old
  pager to skip to 11–20. Retry requests offset 0 and shows 1–10 of 33.
  Apply the same rule to status, ownership, search, pipeline, sort and Clear
  filters. Only the latest query can update results, focus or announcements.
  Preserve Phase 19 recovery when paging within an unchanged query.
- **A20.3 · AD-21 · Medium · Admin · A6.1, A19.5.** If the overview fails
  and settings load, replace loading indicators, placeholder counts and
  unverified draft status with a persistent unavailable message and a
  keyboard-accessible recovery action. Keep loaded settings and edits usable.
  Mark retained earlier information as stale after a failed refresh.
  Successful recovery shows current health, versions, templates and activity,
  including genuine zero counts. It submits no edits.
- **A20.4 · AD-22 · Medium · Admin · A6.1, A8.4, A19.3.** Delay an overview
  response showing two events and zero published configuration versions.
  Save a timeout of 45 in another tab and refresh again. Once three events,
  one published version and the settings update appear, the older response
  cannot replace them or clear a newer error. A late failure cannot obscure
  a newer success. The saved timeout, active value, restart guidance and
  unsaved edits remain accurate. Refresh creates no version or audit event.
- **A20.5 · AD-23 · Medium · Admin · A4.3, A5.4, A19.2.** In both **Folder
  activity** and its **Batches & Reports** view, use 43 batches at 20 per
  page. Fail Next from page 1. Retain the first 20 entries, explain the
  failure and retry offset 20 on the next attempt. Only a further Next
  reaches offset 40. Previous works symmetrically. Every batch appears
  once per traversal. Keep configuration history aligned where shown.
  Delayed replies cannot replace another folder's activity.
- **A20.6 · SH-06 · Low · Both roles · A4.3, A7.** Activate **Refresh**
  in **Batches & Reports** with Enter or Space. After success or failure,
  focus remains visible on Refresh if the user stayed there. If the user
  moved, respect the new location. Automatic updates preserve the focused
  batch and task-history dialog return target where still available.
- **A20.7 · Verification.** Complete the [Phase 20 checklist](tasks-web-usability-and-ia.md#phase-20--unsaved-split-protection-and-consistent-recovery).
  Record a decision and evidence for each finding, including the two role
  journeys. Verify saved plans, processing results, assignment history and
  access boundaries before sign-off.

[Phase 20 verification](uat-web-usability-and-ia-phase20.md) closed OP-22,
SH-05, AD-21, AD-22, AD-23 and SH-06 locally. Unconfirmed split releases
retain the visible plan until the reviewer checks ownership. Failed query
changes keep paging disabled until recovery. The dashboard accepts only
the latest overview response. Both folder views retain the last confirmed
page and report refresh preserves keyboard focus. Both role journeys
passed at 100% and 200% zoom.

### A21 — Manual Split recovery and information accuracy

The [Phase 21 checklist](tasks-web-usability-and-ia.md#phase-21--manual-split-recovery-and-information-accuracy)
covers seven findings from walkthrough steps 03, 05, 11 and 15. OP-23 and
OP-24 apply to both accounts and take priority because people can hand
over an unintended plan or attempt to revise a final decision.

- **A21.1 · OP-23 · High · Both roles · A1.1–A1.3, A20.1.** Save a boundary
  after page 1. Add one after page 3, let the server save both and lose
  the reply. Removing the second boundary must leave the two-document
  plan visibly unsaved or unconfirmed. Preserve the latest selections and
  exit warning. Reconcile against the stored boundaries and revision.
  An older local baseline cannot establish a clean state. Stay or Escape
  keeps the edit. Release requires explicit discard while edits remain.
  After a deliberate save or discard, reclaim shows the corresponding
  stored plan. Preserve stale-revision and claim protections.
- **A21.2 · OP-24 · High · Both roles · A1.4, A7.** If a final split or
  continue-without-splitting reply is lost, explain that the outcome is
  being checked. Prevent further edits and conflicting writes until verified.
  A confirmed decision shows **Decision saved** and **View processing**
  even while continuation is pending. An unavailable read offers a
  keyboard-accessible status check. Restore editing only when the item
  is confirmed open, the claim and revision permit it and the earlier
  request can no longer change that result. Never replay a write automatically.
- **A21.3 · SH-07 · Medium · Both roles · A2.1, A4.3, A20.6.** When the
  initial unfiltered report read fails, replace loading rows, provisional
  metrics and review counts with a persistent unavailable state and a
  reachable **Refresh**. A failed later read marks retained data as stale.
  Recovery shows the actual rows and counts, including genuine zeros,
  and preserves focus and the established polling behavior.
- **A21.4 · AD-24 · Medium · Admin · A6.1, A19.3, A20.3–A20.4.** If the
  overview refresh succeeds but settings refresh fails, identify retained
  settings as last known. Do not present 60 minutes as the current saved
  timeout when another tab has saved 45. Keep the local page-size edit of
  42. Successful recovery shows active 60, saved 45 and restart guidance.
  Recovery alone creates no settings write, configuration version or event.
- **A21.5 · AD-25 · Medium · Admin · A4.3, A5.4, A6.3.** Identify the
  selected folder in **Folder activity** and its filtered report. Use
  the authorized folder name when available and a recognizable identifier
  otherwise. Each batch link has a distinct visible and accessible name
  even when time and status match. Keep timestamps, status and the correct
  batch destination. Do not expose private paths or additional metadata.
- **A21.6 · AD-26 · Low · Admin · A20.5.** With exactly 20 or 40 batches,
  the last populated page remains visible at the end of the list. Disable
  Next when the end is known. If a read is needed to establish the end,
  an empty response must preserve the current page and communicate the
  boundary. The dialog continues while either batches or configuration
  events remain. The filtered report follows batches alone. An error
  remains retryable and cannot establish the end of the list.
- **A21.7 · SH-08 · Low · Operator · A4.1, A7.** A folder-specific report
  returning HTTP 403 explains that administrator access is required and
  offers **All reports**. Do not suggest or automatically repeat the denied
  request. Expose no folder data. Preserve sign-in recovery for expired
  sessions and retry guidance for transient failures.
- **A21.8 · Acceptance.** Resolve both high-priority findings before release.
  Close Phase 21 only when all seven scenarios and their regressions pass,
  the matched visuals and both role journeys are verified, and the evidence
  records no unresolved loss of work, misleading final state, unauthorized
  access or duplicate processing. Record unrelated cosmetic observations
  separately. Document skips and limitations with the release decision.

[Phase 21 verification](uat-web-usability-and-ia-phase21.md) passed all
seven cases and both role journeys at 100% and 200% zoom. The full suite
passed with 2,463 tests and six skips. The browser uses existing authorized
reads to check uncertain decisions without replaying the submission.

### A22 — Regression hardening

[Verified on 2 January 2027](uat-web-usability-and-ia-phase22.md).
The release hold for R1, R2 and R4 is lifted. A22.2 rejects a changed
timeout without a current comparison with HTTP 409. Threshold-only patches
retain the saved timeout.

The [Phase 22 checklist](tasks-web-usability-and-ia.md#phase-22--regression-hardening)
retains the review's R1–R5 numbering. R1 and R3 are new browser regressions.
R2 extends an existing risk to SQLite. R4 and R5 predate this release.

- **A22.1 · R1 · OP-25 · High · Both roles · A21.1–2.** In tab A save a
  boundary after page 1 of a four-page document. Hold the successful reply
  after commit. In B, using the same account, replace it with a boundary
  after page 3 and finalize. Deliver A's reply. A must show the accepted
  ranges 1–3 and 4, **Decision saved** and the correct **View processing**
  link. No editable boundaries, draft save, release or second confirmation
  may be offered. If B instead saves a newer draft or changes ownership,
  retain A's unsaved work for comparison and require a current claim and
  revision before writing. An unavailable verification read leaves a
  protected state with a keyboard-accessible status check.
- **A22.2 · R2 · AD-27 · High · Admin · A11.2, A17.1, A18.1.** Read the
  review-gate rules at 60 minutes, then save 45 through Overview & Settings.
  A stale full rules submission changing the confidence threshold must
  preserve 45 or reject the entire conflicting update. A threshold-only
  update must preserve 45 even when the writers overlap. Apply the same
  protection in the reverse order. An intentional timeout change requires
  a current comparison. A conflict preserves other edits and produces no
  partial write, new version or audit event. Each effective update creates
  one version and one event. Both settings reads, SQLite and saved YAML
  must agree. The running service keeps the active 60 until restart, then
  new claims use 45. Existing claims retain their original expiry.
- **A22.3 · R3 · AD-28 · Medium · Admin · A21.5–7.** Change the path of an
  existing binding in another session. **Refresh** must update the folder
  name without a page reload while keeping the correct binding, page,
  batch IDs, links and focus. A failed name lookup shows the authorized
  binding ID until a later refresh succeeds. A stale reply cannot restore
  the old name. Never display parent paths. A denied activity request must
  trigger no folder-list lookup or retry and must retain **All reports**.
- **A22.4 · R4 · OP-26 · High · Both roles · A1, A7, A21.2.** Submit 75
  through **Complete Review** and lose the HTTP 200 reply after commit.
  Verify the item through an authorized read. Show the accepted value and
  completed state, with no false failure, unsaved status or editable
  controls. A change to 99 or a second completion must be impossible.
  While uncertain, explain the outcome, protect local corrections and
  lookup decisions for inspection, and offer **Check status** by keyboard.
  An early open read alone cannot establish rejection. Restore editing
  only when the earlier request cannot commit and the claim and revision
  permit it. Preserve validation feedback on definite rejection. Verify
  one completion and one continuation for a workflow that requires it.
- **A22.5 · R5 · SH-09 · Medium · Both roles · A4.3, A20.6.** Close
  **Task history** and immediately focus the batch filename. Enter opens
  that batch exactly once. No delayed close callback may move deliberate
  focus or reopen history. Without a new focus choice, return to the
  originating history button by batch ID, including after a reorder.
  If the row disappeared, focus **Refresh**. Cover Close and Escape.
- **A22.6 · Acceptance.** Hold release for unresolved R1, R2 or R4.
  Close Phase 22 only after all five findings, both role journeys,
  matched visual checks and regression checks pass. A successful rerun
  alone cannot close the intermittent focus failure. Record the original
  result, deterministic reproduction, repeated outcomes and any skips.

## Implementation Decisions

- Keep the current server-rendered pages, authenticated routes, feature modules,
  same-origin PDF viewer and CSS system. Prefer existing patterns for unsaved
  status, responsive rows, disclosures, focus restoration and announcements.
- Keep workflow state authoritative in SQLite. Derive presentation from existing
  authorized data. Do not infer missing targets, page ranges or validation success.
  Keep transient queue context separate from review contents and clear it at
  account boundaries. Never persist corrections or lookup proposals in browser storage.
- Preserve [architectural invariants](../docs/architecture/decisions-and-constraints.md)
  and the [independent editor design](prd-admin-usability.md). The present scope
  extends to the shared shell and operator pages. The earlier editor plan remains
  a record of completed work.

- For Phase 10 distinguish a definite rejection, a delayed acknowledgement
  and an unknown outcome. Use authorized reads to reconcile uncertain saves.
  Never retry a write automatically. Preserve session expiry, lookup exclusions
  and the existing manual save, claim and revision checks.
- For Phases 9 and 10 use the existing settings read and partial-update contract.
  Compare local edits with the last acknowledged values and the latest
  server response. The two-tab acceptance cases cover changes committed
  before that read. A client-side check cannot guarantee atomic conflict
  detection for writes arriving between read and save. Record that limit
  explicitly. A11.2 separately scopes the server-side safeguard below.
- The existing admin settings PUT requires a typed `expected` value for each
  edited key. Missing or malformed expectations return 400. The service
  compares the saved values and merges untouched fields in the same SQLite
  transaction as the write. A conflict returns 409 with authorized settings
  for comparison. Authentication, CSRF, allow-list validation and redaction
  still apply. See the [client migration notes](../docs/reference/api-contracts.md#admin-settings-updates)
  and the A22.2 safeguard for the other timeout writer.

- For Phase 12, reuse existing recovery and conflict handling. A gateway
  response alone cannot establish whether a write committed. Distinguish
  ambiguous outcomes from explicit validation, authorization and conflict
  responses. Preserve session expiry, existing API contracts and retry policy.
  Never automatically resubmit a write or reacquire a claim.

- For Phase 13, a matching read is a point-in-time observation. Repeated
  reads or elapsed time alone cannot prove a pending write has finished.
  Preserve intent within the current session using existing conditional
  writes. Assess any need for server-side request tracking separately
  before expanding the API contract. Derive recovery entries from the
  acknowledged, submitted and current review data. Keep deleted content,
  lookup proposals and unrelated records out of recovery summaries. Never
  replay edits, copy automatically or persist recovery data in browser storage.

- For Phase 14, validate the complete input before converting it. Keep
  transient editing text separate from the value used for comparisons and
  requests. Enforce the existing positive-integer rule at the settings
  service boundary. Preserve request shapes, schema constraints, valid
  numeric formats and partial drafts with unrelated incomplete fields.
  No new rounding policy, workflow or storage format is required.
- For Phase 18 keep the stored timeout, effective runtime value and local
  edit distinct. Use authorized reads for current service state. Retain
  conditional writes, the restart model, existing review permissions and
  correction payloads. No automatic repair or restart.
- Phase 19 uses existing authorized responses. Distinguish requested and
  displayed queue pages, and distinguish the latest observed saved value
  from the value used to detect a concurrent edit. Preserve request shapes,
  manual saves, conditional writes, review ownership and processing logic.
- Phase 20 is confined to browser behavior, tests and guidance. Compare
  the current split plan with the last saved plan. Keep the last successful
  query, page and folder separate from a pending request. Track freshness
  independently for the overview and settings, including reads after Save.
  Preserve API payloads, permissions, polling intervals, manual saving,
  claim and split rules, workflow execution, audit records and storage.
- Phase 21 uses existing authorized reads to verify uncertain outcomes.
  Keep the user's current plan, the submitted plan and the last confirmed
  revision distinct. A read can arrive before a delayed write commits.
  Preserve existing routes, role checks, response shapes, page size,
  processing rules and background continuation. No automatic saves,
  new permissions, pagination contract or change to the restart model.
- Phase 22 uses existing item and folder reads. Reconcile delayed replies
  with the current item before enabling edits. Never replay a write on
  recovery. Keep corrections and lookup proposals in the current tab.
- For A22.2 compare the shared timeout and merge unrelated changes under
  the same writer protection for both administrative endpoints. Preserve
  the typed `expected` requirement on `PUT /api/admin/settings`. Limit any
  contract extension to checking an explicit timeout change through
  `PUT /api/admin/review-gate-rules`. Document conflict handling and client
  migration. Preserve threshold-only clients and the existing restart model.

## Testing Decisions

Use the existing production-page Playwright fixtures and temporary SQLite
databases. Check visible results, accessible names, focus, authorized requests
and persisted outcomes. Include unsuccessful and interrupted actions. Compare
the same synthetic states at 1366 × 768, 390 × 844 and 1920 × 1080. Test keyboard
operation and 200% browser zoom on the main journeys. Limit horizontal scrolling
to genuinely wide content such as line items or technical details, with a visible
and keyboard-accessible way to reach the rest.

For Phase 18 reproduce the five cases before implementation. Compare steps
06, 07 and 11 against applicable Phase 0 and 7–17 evidence and matched
Phase 18 captures. Use the same disposable configuration and database
across restarts. Exercise the open tab as well as a new session.

For Phase 19 reproduce each case before implementation. Compare steps 06,
07 and 11 with applicable Phase 0 and 7–18 evidence and matched Phase 19
views. Verify preview accuracy against persisted rows, queue recovery
against request offsets and announcements, and admin feedback against
server reads and write counts. Use synthetic failures and separate tabs.

For Phase 20 reproduce each case and add failing browser tests before
implementation. Use disposable accounts, synthetic PDFs, temporary SQLite
and controlled failures or delays on local requests. Check actual request
order, visible selections, stored drafts, batch IDs, configuration versions,
audit events and keyboard focus. Compare equivalent Phase 0 and 7–19
screens with matched Phase 20 before and after views at all three sizes
and real 200% tab zoom. Document missing equivalents and repeat both
Phase 7 journeys at 100% and 200%.

For Phase 21 reproduce each finding on disposable data before implementation.
Distinguish rejection, interruption before delivery, a committed write
with a lost reply, a late commit and an unavailable verification read.
Compare visible plans with stored revisions, final decisions and request
counts. Compare report metrics, folder links and settings with authorized
reads. For steps 03, 05, 11 and 15 use applicable Phase 0 and 7–20 evidence,
the local post-Phase 20 review and matched Phase 21 captures at all three
widths and real 200% zoom. Repeat both role journeys at 100% and 200%.

For Phase 22 use `81e56fd` as the pre-fix baseline and `5327887` for
attribution. Control response order, observe focus events and count writes,
decisions, jobs, versions and audit events. Exercise sequential clients and
separate SQLite connections. Compare steps 03, 05, 07, 11 and 15 against
applicable Phase 0 and 7–21 evidence and fresh matched captures at all
three widths and actual 200% zoom. Repeat both Phase 7 journeys at 100%
and 200%. Include a full regression run and offline Windows package checks.

## Out of Scope

No new roles, destinations, workflow steps, providers, download capability,
automatic saves, background submissions, alert scopes or storage formats.
Keep existing API contracts except for the A11.2 settings safeguard,
A17.1 rejection of unusable timeouts and A22.2 timeout comparison on
review-gate updates. Limit Phase 17 behavior changes to
safe timeout handling, settings guidance, queue initialization and review
presentation. Preserve permissions, document validation, progress arithmetic,
retry policy, lock ownership, version assignment, cleanup, retention and audit records.
No standalone prototype work or redesign of the processing engine.

## Further Notes

The audit was an expert walkthrough with synthetic examples. It established
specific reproducible issues, without measuring user error rates or certifying
accessibility. The checklist records the evidence inventory and how to repeat
the checks without access to the original local screenshots.
