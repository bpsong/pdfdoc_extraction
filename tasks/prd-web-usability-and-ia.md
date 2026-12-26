# PRD — DocFlow web usability and information architecture

| Item | Decision |
| --- | --- |
| Status | Phases 0–10 complete · [Go for GitHub main](uat-web-usability-and-ia-phase10.md) · 26 December 2026 |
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
  explicitly. Any new server-side concurrency contract requires separate scope.

## Testing Decisions

Use the existing production-page Playwright fixtures and temporary SQLite
databases. Check visible results, accessible names, focus, authorized requests
and persisted outcomes. Include unsuccessful and interrupted actions. Compare
the same synthetic states at 1366 × 768, 390 × 844 and 1920 × 1080. Test keyboard
operation and 200% browser zoom on the main journeys. Limit horizontal scrolling
to genuinely wide content such as line items or technical details, with a visible
and keyboard-accessible way to reach the rest.

## Out of Scope

No new roles, destinations, workflow steps, providers, download capability,
automatic saves, background submissions, alert scopes or storage formats.
No changes to permissions, APIs, validation rules, progress arithmetic, retry
policy, review locks, version assignment, cleanup, retention or audit records.
No standalone prototype work or redesign of the processing engine.

## Further Notes

The audit was an expert walkthrough with synthetic examples. It established
specific reproducible issues, without measuring user error rates or certifying
accessibility. The checklist records the evidence inventory and how to repeat
the checks without access to the original local screenshots.
