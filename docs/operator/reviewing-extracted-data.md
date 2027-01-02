# Review extracted information

Open **Review Queue** when a document needs checking. A claim reserves it for you. Compare the form with the PDF, correct any values you can verify, and click **Complete Review** once you have checked the required fields.

## Worked correction

The PDF shows an invoice total of `1,250.00`, but extraction shows `125.00`.
Claim the review, check that this is the final total rather than subtotal,
and enter `1250.00` in the amount control. Preview Diff should show only the
intended correction and any other deliberate edits. Save Draft if more work
remains, or complete after checking the remaining required fields and rows.
After processing finishes, verify the Final Value and the required export.
The source PDF remains unchanged.

![Use Save Draft to keep unfinished work. Complete Review submits your checked values.](assets/review-buttons.png)

**Claimed until** tells you who has editing access and when it ends. The status
beside the actions tracks field changes separately. **No changes** means you
have no edits to save. **Unsaved changes** means the current entries differ
from the last loaded or saved values. Undoing your edits restores the previous
status. **Preview Diff** compares **Original** with **Your change**. Neither
preview nor **Revalidate** saves anything. If you edit a field while a preview
is loading, choose **Preview Diff** again to compare your latest values.

Wait for **Saving draft…** to change to **Draft saved**. If you edit a field
while a save is in progress, the newer edit still needs saving. This includes
returning to the original amount. Check for **Unsaved changes** after the reply
and save again to keep the value on screen. If you see
**Save failed**, keep the page open and follow the guidance in the form.
Restoring every field to its last saved or original value clears a temporary
save error. If the claim changed, check who holds it before retrying.
A saved draft leaves processing paused. You can continue typing while
**Saving draft…** is visible. If you submitted 72 and finish typing 75
while the reply arrives, the draft still holds 72. Check **Unsaved changes**
and choose **Save Draft** again to store 75.

**If Save Draft times out or the connection drops**, keep the tab open while
**Checking draft…** appears. The app checks your claim and the saved draft.
For example, you might change 72 back to 70 while the server saves 72.
If the stored amount differs, check the value on screen and choose
**Save Draft** again only if you want to keep your edit.

![Recovery notice showing a stored invoice amount of 72](assets/review-draft-recovery.png)

If you see **Check draft**, keep the tab open. Editing and submission
are blocked until the saved draft and your claim can be verified.

1. Under **Your edits · Read only**, use Tab and Shift+Tab to move between
   values. Check the field name and row number.
2. Press Ctrl+A and Ctrl+C on each value you need. Paste it into an
   approved secure location before copying another. **Empty** means you
   cleared the field. Keep that field blank when restoring the correction.
3. Reload, verify ownership and compare the stored draft before reapplying
   any missing edits. Contact support if you cannot verify either.

![Selected supplier correction and quantity for row 1](assets/review-copy.png)

**Added or removed rows.** Copy the row change as well as the field values
you need. **Original row** refers to the last verified form. **Submitted
row** refers to a row sent in the interrupted save. **Current row** uses
the order on screen. Removing the last row shows **Table cleared**. A
blank cell shows **Empty**. A removal summary omits the deleted values.

![Read-only Line items recovery after removing the first row and adding a replacement](assets/row-recovery.png)

These entries describe local actions. A delayed save can still finish.
Compare the reopened rows with your notes before making any changes so
you avoid removing a different row or adding the same item twice.

If you choose **Sign out** with unsaved edits, **Stay** or Escape keeps
the review open and returns keyboard focus to **Sign out**.

## Open and claim a review

1. Click **Review Queue**. **Needs review** contains outstanding decisions;
   **History** contains completed ones.
2. Use **Pipelines** and **Search documents** to narrow the list. Check the
   filename and pipeline, especially when similar documents appear.
3. Use the ownership filters below to find available work or return to your item.
4. Click **Claim & review** under the document name for an available extraction review, or
   **Continue review** for your existing claim. If you open **View**, click
   **Claim** before editing when it is offered. A claim temporarily reserves
   the item for the signed-in account.
5. Check the source PDF and the form's reason for review. For an item marked
   **Manual split**, use [the separate split procedure](manual-splitting.md).

![Review Queue filters for outstanding, completed and claimed items](assets/queue-filters.png)

