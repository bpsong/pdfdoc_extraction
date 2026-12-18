# Admin acceptance test in Edge — 16 December 2026

**Recommendation — hold the general rollout.** Field reuse and explicit
version selection worked. An upgrading admin could still encounter inactive
controls, an obstructed form or a missed version mismatch.

## Test conditions

I used the signed-in test administrator in a visible Microsoft Edge window
at 1082 × 1025, the dimensions from the [original walkthrough](research-admin-invoice-line-items-2026-12-16.md).
I used the existing Edge profile and the usual loopback address. The test
EXE matched the Phase 4 SHA-256
`37961259E154F219079161C2FE38FA6AAB41D12F27CD698CAE92B7C2593272FF`.
The test database started from the original published v1 definitions of
QA Qwen invoice approval and QA invoice approval. It contained one pipeline
and one form. Their identifiers and draft revision numbers were local to the
test. We used a separate copy of the lookup register and separate output
paths. The installed app, its published versions and its documents were
left in place.

## Results against the original six concerns

| Concern | Result in Edge |
| --- | --- |
| 1. Missing review fields | **Partial.** Step 4 correctly listed the table and its four missing children against form v1. Validation at step 2 still showed “0 blocking, 0 warnings” and a ready-to-publish message. The confirmation opened at the bottom of a long diff, out of sight of the advisory. I cancelled this first confirmation. |
| 2. Repeated manual column entry | **Core issue resolved.** In an unsaved test table I added Description, Quantity, Unit price and Line amount separately. All four keys were focused for entry, labels were generated and the parent stayed open. Add column sits above the expanded fields. I had to scroll back for columns three and four. I reloaded without saving this trial. |
| 3. Reuse without retyping | **Passed after a hard refresh.** The linked form compared against saved pipeline r3. One selection brought across the table, both required fields and both optional numbers, preserving all three headers. Apply became disabled and Undo was available. The preview showed two examples, wrapped text and blanks. Extraction still uses “List of objects” and “List[Any]” where the form uses “Table”. |
| 4. Preserve display order | **Unresolved by design.** I moved Line Amount down twice to match the source. Save and validate changed the order to Description, Line Amount, Quantity, Unit Price. The form reported that the server sorted the keys. The notice improves visibility but does not preserve order. |
| 5. Fit the original window | **Partial.** Pipeline name, step jump and sticky actions were usable. The form header became a tall column of individual characters with Return to pipeline present. Both panels had to be collapsed for comfortable editing. |
| 6. Save and publication handoff | **Core flow passed.** Pipeline r2 → r3 and r3 → r4 matched across the header, sticky bar and draft panel. The form explicitly offered Save and validate, then showed r3. Its confirmation named the affected pipeline and explained the v1 pin. Return to pipeline restored step 4 and offered v2. The picker still uses a key and short hash. |

## Priorities before rollout

1. **Load consistent assets after upgrades.** On first entry, Hide library
   and Refresh comparison had no visible effect. Pipeline, Source and
   Extraction task were blank and Return to pipeline was absent. Ctrl+R did
   not help. Ctrl+Shift+R restored all four controls. Stale modules are the
   likely cause. The entry point and its imports still use the same
   `generic-rules-1` URL tag. Version the complete module graph and test an
   actual upgrade with a previously used profile, without clearing the cache.
2. **Make the form header responsive to its available width.** Open from
   the review gate with navigation and the library visible. Save draft was
   clipped. Hide the library and start editing. The longer unsaved action
   labels squeezed the title and status into a sticky header about 720 pixels
   tall. Place the identity and actions on separate rows, wrap the actions
   and turn off sticky positioning when it obscures the field in focus.
   Test linked and standalone forms, saved and unsaved states and both panels.
3. **Keep the comparison in view before publishing.** Put a plain-language
   count of review differences beside the validation result at every step.
   Start the dialog at the summary, keep the selected version visible and
   collapse the technical diff by default. Let admins jump to the affected
   gate. Keep existing server validation and publication rules.
4. **Reduce avoidable scrolling.** Keep Add column near the last column,
   show the count on collapsed tables, use consistent table terminology,
   and preserve Tab focus when an extraction key changes. During the rename
   I lost my place and had to return to the field. In the row drawer Close
   and Remove wrapped in the middle of the words.
5. **Make ordering limits clear before editing.** Explain the saved order
   beside Move up and Move down. Durable display order across the operator
   screen needs a separate design decision beyond these two admin pages.

## Publication evidence

Publishing form v2 left the review gate on v1. Selecting v2 explicitly
removed all five invoice differences. The optional department from the CSV
lookup was still absent from the form, as in the original configuration.
I left it unchanged. After publishing the pipeline, Upload & Process offered
QA Qwen v2 and Processing Overview confirmed that version for the sample.
A read-only comparison confirmed the same nine task keys in the same order,
an identical Qwen extraction configuration, and the same four column keys,
labels, types and required flags as the original v2 run.

## Stock invoice outcome

I uploaded one sample stock invoice in Edge. The local
`qwen3.5:9b-q4_K_M` model ran through the configured GLM-OCR task. The
one-page PDF reached mandatory review with one editable product row.
The invoice date, number and total matched. The microwave description
included the category and product code. Quantity, unit price and
line amount matched the source. Shipping was included in the
total and did not create another product row.

The admin sample displayed all four columns and wrapped long text. At
the same window size the actual review pane clipped the description and
required horizontal scrolling to see Unit Price, hiding Description and
Line Amount. A preview at the operator pane width would expose this earlier.
Changing the operator screen remains outside this admin-only assessment.

Revalidate preserved the required CSV no-match for the sample invoice. The
department remained pending and Complete Review stayed disabled. I released
the claim. Read-only checks confirmed three completed tasks, a paused review
gate, one pending review, an unchanged register and empty approval, export
and archive folders. No downstream approval, storage or archive actions
were tested. The disposable supervisor shut down and released port 8765.

This was one real invoice and an admin walkthrough. The earlier automated
checks covered multiple consumers in a clean browser profile. They did
not establish that an upgraded profile loads consistently or that the
linked editor remains usable with unsaved changes at this window size.
