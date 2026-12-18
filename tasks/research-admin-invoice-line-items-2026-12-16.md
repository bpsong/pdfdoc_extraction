# Admin usability review — adding invoice items

16 December 2026 · DocFlow AI desktop build · Microsoft Edge · Admin

**The highest risk is a successful validation with an incomplete review form.**
The pipeline reported “0 blocking, 0 warnings” and “Draft is validated and ready
to publish” while its selected form version still contained only the three
invoice header fields. An admin could reasonably expect the new table to be
available to reviewers at this point.

## Walkthrough and saved state

I used the admin controls in the running application at `127.0.0.1:8765` in
the existing Edge window (1082 × 1025 including browser controls). I checked
the drafts again after navigating away or reloading. The observations below
describe the initial draft edits. The publication and sample run follow at
the end.

| Editor | Starting point | Verified result |
| --- | --- | --- |
| [Pipeline](http://127.0.0.1:8765/app/admin/pipeline) | QA Qwen invoice approval, `qa-qwen-14`, draft r4, live v1 | Draft r5. Step 2, `glm_ocr_extract`, now has one table. Saved preview includes all four columns. Validation passed again after reopening. |
| [Review Forms](http://127.0.0.1:8765/app/schemas) | QA invoice approval, `qa-invoice`, draft r3, published v1 | Draft r4. Validation reported “Valid”. The canonical preview and reopened editor both showed the four nested fields. |
| Review gate | Step 4, `review_gate`, pinned to `qa-invoice` v1 | The selector offered only published versions. The other v2 listed was for **qa-invoice-form2**, a different form. The gate already required review of every document and allowed editing the entire document. |

The three original fields remain `invoice_date`, `invoice_number` and
`invoice_total`. The new required **Invoice items** table uses `line_items`.
Extraction guidance asks for billed products and services in printed order,
excluding headers and summary totals. Reviewer help asks operators to compare
rows with the invoice and add missing items.

| Column in entry order | Key | Type | Required per row |
| --- | --- | --- | --- |
| Description | `description` | Text | Yes |
| Quantity | `quantity` | Number | No |
| Unit Price | `unit_price` | Number | No |
| Line Amount | `line_amount` | Number | Yes |

Quantity and unit price can be absent on a lump-sum service line. The form
does not impose a multiplication or invoice-total rule. Discounts, rounding
and the existing tax-inclusive total would need an agreed policy first.

## Priorities for the admin interface

### 1. Compare extraction with the exact review version before publishing

**Reproduce** by adding a table in extraction, saving the pipeline and running
Validate while the gate references the earlier form. The success message
above appeared both before and after editing the separate form draft.

**Change** the validation summary to show the selected form title, version,
and unmapped paths. Offer **Update review form** with a preview of proposed
changes. Preserve existing labels, help, business rules and unrelated fields.
Allow an admin to explicitly mark an extraction-only field as intentional.

**Acceptance test** — With this configuration, show “Invoice items and 4
columns are missing from QA invoice approval v1”. Saving a matching form
draft alone must leave the warning in place. Selecting a compatible published
version should clear it. Test missing, renamed and incompatible child types.

### 2. Keep nested fields open after adding a column

**Reproduce** in Review Forms by choosing **Array**, setting **Items** to
**object**, expanding the group and clicking **Add Field**. On all four
attempts the parent collapsed, hiding the new child. The collapsed row
showed no column count. Each addition required reopening both the parent
and the child, eight extra clicks for this table. Scrolling could also jump
back to the header fields.

**Change** the button to **Add column**, keep the parent expanded, scroll
the new row into view and focus its key. Show the count when collapsed.
Generate an editable label from the key as the extraction drawer already
does. The form retained the literal label “string” after the key changed.

**Acceptance test** — Add four columns in succession using only the
keyboard. Each appears once, stays visible and can be edited immediately.

### 3. Give both editors a shared invoice table workflow

The extraction path was **Add field → open New field → Type → List of
objects → Edit row schema → Add field**. The summary then called the table
`List[Any]`. The form path was **Array → open Items → Items → object →
Add Field**. The array initially used strings. Extraction defaulted to
required fields, while review fields started optional. The same five keys
and the corresponding types and required settings had to be reconciled by hand.

Offer **Add table → Invoice items** in both editors and **Use extraction
fields** in the form. Display a compact grid with label, key, type and
required status. Put guidance and normalization in expandable details.
Use persistent labels for the alias and position inputs in the extraction
drawer. Show a two-row operator preview with an optional blank price and
a wrapped description. Keep the existing technical preview for diagnostics.

**Acceptance test** — Generate the matching table without retyping keys.
Show an explicit comparison before changing a customized form. Preserve
the original header fields and allow edits to a single column.

### 4. Preserve the administrator’s column order

The order entered was Description, Quantity, Unit Price, Line Amount.
After validation and reload the form editor displayed Description, Line
Amount, Quantity, Unit Price. The saved extraction preview showed the same
alphabetical key order. The subsequent sample run confirmed that reviewers
also see Line Amount before Quantity and Unit Price.

Persist the chosen display order independently of key sorting. Verify it
after **Move up** or **Move down**, save, validation, reload, publication
and an operator preview. A reviewer should be able to scan the columns in
the same sequence as the source invoice.

### 5. Keep context visible in a narrower window

With navigation open, the pipeline Name input showed about one character,
Document type wrapped, and Editing draft was truncated. Collapsing navigation
helped but still clipped the name. Selecting task 2 highlighted it while its
controls remained below all nine steps. Save Draft and Validate were above
the list. In Review Forms, the form list left a wide empty area on the left
while nested fields occupied a narrow strip on the right.

Stack metadata fields when space runs out. Keep the template name, selected
step, save state and actions visible. Open the selected step beside the list
or move focus to its editor with a **Back to steps** link. Let the forms
list collapse while editing. Check at the observed window size with both
sidebar states and at a wider desktop size.

### 6. Make saves and version handoffs explicit

Pipeline **Save Draft** reported success but the top revision stayed at r4
until the pipeline was reopened at r5. In Review Forms, **Validate** under
Version history & dependencies saved r4 from r3 and collapsed the fields.
Returning to Pipeline selected LlamaCloud invoices and receipts, losing the
QA Qwen selection. The version menu used keys and abbreviated hashes.

Show **Save and validate** whenever validation writes a draft. Refresh the
revision immediately. Add **Edit linked form** and **Return to QA Qwen
invoice approval** links that restore the current step. Show form title,
version and a concise change summary alongside the key. Retain the useful
warning about pinned versions and the list of affected pipelines.

## Publication and sample run

I published **qa-invoice v2**, selected it in the **QA Qwen** review
gate and saved pipeline draft r6. Validation returned zero blocking issues
and zero warnings. I published **QA Qwen invoice approval v2** and verified
that Upload & Process offered v2. QA Local invoice split retained its
existing version.

The pipeline header still showed r5 while the editing panel reported r6.
The publish dialog explained that existing batches keep their version but
omitted the pipeline name, revision and linked form. Include all three in
the confirmation so the admin can verify the intended release.

### What the operator saw

A one-page stock invoice reached the mandatory review gate. The new form
displayed one editable item. The description included the secondary category
and product code. Quantity, unit price, line amount, invoice date, number
and total matched the PDF. Shipping was included in the invoice total and
did not appear as a second item.

At the original window size, the description was clipped and Unit Price
was off screen. Scrolling right exposed Unit Price and Remove but hid
Description and Line Amount. Keep the description visible, wrap long text
and provide an expanded row editor or stacked fields when the table cannot
fit. An admin preview should use the operator pane width.

**Complete Review** remained disabled after **Revalidate**. The required
numeric invoice-number lookup had no match in the configured register,
so the department remained pending. The screen suggested correcting the
input even though the number matched the PDF. Offer a separate “Source
value is correct” path that identifies the affected register for an admin
and explains how to resolve missing reference data without bypassing the
rule. The sample remained in review. Later storage and archive steps were
not tested.

### Further coverage

For an end-to-end check in an isolated test workflow, use a synthetic invoice
with a known register match, two products, a service with no unit price, a repeated legitimate row,
a page break, tax and a grand total. Verify the row count, column order and
editable cells, correct one amount and inspect the reviewed result.