**Status** switches between outstanding work and history. **Ownership** applies to outstanding work. Returning from an item in the same tab restores your filters and refreshes claims. Use **Clear filters** to show all outstanding work again.

Choose **Needs review** for outstanding work. **Unclaimed** shows items available to pick up.

| Queue control | How to use it |
| --- | --- |
| **All active** | See outstanding items regardless of ownership. |
| **Unclaimed** | Find work available to claim. Expired claims become available again. |
| **Claimed by this account** | Return to an item claimed by your signed-in account. |
| **Claimed by other accounts** | Inspect work reserved by another account; do not assume it is available to edit. |
| **History** | Inspect completed reviews and split plans; it is not the unfinished-work list. |
| Column heading buttons | Sort by Document, Pipeline, Fields to check, Review signal, Queued at or Status; click again to change direction. |
| **Rows per page**, **Previous**, **Next** | Fresh visits use the configured size, normally 25, up to 100. Choose a different size to start at page one. Returning from a review restores your selection and filters. Sorting applies to all matching items. |
| **Refresh**, or **Retry** beside a load error | Reload queue information. This does not restart document processing. |

Use Enter or Space on **Next** or **Previous**. The queue announces the new
range. When you reach the first or last page and the button becomes
unavailable, focus moves to **Rows per page**. Press Tab to reach the
available page button or Shift+Tab to return to the results.

If **Next** fails, the footer keeps the last range you saw. For example,
if it still shows 1–10 and the error names 11–20, choose **Retry** or
**Next** to load 11–20. **Previous** works the same way going back.
After a keyboard retry, listen for the new range. Focus moves to
**Rows per page** unless you have already moved elsewhere.

![Failed request for rows 11–13 with Retry above the last loaded range](assets/queue-retry.png)

Changing a filter, search, sort order or page size starts a new list.
If that read fails, check the selections beside **Retry**. Dashes mean
the counts are unavailable. Choose **Retry** to load the first page.
For example, after changing from 25 to 10 rows, wait for **1–10** before
using **Next**. When returning from a review, Retry loads the page you left.

![Failed change to 10 rows with Retry and both page buttons disabled](assets/queue-query-retry.png)

**Fields to check** summarises why the item needs attention; open it for the
full form. **Review signal** shows extraction confidence or missing confidence.
For Manual split it says **Manual task** and shows a page count, because that
decision is about boundaries rather than extraction confidence.

Claims identify accounts, not individual people. If colleagues share the
operator login, **Claimed by this account** can include their work too. Coordinate your
items and avoid editing the same document in several tabs or computers.

## Check and correct the form

1. Confirm the document name. Compare the source PDF with **Review Fields**.
   Scroll the PDF and form independently. Drag their divider to make room, or
   focus the divider and use Left/Right arrow keys. On smaller screens the panes
   appear one above the other.
2. Read field help and required/read-only markers. Correct permitted values
   against the actual document, including fields that look plausible at first.
3. Click or use the keyboard to focus a field to locate supporting evidence in the PDF, when
   available. Use PDF previous/next page controls, page number and zoom to
   inspect surrounding content. **Open** opens the source PDF separately when
   available. See the source-display explanation below.
4. Check grouped fields and every repeating row, including tables continued
   onto another page. An apparently correct header does not confirm its lines.
5. Click **Preview Diff** to inspect proposed corrections against original
   extraction. Check that you did not accidentally change another value.
6. **Save Draft** for unfinished work, or **Complete Review** only when the
   required checks are complete. Follow any validation/error message.

### Enter the right kind of value

| Control | What to check |
| --- | --- |
| Text | Preserve reference spelling, leading zeros and meaningful punctuation. A multiline box is useful for long addresses/descriptions. |
| Number or amount | Enter the numeric value, including the correct sign and decimal places; keep currency words/symbols in their own field where provided. Do not calculate a replacement for a missing printed amount unless your agreed process requires it. |
| Whole number | Use a whole-number quantity. Ask your administrator if the form cannot accept a valid fractional quantity. |
| Date | Use the date picker for the correct printed date, distinguishing issue date from due date. If the extracted date is blank or ambiguous, check the PDF rather than guessing the day/month order. |
| Date and time | Use the date/time control and your agreed time convention; ask when the source is ambiguous. |
| Choice list | Choose an available valid choice. Ask your administrator if a legitimate source value is absent instead of choosing the nearest option. |
| Yes/no | Distinguish false from missing/unknown. Do not assume a prefilled value is evidence from the document. |
| Required | A blank value can prevent completion. If the fact is absent from the PDF, request guidance; do not invent it. |
| Read only | You cannot correct the value through that control. Report an incorrect read-only value. |

