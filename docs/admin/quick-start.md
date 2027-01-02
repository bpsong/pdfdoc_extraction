# Update extraction and a shared review form

Add a table to one pipeline and make its rows editable during review. Other pipelines can keep using the previous form version.

[Watch the annotated walkthrough (MP4, 3 min 13 sec)](assets/DocFlow-Admin.mp4) · [Download English captions (SRT)](assets/DocFlow-Admin.en.srt)

The illustrations come from the walkthrough and use sample data. To follow along, sign in as an administrator and choose a **test pipeline** with an extraction step followed by a Review Gate. Record the current pipeline version and the form key and version selected at the gate. Use a synthetic PDF with two distinct rows and a safe test destination. Starting from scratch? [Create your first pipeline](first-invoice.md).

## 1. Define the rows in Pipeline

Choose the row that repeats in your document. Each column describes one value in that row.

| Document | Single value | Table | Columns in each row |
| --- | --- | --- | --- |
| Invoice | Invoice number | Invoice items | Description, quantity, unit price, line amount |
| Legal contract | Effective date | Obligations | Responsible party, action, due date |
| Insurance policy | Policy number | Coverage | Benefit, limit, excess |

In **Pipelines**, open the extraction step. Add a table if needed or expand the existing table and choose **Edit row schema**. Use **Add column** for missing values. Compare keys, labels, types and required settings. For example, use a number for unit price and text for description. Keep existing keys stable so matching fields still connect. Use **Column options** for extraction guidance.

![The row editor shows four invoice columns together so their keys and types can be checked](assets/guide-columns.png)

Choose **Done** to return to the step, then **Save and validate**. Note the saved draft revision. Review Forms reads saved settings. [More on extraction](configuring-extraction.md).

## 2. Check what the reviewer will see

Choose **View step** beside the difference count. Expand the group at **Review Gate**. One missing table plus four missing columns can produce five differences. These warnings can remain after validation succeeds. Decide which values a reviewer needs.

![Expanded Review Gate comparison highlights the missing table and its column paths](assets/guide-gate.png)

**Diff** or **Save and compare** answers a different question. It shows how this pipeline draft differs from the latest published pipeline.

## 3. Bring the table into Review Forms

Choose **Open in Review Forms** at the gate. You can also open **Review Forms** independently from the admin menu. Check the form key and expand **Used by** to see which pipeline versions reference it. This includes historical references.

1. Expand **Use extraction fields**. Select the pipeline, the saved revision from step 1 and the enabled extraction task.
2. Compare the proposed paths and types. Select the missing table and verify its columns. Review any renamed fields or type conflicts manually.
3. Choose **Apply selected**. Check the resulting draft before saving. If the source changed, use **Refresh comparison**, check the revision and reselect any cleared additions.

![Source selectors identify the pipeline, saved draft and extraction task above the proposed fields](assets/guide-reuse.png)

## 4. Preview and publish the form

Use **Find a field** to jump to a nested key such as **unit_price**. Check the label and whether the reviewer can edit it. Choose **Preview with sample data**, then set **Preview width** to **Narrow review pane**. Check that the last column is reachable and long text is readable.

![The preview width control is set to Narrow review pane to test a smaller workspace](assets/guide-preview.png)

Choose **Save and validate** for pending edits or **Validate** for an already saved draft. Resolve errors. Choose **Publish**, check the form identity, changes and usage, then confirm **Publish form version**. Record the new version. Publishing the form alone leaves existing gate selections unchanged.

## 5. Choose which pipelines change

Choose **Return to pipeline**, or reopen the intended pipeline draft and its **Review Gate**. Under **Published review form version**, select the new version by name, key and number.

![Review Gate showing where to select version 2 of the shared form](assets/guide-version.png)

For example, two pipelines share the same form. Only Invoice intake needs the new table.

| Pipeline | Before | After publishing form v2 | After republishing Invoice intake |
| --- | --- | --- | --- |
| Invoice intake | v1 | v1 | **v2** |
| Archive intake | v1 | v1 | v1 |

Check the differences again. For a controlled test, use **Always require review** so the document reaches an operator. Choose **Save and validate**, then **Publish**. Check each gate in the summary and expand **Technical changes** for the full comparison. Confirm **Publish version** and record the new pipeline version.

## 6. Verify with a PDF

1. Use **Activate for uploads** if needed. In **Upload & Process**, select the newly published pipeline version and submit the sample.
2. In review, compare both rows with the PDF. Check that each value sits in the correct column. Correct one sample value, complete review and verify the correction in the configured output.
3. Reopen the other pipeline and confirm its gate still selects the original form version. Existing work keeps its original versions.
4. Before rollout, restore the intended review policy if you changed it for testing. Validate, republish and test any revised configuration. Update only the watch folders intended to adopt the tested pipeline version.

## Troubleshooting

| Symptom | What to check first |
| --- | --- |
| A new field is missing from the comparison | Save the extraction draft. Check its revision, task and position before the gate. Refresh the comparison. |
| The reviewer sees the old form | Check the submitted pipeline version and its gate selection. Test a new submission after republishing. |
| Rows are missing or values appear in the wrong columns | Compare the extraction row keys and types with the form table. Check the extracted result to see whether the rows reached review. |
| The pipeline is missing from uploads | Check publication and upload activation. Watch folder assignments are separate. |
| Validation passed but processing stopped | Check the failed step in [monitoring and results](../operator/monitoring-and-results.md). For local extraction, check model availability and timeouts. Preview uses sample values and cannot verify extraction. |

[Manage pipelines](managing-pipelines.md) · [Manage review forms](managing-review-forms.md) · [Admin guide](README.md)
