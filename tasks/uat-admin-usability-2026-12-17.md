# Phase 5 admin acceptance test in Edge — 17–18 December 2026

**Recommendation — accept the core admin workflow with follow-up fixes.**
The three main Phase 4 problems did not recur in this walkthrough. The
upgraded editors worked on first entry, the linked header remained usable,
and the publication warning was visible before confirmation. Prioritise
nested field navigation before broader rollout. Custom display order remains
unsupported. The separate operator pane still needs horizontal scrolling.

## Conditions

I used Microsoft Edge in the existing Personal profile at 1082 × 1025 on
the normal loopback address, without clearing the cache or using a hard
refresh. The test executable matched the [Phase 5 release](tasks-admin-usability.md#phase-5-release-verification--17-december-2026)
SHA-256 `6B41A23B01418EB39867FF485D1C5A87A2344291C290A8F9391C4B92FEF0EFD5`.
The [Phase 4 walkthrough](uat-admin-usability-2026-12-16.md) supplied the
baseline. The test started with its original published v1 definitions,
a separate database, a copy of the reference CSV and isolated output paths.
The test used one admin, one form and one pipeline. The earlier packaged
test covered two pipelines sharing one form.

## Admin acceptance results

| Check | Observed result |
| --- | --- |
| Load upgraded controls | **Passed.** Hide library and Return to pipeline worked. The linked comparison populated QA Qwen invoice approval, saved draft r3 and the extraction task. Refresh comparison reloaded the list. It cleared my outstanding selection without explanation. |
| Fit the linked form | **Passed for the header.** With both panels visible the title, revision and all actions were readable. The unsaved header occupied about 172 pixels. Hiding the library reduced it to about 132 pixels. The small library badge still wrapped “active” onto two lines. |
| Show differences before publication | **Passed.** One existing Department difference became six at extraction step 2. Save and validate showed zero server warnings and six separate advisories. The dialog started at the summary with the selected v1, all missing paths and a collapsed technical diff. I cancelled and used View step 4 to reach the correct gate. |
| Edit extraction | **Passed.** Table (list of objects) was identifiable. Tab moved to Alias after renaming the table key and to Type after renaming each column. Close and Remove fit. Four columns were present on Done. The schema drawer still takes a downward scroll for the fourth column. |
| Enter columns manually | **Improved.** In an unsaved trial each new key was selected and its label generated. Add next column kept me moving downward. Expanded fields still occupied much of the page. The badge counted up to four. I reloaded only this trial after Edge warned about unsaved edits. |
| Reuse and preview | **Passed.** One selection added the table and all four columns, retaining three header fields. Undo restored saved r2. I applied the selection again. The preview showed all four columns, two sample rows, wrapped text and missing optional values. |
| Save order | **Disclosure passed. Custom order remains unsupported.** Move down twice put Line Amount last in the preview. The adjacent note warned that saving sorts keys. Save and validate returned Line Amount to second place and explained why. |
| Independent publication | **Passed.** Publishing form v2 left the gate on v1. Return restored step 4 and showed v2 as available. Both options displayed the form name, key, version and short hash. Choosing v2 cleared the five item differences. The optional Department output stayed absent as in the baseline. I validated r4 and published pipeline v2. Upload and Processing Overview both showed v2. |

## Invoice and restart verification

I submitted the same sample stock invoice once through Upload & Process.
The pipeline had the same nine steps in the same order and the same local
Qwen extraction settings as the Phase 4 run. I verified the published
definitions against the earlier test database. All review fields, types,
labels and required flags matched. I omitted the optional table help
sentence about comparing rows and adding missing items. The new installation
used its own output paths and form version ID.

The local `qwen3.5:9b-q4_K_M` extraction task completed in 186 seconds,
compared with 52 seconds in the earlier test. Each timing is for one run.
The cause of the difference is undetermined.

| Source PDF | Phase 5 review |
| --- | --- |
| Invoice header | Number and date matched |
| Product description | One editable row. Description also included the printed category and product code |
| Quantity and unit price | Both matched, as did the line amount |
| Shipping and total | Total matched. Shipping did not create an extra product row |

After the PC restart I reopened the same isolated EXE and existing review
in Edge on 18 December. The queue offered the same item for claim. I
reclaimed it, compared the fields against the PDF and chose **Revalidate**
without editing the values. The required CSV match on the invoice number
still failed. Department stayed pending and **Complete Review** stayed
disabled. The optional Department field advisory in the editor is distinct
from the required lookup rule in the workflow.

I released the claim and signed out. Read-only SQLite checks confirmed one
pending, unassigned review using form v2 and pipeline v2, three completed
tasks and a paused review gate. The database integrity check passed, the
reference register matched the original test copy byte for byte and the
approval, export and archive directories were empty. No approval or
downstream processing was tested. The isolated supervisor shut down and
released port 8765. The installed application and its data were left alone.

**Operator view.** At the same window size, the admin sample displayed all
four columns and wrapped the description. The live review pane clipped the
description. Scrolling right to see Unit Price hid Description and Line
Amount. A narrow preview in Review Forms would let an admin see this
constraint before publication. Changing Human Review is outside this scope.

## Remaining admin work

1. **Fix nested field navigation.** With Invoice items collapsed, selecting
   Line Amount in the linked form or searching for Unit Price and clicking
   the result in standalone Review Forms left the target hidden. With the
   table expanded, the jump positioned the heading and key behind the sticky
   header. I had to scroll up. The outline click handler in
   `web/static/js/schema-editor/controller.js` opens the selected row only
   and scrolls the row to the top. Expand all enclosing groups first and
   allow for the measured header height on the row itself. Test both entry
   paths with the library open and closed.
2. **Clarify Refresh comparison.** Show that the source was reloaded and
   explain when selections need to be made again. Keep a selected path
   only when the revision and proposed change are still identical.
3. **Reduce scrolling.** Consider a compact column editor with advanced
   options collapsed. Keep the full status badge on one line. The lookup
   advisory and missing table children could be grouped by source.

Durable custom order would require a separate decision about storage and
the operator view. Keep that decision separate from the admin layout fixes.

## Verification record

The test used the installed Edge browser, the packaged EXE, and read-only
checks of the two test databases. Only this report and the follow-up list in
`tasks/tasks-admin-usability.md` were edited for the assessment. All 17
documentation structure tests passed with one AnyIO deprecation warning.
The full suite and Pyright were not rerun for this documentation-only update.

```powershell
Get-FileHash build/suzanne-uat-phase5/DocFlow.exe -Algorithm SHA256
.\.venv\Scripts\python.exe -m pytest -q --tb=short -p no:cacheprovider test/tools/test_documentation_structure.py
```