When the form asks for a whole number, a value such as **3.5** stays
visible and unsaved. Save Draft, Complete Review, Preview Diff and
Revalidate return you to the field. Check the row number against the PDF.
If the source really shows a fraction, ask the administrator to check the
form before proceeding. Never round a quantity to get past the warning.
Decimal fields such as Unit price still accept **4.75**.

If Quantity says **Use at most 9007199254740991**, check the digits against
the PDF. This is the largest whole number the browser can handle reliably
in this field. The form may specify a smaller limit. If the printed value
exceeds the limit, ask the form owner for help. Keep all original digits.

![Quantity in row 1 requires a whole number while the unit price retains its decimal places](assets/quantity-error.png)

**Check the price before saving.** If Unit price allows two decimal
places, entering **4.759** leaves the original digits visible. Changing
**Source** keeps your edits. Check the PDF before correcting the price.
If the printed value needs more places than the form allows, ask the form
owner for guidance. **Preview Diff** shows changed numeric cells by row
and column so you can check both prices before completing the review.

![Preview of the original and corrected quantity and unit price in row 1](assets/price-preview.png)

If a number is unfinished, finish typing or deliberately clear it before
adding or removing rows. The browser may hide the digits of an incomplete
number from the recovery list. If you see **Unfinished number**, check
the original control before leaving the page.

### Check repeating lists and tables

Use **Add** for a repeated simple value, such as another serial number, and
**Remove** to remove a mistaken item when permitted. For a table, **Add Row**
creates another row and **Remove** removes the selected row. Verify which row
you are changing before removing it, then use Preview Diff to check the result.
These changes affect review values, not the PDF pages.

In **Preview Diff**, check the values below the count. Replacing **urgent**
with **standard** leaves one tag on each side. **Tags · Item 1** shows
what changed. **Not present** indicates a new position and **Empty** means
a cell or item has no value. When the count changes, check the resulting
list in order. If the first tag is removed, the second moves up.
**Position no longer present** refers to the old slot. The tag may still
appear earlier in the list.

When removing an invoice line, check the **resulting Line items** in
**Your change**. Two lines may have the same quantity and price. If the
form shows a read-only SKU, use it to verify which line remains. In this
example removing ABC leaves XYZ with quantity 2 and unit price 4.50.

![Preview Diff shows XYZ as the remaining line](assets/line-item-result.png)

If you remove ABC and add a line with the same quantity and price, both
columns still say **2 items**. Compare the numbered lines. XYZ is now
first, and **SKU: Empty** means the new second line has no identifier.
Close the preview and correct any unexpected replacement before saving.

![Original lines ABC and XYZ compared with XYZ and a blank SKU](assets/line-replacement.png)

**Add** and **Add Row** move keyboard focus to the first editable field
in the new entry. **Remove** moves focus to the next entry, the previous
one at the end, or the add button when the list is empty.

![Removing urgent keeps standard in the first position](assets/tag-removal.png)

![Tags item 1 changed from urgent to standard while the count stayed at one](assets/tag-preview.png)

Check descriptions, quantities, unit prices and any printed distinguishing
references against the source. Preserve legitimate repeated items even when
their descriptions and prices match. Check for omitted continuation rows and
duplicate headings interpreted as items. If row controls are disabled, check
your claim and the configured editing permissions; ask your administrator if the form
does not permit a correction your process needs.

### Understand Source and confidence

The **Source** selector controls the original extracted values displayed beside
your current edits. It does not replace the PDF:

- **Review only** shows source values for fields needing attention or with changes.
- **All** shows source values for individual fields.
- **Hidden** reduces those source-value displays; the PDF remains available.

**Show source value** reveals a field's original extracted value when hidden.
That value came from the machine; it is not automatically verified truth.
Selecting/focusing the field can also navigate to PDF evidence. Some methods
provide precise highlights, some provide only a page, and others show diagnostic
citations. A page link or diagnostic citation does not prove the value is right;
read the PDF, including adjacent labels and rows.

