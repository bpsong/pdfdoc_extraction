# PRD — Admin usability for Pipeline and Review Forms

| Item | Decision |
| --- | --- |
| Status | Proposed for implementation · 16 December 2026 |
| Users | Administrators who configure pipelines and reusable review forms |
| Product | Production DocFlow AI web application and packaged Windows EXE |
| Basis | [Admin walkthrough and sample run](research-admin-invoice-line-items-2026-12-16.md) and the interactive invoice editor mockup |
| Delivery | [Implementation checklist and verification plan](tasks-admin-usability.md) |

**Only Admin → Pipeline and Admin → Review Forms change. The overall UI
architecture stays intact.** Both remain separate, equal entries under Admin.
A review form has its own identity, draft, history and publication lifecycle.
Multiple pipelines can use the same published form version. Each Review Gate
selects an exact published version independently.

## Problem Statement

An admin added a repeating invoice table to extraction. Pipeline validation
reported zero warnings while the selected form still offered only three
header fields. Recreating the table required entering five keys twice and
eight extra clicks to reopen collapsed sections. Saving reordered columns.
Returning from Review Forms selected a different pipeline. The revision shown
in the header disagreed with the draft being published.

The walkthrough also confirmed reuse. QA Qwen invoice approval and QA Local
invoice split both referenced QA invoice approval v1. Only QA Qwen moved to
v2. The existing dependency model and form usage query support this relationship.

## Solution

Keep the mockup's task list, focused properties panel, compact column editor,
compatibility notice, sample preview and release summary inside the existing
two pages. The mockup is a reference for controls and layout. Its app shell,
global navigation and combined workspace are excluded.

| Destination | What the user sees and can change |
| --- | --- |
| **Admin → Pipeline** | Pipeline identity and revision, Workflow, comparison with published version and pipeline release. Select a step to edit it. Review Gate shows a version picker, compatibility results and **Open in Review Forms**. |
| **Admin → Review Forms** | Searchable form library, independent creation and editing, optional **Use extraction fields**, operator preview, version history, **Used by** and form publication. Works without a pipeline. |

The mockup's embedded Review form tab becomes a link to the independent editor.
**Sync fields** opens a proposed comparison there. **Preview** identifies either
the exact published version or the proposed form draft. **Publish** opens a
summary for the current resource only. Simulated publication and the mockup's
hard stop for unsynchronised fields do not carry into production.

### Page layouts

These sketches show only the content area inside the current admin shell.
The two pages remain accessible directly from the same sidebar.

```text
Pipeline
  [Template A ▾]   Live v1   Draft r5       [Save draft] [Validate] [Publish]
  Workflow   Compare with published   History
  ──────────────────────────────────────────────────────────────────────────
  Steps                  Extract data
  1  Assign ID           Review Gate uses F v1 · Invoice items missing
  2  Extract data ✓      [Compare in Review Forms]
  3  CSV lookup
  4  Human review        Invoice items · Table                  [Add column]
  …                      Display name    Field key     Type       Required
                         Description     description   Text          ✓
                         Quantity        quantity      Number        –
                         Unit price      unit_price    Number        –
                         Line amount     line_amount   Number        ✓
```

```text
Review Forms
  [New form] [Import]    Form F    Draft r4     [Save] [Validate] [Publish]
  ──────────────────────────────────────────────────────────────────────────
  Form library           Fields   Preview   Used by (2)   History
  [Search forms]         [Use extraction fields]   [Add field]   [Add table]
  Form F ✓
  Form G                 Optional comparison · A / r5 / Extract data
                         + Invoice items · 4 columns     [Review additions]
                         [Cancel]                  [Apply to working form]
```

The comparison area appears only on request. It disappears on cancellation.
The form library and normal field controls work without comparison context.

### Reference journey

1. In Pipeline A, add **Invoice items** to extraction and save the draft. The
   selected gate still references form F v1. Show the missing table and four
   columns, alongside the existing server validation result.
2. Open Review Forms with F selected and A offered as a source. Show the
   current form draft, its base, the exact v1 dependency, and usage by A and B.
   The admin can also start here directly or create a separate form.
3. Compare, select additions, apply to the form draft, preview and validate.
   Publish F v2 explicitly. Both pipelines still use F v1.
4. Return to A at the same gate. Select F v2, save, revalidate, inspect the
   diff and publish A v2. B, existing documents, pending reviews and watch
   folder assignments keep their original versions.
5. As a regression check only, exercise the existing upload and review flow.
   A required lookup with no match still blocks. A matching case resumes once.

## User Stories

