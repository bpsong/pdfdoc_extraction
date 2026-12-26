# Process your first document

Have one readable PDF ready. Your administrator can give you the app address, sign-in details, the pipeline name and version to choose, and the folder where you should find the finished files. A pipeline is a set of processing steps. Its version tells you which saved instructions you are using.

## Sign in and find your way

Open the app address, choose **operator** under **Account**, enter the password and click **Sign in**. Open **Upload & Process** in the left menu.

## Follow one document through processing

1. Under **1. Select a pipeline**, choose the approved name and version.
2. Add your PDF under **2. Upload PDFs**. Check the filename, click **Start processing** once and keep the page open during transfer.
3. Find your filename on the dashboard. The files you submitted together are called a batch. To return later, open **Batches & Reports**, find your source filename under **Recent Batches** and click it.
4. If you see **Review Required**, open **Review Queue**. Use **Claim & review** to reserve the document and check its values. For **Manual split**, follow the [page-splitting guide](manual-splitting.md).
5. Return to the dashboard. When the document shows **Completed**, open **Extraction** and check **Final Value**. If the PDF was split, check each resulting document. Open your team's output folder and check the expected files.
6. For **Failed** or **Completed With Errors**, read the failure details before trying again. [Investigate a failed document](troubleshooting.md#investigate-a-failed-document).

## A worked everyday example

The invoice shows 125.00. The app read 12.50 and asks you to check it. In the review form, enter 125.00 and click **Preview Diff** to see your change. **Save Draft** lets you finish later. When all required values are ready, click **Complete Review**. After processing finishes, **Extraction** should show 12.50 under **Extracted Value** and 125.00 under **Final Value**.

If your team uses an incoming folder, copy complete PDFs there and find their batch in **Batches & Reports**. If a browser upload stops unexpectedly, follow the [interrupted upload instructions](submitting-documents.md#if-transfer-is-cancelled-or-acceptance-is-uncertain).

<details>
<summary>About this page</summary>

| Item | Value |
| --- | --- |
| Audience | Operators |
| Owner | Application maintainers |
| Status | Current |
| Last verified | 2026-10-10 — repository/source review; no live deployment check |
| Applies to | Current application screens |

</details>