Confidence describes the original machine result. The display bands are High
(90% and above), Medium (70% to below 90%) and Low (below 70%); these bands are
not necessarily your administrator's review thresholds. For example, a field at 86%
needs review under a 90% rule. GLM-OCR and LiteParse supply no numeric score;
their values still need checking. Do not treat **Missing confidence** as zero
accuracy or as a reason to skip the item.

For the LiteParse invoice pilot, compare the quantity, unit of measure,
unit price and line total against the same row in the PDF. The live smoke
test found a quantity that matched the printed unit price and a blank
unit price even though the invoice header and line total were correct.
Correct both values before completing review.

## Save progress, complete or hand over

Configured date checks compare calendar dates, for example that a due date is
on or after the invoice date. Use the date picker or your browser's displayed
date order; saved dates use `YYYY-MM-DD`. Conditional checks
can require a purchase order number when the corresponding indicator is True.
**Not applicable** means that condition does not match the current values;
**Disabled** means the administrator turned the rule off. **Cannot evaluate**
means an input is missing or invalid. None of these statuses corrects a value.
Check the PDF, supply only supported facts, and **Revalidate** after changes.

| Action | Result |
| --- | --- |
| **Preview Diff** | Compares proposed values with original extraction. It does not save or complete review. |
| **Save Draft** | Saves permitted corrections and keeps processing waiting for review. Wait for Draft saved before leaving. |
| **Complete Review** | Submits checked values and allows processing to continue. |
| **Release** | Returns unfinished work to the queue. Save the draft first if the next reviewer should receive your corrections. |
| **Back to Queue** | Navigation only; do not rely on it to save edits or release the claim. |

If you try to leave with unsaved work, choose **Stay** to keep editing.
**Discard and leave** drops local edits and follows your link. Your claim
remains in place until released or expired. **Discard and release** drops
local edits and returns the item to the queue. Previously saved corrections
remain. While **Releasing review…** is shown, editing and submission are
disabled. If release fails and you still hold the claim, save or retry.
If you see **Check claim**, the release may already have succeeded. Use
Tab or Shift+Tab to reach any corrections under **Your edits · Read only**.
Press Ctrl+A then Ctrl+C on each value you need and paste it into an
approved secure location. Reload and confirm ownership before editing
again. A completed release keeps only the previously saved draft.

![Keyboard instructions when a release cannot be confirmed](assets/release-instructions.png)

![Releasing review with Release, Save Draft and Complete Review unavailable](assets/review-releasing.png)

Your browser may warn on reload or close. Choose to stay to keep editing.

After **Complete Review**, the button shows **Saving review…** and a message
shows **Saving review and queuing processing…**. Keep the page open until the
queue appears. If a validation message identifies a field, correct it before
submitting again.

### If the completion reply is lost

**Completion unconfirmed** means the server may already have accepted your
review. Keep the tab open so you can inspect your entries and lookup choices.
Press Enter on **Check status**. This reads the current review without
submitting another decision. An open item can still be processing your request.

- When **Review complete** appears, compare the accepted values. You can
  also open the completed item from **History**.
- If the claim or review changed, keep this tab for comparison. If the outcome
  stays unclear, ask an administrator to check the item and batch before
  taking action. Leaving the tab cannot cancel a submitted review.

![Completion unconfirmed with Check status focused and further submissions disabled](assets/review-check-status.png)

The completed item leaves Needs review and is available in History. It shows
**Review complete** with no further review action required. **No model confidence**
or a low original score can remain visible after completion; those are historical
extraction evidence. On Extraction, unchanged checked fields can show **Reviewed**
and changed fields **Corrected**. Processing Overview shows **Review saved** and
**Waiting for worker** while the continuation is queued. The row switches to
**Processing** when the worker picks it up. Check the final outputs when
processing completes.

## When your form needs a closer check

When a field prevents completion, focus moves to the first field you can
correct or to a summary. For example, **Choose True or False for Approved**
means no choice has been made. Select the value supported by the document.
For table errors check the named column and row number. Editing clears the
field message. Complete Review checks the corrected values again.

### Check business relationships

If your form shows **Business checks**, the app compares related values. For example, it may check whether the amounts on the invoice lines add up to the total.