1. As an admin, I want to create a pipeline or review form independently so that I can prepare either first.
2. As an admin, I want to find every pipeline version using a form so that I understand the effect of a change.
3. As an admin, I want the full template identity and current revision visible so that I publish the intended draft.
4. As an admin, I want the selected step beside its settings so that I can work through a long pipeline without losing my place.
5. As an admin, I want consistent field terminology so that I can configure a repeating table without knowing provider types.
6. As an admin, I want each new child to open with focus so that I can add multiple columns by keyboard.
7. As an admin, I want to see the actual saved order before publishing so that I can anticipate what reviewers will see.
8. As an admin, I want to compare a gate with its actual published form so that I can spot values reviewers cannot see.
9. As an admin, I want to reuse selected extraction fields so that I avoid retyping keys or overwriting form customisations.
10. As an admin, I want to keep fields intentionally unique to one side so that specialised workflows remain valid.
11. As an admin, I want a safe sample preview so that I can test long descriptions and missing values before publication.
12. As an admin, I want to understand which actions save changes so that validation and comparison have predictable effects.
13. As an admin, I want separate publication confirmations so that I can upgrade one pipeline at a time.
14. As an admin, I want to recover from a stale draft or interrupted handoff so that I do not overwrite another edit or publish twice.
15. As an admin, I want to return to the correct pipeline and task after working in Review Forms so that I avoid changing another template.
16. As a release maintainer, I want proof from the packaged Windows app so that I know the installed build contains the working UI.

## Implementation Decisions

### R0 — Scope boundary

Keep existing production templates, routes, page controllers, rendering stack,
app shell, sidebar, permissions and API contracts. Limit new behaviour and
styles to these two editors. Use existing reads for advisory comparisons and
the existing versioned write paths for deliberate saves and publication.
No new application route, global state store, backend service, schema format,
database migration or shared UI framework is required. If the current API
cannot safely describe a field, show “Unable to compare” and offer the existing
manual path. Tests, documentation and the normal CSS build support these changes.

### R1 — Independent navigation and version ownership

- Preserve both current destinations, direct links, permissions and standalone
  create, import, edit, export, validate, history and publish paths. A form may
  have zero, one or many consumers. No required pipeline picker or owner field.
- **Used by** groups published dependencies by pipeline identity and expands
  to pipeline version, task key, form version and lifecycle status. Distinguish
  unique pipeline count from historical task references. Show zero and
  unavailable states separately. A draft comparison is never counted as usage.
- Link by stable IDs. Restore the original template and step after a round trip.
  Resolve context afresh, ignore obsolete responses and handle unavailable
  targets explicitly. Never silently select the first template on return.
  Protect unsaved work with save, discard or stay. Keep configuration contents,
  credentials and document data out of navigation state.

### R2 — Pipeline workspace and accurate state

- Put the selected task's properties alongside the ordered steps. Stack them
  with a step selector and return link on narrow screens. Keep save, validation,
  comparison and publication reachable while editing. Show full identity,
  live version, draft revision, enabled count and unsaved state.
- Keep task creation, ordering, duplication, removal, enablement, failure policy,
  provider-specific controls, advanced parameters, YAML preview, lifecycle,
  archive and separate cleanup safeguards reachable. Preserve the published
  comparison and diff.
- Derive revision displays from the same accepted save response. Identify writes
  with **Save and validate** or **Save and compare** when applicable. A failed
  save stops the dependent action. Invalidate stale validation on edit. Preserve
  local input on conflicts and require explicit reconciliation before retry.

### R3 — Common field controls and display order

- Offer Text, Number, Integer, Yes/No, Group, List and Table where supported.
  Keep precise native type, optionality, aliases, choices, normalisation,
  guidance and advanced settings available. Preserve each provider's supported
  structures and existing defaults. All editor features are document-neutral.
  Read names, groups, column types, optionality and extraction structure from
  configuration. The invoice is a test example only. For a legal contract,
  the same workflow must handle parties, terms and repeating obligations.
  Preview samples depend on field types and optionality, never key names.
- **Add column** opens one nested editor and focuses its key. Keep ancestors
  expanded across edits, validation and errors. Generate an editable label
  until the user customises it. Label key, type, required, position and actions.
  Support keyboard reordering. Four additions require zero parent reopens.
- Keep the technical keys independent of labels. Preserve duplicate checks,
  deletion safeguards, rule references and unknown supported metadata.
  Never silently convert an object, scalar list or table into another shape.
- Retain existing Move controls. Show the order returned by the server after
  saving, flag any difference from the working order and use saved order in
  the published-version preview. Label unsaved previews as provisional.
  Canonical storage sorts mapping keys. Do not promise persistent custom
  review order or introduce order metadata. Keep GLM schema position separate
  because it affects provider input. Leave its values untouched by UI layout.

### R4 — Advisory compatibility and safe field reuse

For each gate, compare declared outputs of enabled upstream steps with the
**exact selected published version**. Compare a candidate draft separately.
Use complete paths such as `line_items[].unit_price`. Preserve the existing
server checks, including the opposite-direction check for unsupported form
fields and the eligibility of upstream lookup returns.

