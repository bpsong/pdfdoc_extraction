# Monitor processing and find results

Find your filename on the processing dashboard. **Status** tells you how the document is doing. **Current step** shows which part of the work it has reached.

## Find your batch

After a browser upload, the app opens the batch's processing dashboard.
Check its pipeline name/version and original filenames to confirm the work.
Record or bookmark the batch address if you need to return later.

To find recent work:

1. Open **Batches & Reports** and find **Recent Batches**.
2. Find a source filename in the **Batch** column. Multi-file batches show one
   representative source PDF. Use the submission time, source and batch ID to
   distinguish repeated filenames.
3. Click the filename to open that batch in processing. Click **Task history**
   to inspect its documents and task history from Batches & Reports.

**Recent Batches** uses the same pipeline steps as the processing dashboard
to calculate progress. The percentage measures steps completed, with partial
credit for a running or paused step. Check the status for reviews or failures.
For example, **Awaiting review · 45%** means someone must review the document
before the remaining steps can run.

Batches & Reports refreshes every five seconds while a listed batch is active and once
a minute when all listed batches are finished. Updates pause while the browser
tab is hidden. Check **Last updated** or click **Refresh** for an immediate
update. Reopen **Task history** for a fresh snapshot of task history.

Press Enter or Space on **Refresh** to update from the keyboard. Focus
stays on Refresh unless you move it. **Reports unavailable** means the
figures have not loaded. A dash is an unknown count. If the warning says
results may be out of date, you are seeing the last successful report.
Choose **Refresh** and wait for the warning to clear before relying on
the counts. Close **Task history** with **Close** or Escape. Focus returns
to the same batch's history button or to **Refresh** if the batch has left
the list. If you move straight to the filename, focus stays there. Press
Enter to open that batch.

![Unavailable report with dashes for counts and Refresh available](assets/reports-unavailable.png)

Folder-specific report links require administrator access. Choose
**All reports** to open the ordinary report with your existing permissions.

Batches & Reports also summarises document statuses, submission sources, review activity,
completed/failed totals and average processing time. Check the required output
separately. If older work is absent, give your administrator the batch ID.

On the dashboard, **Current step** identifies what a document is doing or
waiting for, and **Last completed** identifies the latest finished step.
Pipeline steps can summarise several documents, so inspect individual rows
when some have finished and others need attention. The dashboard refreshes
periodically. A Retry control beside a loading error reloads the view; it does
not restart processing.

![Read across the document row from Status to Action. Here the document is Completed and Extraction is available.](assets/document-status.png)

Read across the document row from Status to Action. Here the document is Completed and Extraction is available.

From split or extraction results, use **Back to batch** when the batch is known. **Back to Batches & Reports** also works when you opened a direct link without a batch.

## Decide what needs attention

Start with the summary above the pipeline. It separates documents currently
marked **Failed** from earlier failed attempts. **Open Review Queue** takes
you to the queue. Match the filename and check ownership before claiming it.
A failed document can show **100%** because processing has stopped. Read the
outcome beside the percentage. **No current step** and **No step history
available** on a completed historical row mean there is no active work or
recorded step history to show.

The bell counts failure alerts across batches. **Clear failure alerts for
everyone** resets the indicator for both accounts, including other sessions
when they refresh. The failure records remain available in **Failures**.
Clearing does not retry processing. Later failures can raise new alerts.

| Status or step state | Meaning and next action |
| --- | --- |
| **Queued / Pending** | Accepted or waiting for a step. Monitor; repeated uploads do not make it start sooner. |
| **Processing / Running** | A step is working. Allow time appropriate to the document and pipeline. |
| **Review Required / In Review** | A person needs to decide or has claimed the item. Open Review Queue and check ownership. |
| **Completed** | Configured processing finished. Confirm the required results/files. |
| **Completed With Errors** | Work ended with recorded problems. Read Failures and check which required outcomes are missing. |
| **Failed** | A step could not finish. Open Failure details and read the suggested action. |

### Other statuses you may see

| On screen | What to do |
| --- | --- |
| **Split Completed** | Splitting finished. Inspect the child documents and their remaining steps; the whole business process may still be unfinished. |
| **Extraction Completed** | Values were extracted. Review and output can still follow. |
| **Review Completed** | Review finished; check the remaining workflow and output. |
| **Paused** | Work is paused; inspect the current step and Review Queue, or ask your administrator about an unexpected pause. |
| **Skipped** on a step | That operation was not performed for this document. Check the reason, for example no split needed; it does not by itself mean failure. |
| **Cancelled** | Work was cancelled. Ask your administrator what should happen next; do not assume results exist. |

Progress percentages describe recorded processing steps, not extraction accuracy
or a reliable time remaining. Long scans, larger documents, local model loading
and tables can take longer. Ask your administrator for the normal range for this pipeline;
report an unchanged step beyond that range with its time and document identifier.

