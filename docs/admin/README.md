# Application administrator guide

You set up what the app reads from each PDF, what a person checks, and where the finished results go. You do this through forms on screen. Some boxes need an exact name so the app can carry the same value from one step to the next.

**New here?** [Set up your first invoice pipeline](first-invoice.md). Use one sample invoice to follow its total from the printed page to a saved file.

## Find your way around

Bold names in these guides match controls on screen. Use the left menu to open a work area.

![Admin navigation with the purpose of each work area](assets/admin-navigation.png)

## Five settings that work together

| Setting | What you decide |
| --- | --- |
| Extraction | Which facts to read from a PDF, such as the invoice total. |
| Review form | Which values a person sees and can correct. |
| Pipeline | The order of work. For example, read the total, ask a person to check it, then save it. |
| Published version | Which saved instructions a document follows. The review step uses the form version you choose. |
| Watch folder | Where new PDFs arrive and which published pipeline version handles them. |

## Words you will see

| Word | Meaning |
| --- | --- |
| Name | The wording in the administrator’s list of forms or pipelines. You can rename it. |
| Title | The heading reviewers see when they open a form. |
| Stable key | The permanent name the app uses for a form or pipeline. Choose it when you create the form or pipeline. |
| Field | One piece of information, such as a total. |
| Label | The wording a person sees, such as Invoice total. |
| Key | The name the app matches, such as `invoice_total`. Copy its spelling and capitals. |
| Type | What the field holds. For example, choose Number for an amount and Text for a reference with leading zeros. |
| Required | On a review form, the reviewer must supply this value before finishing. |
| Draft | A working copy you can edit. |
| Task | One step in a pipeline. |
| Review Gate | The step that decides when to pause for a person and which form to show. |
| Filename template | A naming pattern. For example, the app replaces `{id}` with the document's identifier. |

## Who handles what

| Person | What they handle |
| --- | --- |
| You, the administrator | Forms, processing steps, published versions, folder assignments and account passwords. |
| Process owner | Decides which facts matter, which checks are required and what a good result looks like. |
| Reviewer | Compares the values with the PDF and makes permitted corrections. |
| IT support | Prepares folders, access, connections and reading software. Handles backup and recovery. |
| Maintainer | Adds capabilities such as a new task or rule when the available choices cannot meet the need. |

## What each button does

| Control | What happens | What to do next |
| --- | --- | --- |
| **Save Draft** | Keeps edits in the working copy. | Return to edit or check it. |
| **Refresh** in Pipeline | Reloads the saved settings. Confirming a discard prompt loses unsaved task edits. | Click **Save Draft** first to keep those edits. |
| **Reset draft to published version** | Replaces the pipeline draft with the latest published settings, including overwriting changes already saved in the draft. | To keep the draft for later, save and export it before resetting. |
| **Validate** in a draft | Saves pending edits and checks the settings for problems. | Resolve blocking findings. Later, run a sample PDF to check the actual result. |
| **Publish** | Creates a numbered version. | Choose the form version in **Review Gate**, or activate the pipeline for a controlled upload. |
| **Activate for uploads** | Makes a published pipeline available for uploads. | Choose its version on **Upload & Process** and test it. |
| **Check now** in Watch folders | Checks whether the app can access the folder. | Put an approved sample there and follow its batch to the finished files. |
| **Export** in Pipeline | Copies saved draft settings to a file. | Use IT support's backup procedure for documents and history. |
| **Import** in Pipeline | Updates the selected destination draft. | Check the destination, form, connections and folders before publishing. |
| **Archive pipeline** | Permanently retires the pipeline from new use. | Check linked folders before confirming. Existing work can finish. |
| **Clean up processing data** | Opens a preview procedure for permanently removing finished history. | Check the cutoff and counts before confirming deletion. Files on disk stay in place. |

## Guides by task

1. [Manage pipelines and published versions](managing-pipelines.md)
2. [Configure extraction for a document type](configuring-extraction.md)
3. [Manage review forms](managing-review-forms.md)
4. [Choose and configure all available pipeline tasks](task-guide.md)
5. [Manage incoming folders](managing-watch-folders.md)
6. [Manage passwords and settings](accounts-and-settings.md)
7. [Validate settings and inspect administrative history](validation-and-audit.md)
8. [Archive pipelines and clean processing history](archiving-and-retention.md)
9. [Add optional business checks to a review form](business-checks.md)

For supplier registers and other reference identifiers, start with
[Publish a supplier lookup](managing-pipelines.md#publish-a-supplier-lookup).

<details>
<summary>What's new in November 2026</summary>

- **Fill in a supplier code from a register.** Add **CSV reference lookup** to compare details read from the PDF with rows in a spreadsheet-style file. Choose what happens when no row or several rows match. Test that the chosen code reaches the expected output. [Set up a supplier lookup](managing-pipelines.md#publish-a-supplier-lookup).
- **Find active and inactive pipelines.** On **Overview & Settings**, the **Pipeline templates** count includes each active or inactive pipeline once. Click **View active and inactive templates** to open the list. For a retired pipeline, tick **Show archived** in the editor. [Inspect pipeline availability](validation-and-audit.md).
- **Check uploads after cleanup.** Accepted browser-upload PDFs stay on disk after history cleanup and a restart. An operator retrying an old upload can see **Previous upload history was cleaned up**. Confirm whether the team needs a new batch before asking them to submit again. [See what cleanup retains](archiving-and-retention.md#what-cleanup-removes-and-retains).

</details>

[All documentation](../README.md)

<details>
<summary>About this page</summary>

| Item | Value |
| --- | --- |
| Audience | Application administrators |
| Owner | Application maintainers |
| Status | Current |
| Last verified | 2026-10-10 — repository/source review; no live deployment check |
| Applies to | Current application screens |

</details>