| Situation | Presentation and action |
| --- | --- |
| Existing invalid task, secret alias, form dependency, rule or lookup contract | Retain current server severity and publication decision. Link to the affected control. |
| Extraction-only field, missing child, type, shape or required discrepancy | New advisory with path, source, target version and suggested correction. No additional release veto. |
| Newer form version exists | Show as available. Require explicit selection. |
| Custom, ambiguous or unavailable source | Mark coverage unknown. Allow manual configuration. Never claim full coverage. |
| Compatible candidate draft, gate still pinned to v1 | Show both results. Keep the pinned warning until a compatible published version is selected and checked. |

- In Review Forms, choose a saved pipeline draft revision or immutable pipeline
  version and extraction step. Offer a comparison against the current target
  draft, including when that draft has advanced beyond the gate's version.
  Allow a new independent target. Never start from a stale copy of the pin.
- Match by key and parent path. Suggest safe additions only. Copy labels and
  required settings for new fields, subject to explicit review. Preserve
  existing help, defaults, custom labels, read-only settings, rules and
  unrelated fields. Show conflicts side by side. Require manual resolution
  of ambiguous types, renames and incompatible structures. Never infer deletion.
- Apply only selected additions to the working form. A second application
  produces no duplicates. Cancel makes no change. Recheck source and target
  revisions before applying or saving. No background sync, automatic
  publication, bulk upgrades or write back to the extractor.

### R5 — Preview and separate release decisions

- Provide an admin-only approximation inside Review Forms using synthetic
  values, long descriptions, optional blanks and multiple rows. Identify the
  draft or published version and sample data. Verify field names, types and
  ordering against the existing reviewer experience. Never load a live review
  controller. Preview creates no upload, provider call, review claim, register
  access, business artifact or workflow transition.
- Show the resource name, stable key, draft revision, base version, proposed
  changes and affected dependencies before publication. On the pipeline
  summary show each gate's exact form and version, existing blockers,
  advisories, enabled steps and assignment impact.
- Publish through the existing independent versioned operations with expected
  revisions. Use returned IDs and revisions. Prevent duplicate submission.
  On timeout reload version history and reconcile before retry. If the form
  succeeds and pipeline publication fails, show the available form version,
  retain the previous live pipeline and resume at the failed step.

## Testing Decisions

Test observable results at the browser, authenticated API, persistence,
offline workflow and packaged Windows boundaries. Reuse versioning,
schema editor, review continuation, business validation and lookup tests.
Use synthetic data, temporary SQLite databases and deterministic provider
responses. Record failures and baseline differences separately.

| Acceptance ID | Release criterion |
| --- | --- |
| A1 | Open Review Forms directly, create an unused form, then share F v1 between A and B. Usage and history distinguish both pipelines and their versions. |
| A2 | At 1082 × 1025 and 1366 × 768, identify the selected template, edit step two of nine and save without returning to the top. Every revision indicator agrees immediately. |
| A3 | Add Description, Quantity, Unit price and Line amount by keyboard. No parent reopens, duplicate entries or retyping of keys during reuse. Reload and verify that the saved preview reflects actual field order, including any canonical reordering. |
| A4 | Start with three matching header fields. Detect one missing table and four children. Compare a draft, cancel, apply twice, preserve custom rules and verify the pinned warning remains. |
| A5 | Publish F v2 alone, then upgrade only A. Verify B, bindings, previously accepted documents and reviews retain exact IDs. Exercise stale saves, lost responses and partial failure. |
| A6 | Preview is isolated. In real review, a missing required match stays blocked even after revalidation. A matching synthetic case completes, resumes once and produces the expected outputs. |
| A7 | At narrow widths and 200% zoom both editors remain reachable by keyboard without page-level horizontal scrolling, focus loss or obscured errors. Operator access to admin actions remains denied. |
| A8 | Existing configurations without optional changes retain their validation outcomes, execution, review policies, outputs and hashes. All prior admin capabilities remain reachable. |
| A9 | A clean packaged Windows build passes offline startup and restart checks plus the two-editor Edge smoke scenario in the checklist. Record build hash and sanitised evidence. |
| A10 | Navigation labels, order, active state, URLs and layout outside both editors match the baseline. No form is embedded in Pipeline. No other screen acquires editor controls, scripts or styling. |

## Out of Scope

No redesign of the shell, navigation, Upload, Review Queue, Human Review,
Watch Folders, Task Catalog, Validation, reporting or any other node. Operator
table scrolling, CSV messages and persistent review order remain documented
follow-up observations outside this release. Existing workflows on these
screens are regression targets only.

No change to task execution, provider prompts or limits, task approval, retry
or error contracts, storage, archive, workflow scheduling, authentication or
role policy. No mandatory invoice fields for other forms, automatic arithmetic,
lookup bypass, automatic register edits, new notification service, forced
migration, or replacement of the production UI with the prototype.

## Further Notes

Ship layout fixes independently of field reuse and release guidance.
Keep existing manual editing and version selection available throughout.
The [implementation plan](tasks-admin-usability.md) defines verification,
packaging and recovery. Changes to runtime policy require separate review.