1. Open **Rules and findings**. Click **Go to** to find the field or row that needs attention.
2. Compare **Expected**, **Actual** and **Difference** with the PDF. If you see **Cannot evaluate**, check for a missing or invalid value. Enter only what the document supports.
3. Click **Revalidate** to check your edits. Use **Save Draft** if you want to keep working later. If there are more than 100 findings, correct the ones shown and run the check again.
4. **Complete Review** checks the values again. A warning allows you to continue. If a check blocks completion, read the message and correct the value. If the check itself is unavailable, try **Revalidate** again. Contact your administrator if it still fails.

### Resolve a CSV reference lookup

A CSV is a spreadsheet-style file. The **CSV reference lookups** panel compares information on your document with records in that file, such as a list of approved suppliers. Check the source PDF and follow the outcome shown in the panel.

- **Unique match.** Check the **Returned text · Read-only** values before
  completion. Returned identifiers keep their leading zeros.
- **No match.** Compare the matching fields with the PDF. If a value is wrong, correct it in **Review Fields**. Changing a matching value clears any earlier choice. Click **Revalidate**, check the new result and confirm a replacement file again if prompted.
- **Multiple matches.** Compare the recorded candidates to the PDF, choose the
  matching record, enter **Reason for this decision**, and click **Use selected
  record**. Use Tab and the arrow keys to navigate the radio choices. If the
  list shows only part of the matches, correct an input or ask the administrator
  to narrow the register.
- **Optional lookup.** If the panel offers **Skip lookup**, enter **Reason for
  this decision** and click it to proceed without that lookup's returned values.
- **Changed or unavailable CSV.** The app may need the same reference file it used for the first check. If the panel offers **Use current reference file**, confirm
  that the replacement is approved, enter **Reason for using the current file**,
  and click the button. Inspect the new matches and any business findings. If
  the replacement cannot be read, contains invalid data, or exceeds the
  lookup size limit, leave the review open and contact support.

**Save Draft** stores your field corrections. Lookup selections, skip reasons,
and adoptions are proposals until **Complete Review**. Enter them again after
saving or reloading a draft. **Revalidate** checks your current values. Pending
lookup decisions, stale evidence and blocking checks hold release. If the CSV
changes again before completion, revalidate and inspect the refreshed evidence.
If offered, use **Use current reference file** with a reason for that replacement.
If your administrator restores the original register, click **Revalidate** and inspect the matches again. If you proposed the wrong record or replacement, use **Undo lookup decision** or **Undo file adoption** while the corresponding option is visible. If the register changes again, check the latest matches and give a fresh reason before approving the replacement.

For a blocked reference file, use
the [support recovery procedure](../it-support/incident-runbooks.md#csv-lookup-is-blocking-release).

![Completed synthetic invoice review showing selected record 2 and read-only supplier ID 00042 alongside the source PDF](assets/r3-lookup-accepted.png)

## Claims, expiry and another session

Check **Claimed until** while working. Claims last for a limited period chosen
by your administrator. Save progress before a long break and Release if handing over.
Closing the browser is not a substitute for saving or releasing.

If saving reports that the claim expired or belongs to someone else, stop and
coordinate ownership. Note any unsaved intended corrections before reloading
or claiming again: the extraction-review page reloads saved data when a claim
is acquired. Return to the queue, refresh and claim when available, then compare
the saved draft with the PDF before reapplying any missing corrections. Do not
assume renewal preserves unsaved form entries. A saved draft is not a completed
review and remains work for the next reviewer.

If another session changed the item, reload its latest saved state after noting
your intended changes. If it is completed, inspect History; do not attempt to
overwrite it. Persistent claim or save errors need administrator investigation.

## When the form cannot be completed

Ask your administrator when a required fact is absent, the form has the wrong fields,
a valid choice/number cannot be entered, or a read-only value needs correction.
Give the batch/document identifiers, field label and exact message. Do not
invent a value to satisfy the form. Publishing a corrected form does not
automatically change a document already in review; let your administrator determine
how that existing item should be handled.

See [getting help](troubleshooting.md) for a handoff checklist.

<details>
<summary>About this page</summary>

| Item | Value |
| --- | --- |
| Audience | Operators |
| Owner | Application maintainers |
| Status | Current |
| Last verified | 2027-01-02 — repository/source review; no live deployment check. Lost completion replies and History for both accounts in local Chromium. Numeric editing checked 2026-12-28. |
| Applies to | Current application screens |

</details>
