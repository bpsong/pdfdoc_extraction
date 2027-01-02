# Set up your first invoice pipeline

Use one test invoice with a clearly printed total, for example **125.00**. You will read that amount, check it beside the PDF and find it in a saved file. This example uses the local reading method called LiteParse. Get the installed model name, its local address and an approved test output folder from IT support. Keep routine incoming folders paused during setup.

## 1. Make the form the reviewer will see

1. Sign in as **admin**. Open **Review Forms** and click **New Review Form**. Give the form the name `Invoice total check` and stable key `invoice-total-check`. If that key is already taken, choose another unused key.
2. Give the form the title `Check invoice total`. Click **Number** to add a field. Expand its card. Enter `invoice_total` for **Key** and `Invoice total` for **Label**. Tick **Required** and leave **Read only** clear so the reviewer can correct the amount.
3. Click **Save draft**, then **Validate**. Correct any blocking findings. Click **Publish**, note the version number and set **Lifecycle** to **Active**.

## 2. Tell the app what to read

1. Open **Pipelines** and click **New**. Enter a unique **Stable pipeline key**, such as `invoice-total-test`, and a **Pipeline name**, such as `Invoice total test`. Click **Create pipeline**.
2. Under **Editing draft**, click **Add task**, choose **Lite Parse Extract**, then click **Add**. Open the task to see **Step Parameters**. Enter the **Ollama host** and **Model** supplied by IT support. Leave **Selected pages** empty to read the whole invoice.
   New LiteParse steps select **OCRia-nano**. Confirm IT has provisioned Nano
   on the processing worker if your test invoice is a scan.
   If you choose **Tesseract**, select the document language in **OCR language**.
   English is the default. [Language choices](configuring-extraction.md#configure-liteparse--ollama)
3. Under **Extraction fields**, click **Add field** and expand the field. Enter the same **Field key** as on the form, `invoice_total`. Choose **Number** for **Type** and enter `Invoice total` for **Alias**. In **Extraction guidance**, enter `Read the printed final invoice total including tax. Leave it blank if missing.`

## 3. Add the check and the output

1. Add **Review Gate** next. Choose the **Published review form version** from stage 1. Choose **Entire document** for **Reviewer editing scope**. Enable **Always require review** and **Allow editing high-confidence fields** so you can practise the review.
2. Add **Store Metadata As Json** last. JSON is a text file that stores named values. Set **Data output directory** to the test folder and **Filename template** to `{id}` so each document gets its own filename.
3. Check the task order: **Lite Parse Extract**, **Review Gate**, **Store Metadata As Json**. Choose **Stop the pipeline** for **If this task fails** on each. Click **Save Draft**, then **Validate** (or **Save and validate**). Resolve blocking findings. Click **Publish**, confirm **Publish version** and note the number. Click **Activate for uploads** in the agreed test window.

## 4. Follow one total into the saved file

1. Open **Upload & Process**, choose your test pipeline and its published version, add the invoice and click **Start processing**.
2. Open **Review Queue** and click **Claim & review** for your invoice. Compare **Invoice total** with the printed amount. If the PDF says 125.00 and the form shows 12.50, correct it to 125.00. If it is already right, leave it. Click **Complete Review**.
3. On the batch dashboard, wait for **Completed**. Open **Extraction** and check **Final Value**. Find the new file in the approved output folder. Open the file in Notepad and find `invoice_total`. Its amount should agree with the printed total and your completed review. The numbers 125 and 125.00 represent the same amount.
4. Record the pipeline and form versions you tested. If your team uses a watch folder, assign the tested pipeline version to it, then check one approved PDF through that folder before routine use. [Set up an incoming folder](managing-watch-folders.md#add-a-folder).

For a design that includes suppliers, invoice lines and a PDF copy, see the [full invoice example](managing-pipelines.md#worked-example-local-invoice-review-and-export).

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