**View failure details** can remain available for an earlier failed attempt.
**Open Failure** in a queue row identifies a document currently marked
**Failed**. Compare the evidence with the document's
current status and latest task history before deciding to resubmit.

## Check documents created by splitting

From the batch dashboard click **View Split Results** when offered (or its
**Split** action). Find the source PDF and inspect each child row's page range,
category and status. Click **Extraction** for the individual child. A source
row's **View Extraction** identifies its target beneath the link. Check the
filename or page range before opening it. **Download All** is unavailable on
this screen.

**Split succeeded** means the source was divided. The batch counts each child
that needs review or has failed once, without counting the source again.
If all children fail, the **Uploaded** stage still lists the source and
counts the failures against the split documents.
Each child continues separately and may need its own review. One can finish
while another is waiting or failed. **Split succeeded** describes only the
split operation. A child without a recorded failure may still need review.

| Split Results display | How to read it |
| --- | --- |
| **Documents Created** | Total child documents generated. |
| **Children without a recorded failure** and **failed children** | The two counts divide generated children by failure status. Check the rows for outstanding work. |
| **originals continued** | Original PDFs that continued as one document rather than producing children. |
| **No split needed — processing the original document** | The splitter identified a single document; follow the original's remaining extraction/review. |
| **Single-page PDF / Operator chose not to split** | The manual step continued the original without creating children. |
| **Waiting for manual split review** | Go to Review Queue and make the page-boundary decision. |
| **No child documents were created** | Read the split status to see whether the original continued, is waiting or needs attention. |

A category describes the split classification. It does not prove extracted
fields are accurate or that the child finished. If grouping/page coverage looks
wrong, record the source and child identifiers and ask your administrator before
resubmitting the bundle.

## Check values and files

Open a document's **Extraction** action. It displays the source/stored PDF and
saved values; it is not an editing screen. Use **Review** to open an available
review item and claim it before making permitted corrections.

| Column or label | Meaning |
| --- | --- |
| **Extracted Value** | What the extraction method originally read. It remains evidence even after correction. |
| **Final Value** | The currently saved result, including accepted review corrections when present. Before review, it may still equal the original. |
| **Confidence** | The original extraction score, when supplied. It does not become a new score after a human correction. |
| **Review Status — Required** | The value needed attention; check whether its review is still outstanding. |
| **Reviewed** | Review finished for a value that required attention and was accepted. |
| **Corrected** | A value was changed during review. |
| **Human review complete / Review complete** | No further action is required on that review. Check the document's later processing outcome separately. |

For a corrected invoice total, the two value columns can differ intentionally.
Use the approved Final Value for the agreed downstream work. **Raw Payload**
is detailed original extraction information for investigation; it may not
include human corrections and should not be used in place of Final Value.

Click or use the keyboard to focus a field row to locate its evidence. Precise highlights are
available only when the method supplied suitable evidence. With page-only or
diagnostic evidence, read the PDF yourself. High/medium/low confidence describes
the machine result, not approval. **No model confidence**, **N/A confidence**
or **No confidence** means a score was not supplied; completed reviews can still
show that label without requiring another review.

**Previous** and **Next** beside Extracted Fields move between documents in the
same batch. The PDF viewer's page arrows/page number move within the current PDF.
Check the filename to avoid comparing one document's values against another's pages.

![Invoice total row showing 50.1 in both value columns and a Reviewed status.](assets/result-columns.png)

Here the reviewer accepted the invoice total of 50.1. After a correction, **Extracted Value** shows the original reading and **Final Value** shows the saved correction.

### Find the actual output

The pipeline determines which PDF copies, CSVs (spreadsheet-style rows) and
JSON files (structured results for other systems) are saved. The file list
under the Extraction PDF identifies registered filenames and types. The current
list does not itself provide download buttons: use the approved output folder
or access method supplied by your administrator. **No registered files** is not
proof that every pipeline was intended to save exports; confirm expected outputs.

Check that required files exist, belong to the correct document and contain
the final reviewed values. A PDF copy retains the source page content; correcting
data does not rewrite printed text on its pages. If file access is unavailable,
give your administrator the document/batch identifiers and displayed filenames rather
than trying to browse the application's working directories.

Old batches can disappear after an administrator removes finished processing
history. Files may remain separately while app pages/preview links stop working.
Ask before submitting an old document again.

See [reviewing information](reviewing-extracted-data.md),
[manual splitting](manual-splitting.md), and [troubleshooting](troubleshooting.md).

<details>
<summary>About this page</summary>

| Item | Value |
| --- | --- |
| Audience | Operators |
| Owner | Application maintainers |
| Status | Current |
| Last verified | 2027-01-02 — repository/source review; no live deployment check. Keyboard focus after closing Task history with both accounts in local Chromium |
| Applies to | Current application screens |

</details>
