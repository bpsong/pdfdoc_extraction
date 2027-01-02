# Operator guide

Give the app your PDFs. It reads information such as invoice totals. When it needs a person to check a value or decide where one document ends and another begins, it puts the PDF in **Review Queue**. When processing finishes, check the results and the files your team needs.

[Process your first document](quick-start.md) or [print the one-page desk guide](assets/operator-desk-guide.html).

## Work areas

| In the left menu | Open it to |
| --- | --- |
| **Upload & Process** | Send PDFs for processing. |
| **Review Queue** | Check values or choose where to split a PDF. |
| **Batches & Reports** | Find a batch by filename and open its dashboard. |
| **Failures** | Read what went wrong with a processing step. |

## Find the right guide

1. [Process your first document](quick-start.md): sign in, understand the work
   areas and follow a document from submission to results.
2. [Submit documents](submitting-documents.md): choose a pipeline, prepare PDFs,
   follow upload limits and recover from an uncertain transfer.
3. [Monitor processing and find results](monitoring-and-results.md): interpret
   statuses, check split children and compare extracted with final values.
4. [Review extracted information](reviewing-extracted-data.md): find and claim
   work, correct fields/rows, save progress and complete a review.
5. [Split a PDF during review](manual-splitting.md): decide boundaries, save a
   plan and confirm split or no split.
6. [Resolve problems and request help](troubleshooting.md): investigate failures,
   distinguish retry actions and give support the right information.

<details>
<summary>What's new in December 2026</summary>

- **Watch progress update in Batches & Reports.** **Recent Batches** shows the same percentage as the processing dashboard and refreshes every five seconds while a listed batch is active. Updates pause while the browser tab is hidden. Check **Last updated** or click **Refresh** for an immediate update. [Monitor processing](monitoring-and-results.md#find-your-batch).

</details>

<details>
<summary>What's new in November 2026</summary>

- **Find your batch by filename.** In **Batches & Reports**, open **Recent Batches** and click the source PDF name. For several PDFs submitted together, one filename represents the batch. **Task history** shows the other documents and their history. [Find your batch](monitoring-and-results.md#find-your-batch).
- **Pick up a review from the document row.** In **Review Queue**, look just below the filename for **Claim & review**, **Continue review** or the split action offered for that item. [Open a review](reviewing-extracted-data.md#open-and-claim-a-review).
- **Check a supplier against a register.** Some pipelines compare invoice details with a spreadsheet-style file called a CSV. If several suppliers match, compare the choices with the PDF and record why you picked one. The accepted supplier code can appear in the finished files, including leading zeros such as `00042`. [Resolve a lookup](reviewing-extracted-data.md#resolve-a-csv-reference-lookup).
- **Recover an interrupted upload.** Keep the original tab open while the app checks whether it received your PDFs. Follow the existing batch if it appears. If the app asks you to retry, use the same files and pipeline version in that tab. [Recover your upload](submitting-documents.md#if-transfer-is-cancelled-or-acceptance-is-uncertain).

</details>

## Choose your next action

| Situation | Where to go |
| --- | --- |
| New PDFs ready to submit | Upload & Process, or the incoming folder approved for that document type |
| You need to find an earlier batch | Batches & Reports, then Recent Batches. Click the source filename. |
| A person must check values or choose page boundaries | Review Queue; check whether the item is extraction review or Manual split |
| A supplier lookup is holding release | [Resolve the CSV reference lookup](reviewing-extracted-data.md#resolve-a-csv-reference-lookup) in the claimed review |
| A document cannot finish | Its failure link or Failures; compare recorded errors with current progress |
| You need saved values | The document's Extraction page; it is a results screen, not an editing screen |

## Words you will see on screen

| Word | What it means |
| --- | --- |
| Pipeline | The steps the app follows for one kind of work, such as processing invoices. |
| Version | A saved set of instructions for that pipeline. |
| Batch | Files submitted together. A batch can contain just one PDF. |
| Claim | Reserve a review so you can work on it. |
| Draft | Work you have saved and can finish later. |
| Child document | One document created by splitting a larger PDF. |
| Final Value | The saved value, including any accepted correction. |

## Who can help

| When you need help | Who to contact |
| --- | --- |
| You need sign-in details, the correct pipeline or the output location | Your administrator, the person who manages the app for your team |
| The document is unclear or a required fact is missing | Your process owner, the person who decides how your team handles these documents |
| The app will not open or a shared folder is unavailable | Your team's IT support contact |

[All documentation](../README.md)

<details>
<summary>About this page</summary>

| Item | Value |
| --- | --- |
| Audience | Operators |
| Owner | Application maintainers |
| Status | Current |
| Last verified | 2026-12-18 — repository/source review; no live deployment check |
| Applies to | Current application screens |

</details>
