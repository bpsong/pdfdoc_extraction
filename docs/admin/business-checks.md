# Add business checks to a review form

Use a business check when two values must agree. For example, a delivery can contain fewer items than ordered, but it should never contain more. First [create the fields on your review form](managing-review-forms.md#add-and-configure-one-field). If ordinary required fields and limits meet your needs, you can already test the form.

## Set up a check

Open **Business validation** below the fields.

1. Define the fields the rule will check. A repeated table needs a **Table**
   field; its columns are the fields in each row. Use numeric fields for
   amounts, counts, and measurements.
2. Click **Add rule**, search the approved patterns, and choose one. The picker
   explains missing prerequisites. Choose fields explicitly; adding a rule does
   not silently choose the first repeating group.
3. Configure the operation using the table below. Field lists show your form's
   labels and paths, so the same patterns work for shipping, insurance, invoices,
   or other document types with compatible fields.
4. Set **Severity**, **Enabled**, and **Require review on warning**. A blocking
   finding always requires review and prevents completion until resolved. Under
   **Advanced settings**, set a unique rule ID and optional plain-text mismatch
   message. Calculation patterns also offer allowed difference and rounding.
5. Use **Move up/down** to change display order, or **Delete** to remove a rule.
   Disabling a rule keeps its configuration; its field bindings must remain valid.
6. Click **Save and validate**, then publish through the normal draft/version
   workflow. Bind that exact form version in a published pipeline before
   processing documents.

| Pattern | Configure and example |
| --- | --- |
| **Compare numbers** | Choose **Apply to** document or rows, the first numeric field, the comparison (such as “less than or equal to”), and the field or fixed number to compare it with. For a row check, choose the repeating group. For each field, specify whether its value comes from the whole document or the current row. Example: each package's delivered count must be less than or equal to its ordered count. |
| **Multiply two row fields** | Choose a repeating group, **First value field**, **Second value field**, and **Result field**. Example: package count × weight each = row weight; invoice quantity × unit price = line amount. |
| **Sum rows against a field** | Choose a repeating group, **Value to sum**, and document **Target field**. Example: row weights = shipment total weight; invoice line amounts = subtotal before discount and tax. |
| **Date order** | Choose earlier and later `date` fields, such as policy effective/expiry dates. **Allow same day** controls equality. Values must use `YYYY-MM-DD`. |
| **Require fields when a condition matches** | Choose a typed condition and required document fields. Example: a hazardous shipment requires a UN number; a policy with an endorsement requires its reference. |

Numeric ordering (`<`, `≤`, `>`, `≥`) compares exact decimal values without
rounding. Equality/inequality offer **Allowed difference**, default `0`; equality
includes the boundary and inequality requires a difference beyond it. This
comparison pattern does not convert units/currencies or calculate replacements.
Missing, blank, or invalid inputs cannot count as a pass. Multiplication and sum
patterns retain their separate rounding settings and default `0.01` tolerance.

For a conditional requirement, choose the individual field that controls the check (**Condition field**), its **Condition value type**
and **Equals value**, then choose one or more **Required fields** (Ctrl/Cmd-click
for multiple selections). For example, `has_purchase_order` equals Boolean
True requires `purchase_order_number`. Boolean false and numeric zero count
as supplied values. A nonmatching condition shows **Not applicable**; a missing
condition cannot be evaluated. **Null** matches an explicitly stored null,
not an absent key. Date/conditional rules share severity and review policy with
the arithmetic rules. They do not use tolerance or rounding.

For an enum condition, enter the choice's saved value rather than its display
label. If the definition supplies a label without a separate value, that label
is the saved value. The editor flags values outside the offered choices before
saving or publishing.

If **Add rule** is unavailable because the list failed to load, click **Retry rule catalog**. Your existing checks stay in the draft. If the form lists an unavailable rule version, give the rule name and version to your maintainer before changing the form.

If your team needs a check the list does not offer, give your maintainer an example that should pass and one that should fail.

Changing a field label preserves its bindings. Renaming/deleting a key or
changing its type can break a rule; repair the marked selection before publishing.
The editor retains the old binding to make the problem visible. Remove the last
rule, or use **Remove all rules**, to return to a form without business checks.
If you are upgrading a form with older rules, publish a new form version. Choose that version in **Review Gate**, publish the pipeline, and test a sample before sending new work through it. For file-format details, see the [review form reference](../reference/review-schema-format.md).

## Test it as a reviewer

Submit one sample that passes and another that should trigger the check. Open each review that appears. Check the message, the field or row it points to, and whether a warning allows completion or a blocking finding prevents it. Correct the test value and click **Revalidate**. Complete the review and inspect the final saved values.

<details>
<summary>About this page</summary>

| Item | Value |
| --- | --- |
| Audience | Application administrators |
| Owner | Application maintainers |
| Status | Current |
| Last verified | 2026-12-18 — repository/source review; no live deployment check |
| Applies to | Current application screens |

</details>
