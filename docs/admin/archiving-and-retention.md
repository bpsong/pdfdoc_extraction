# Archive pipelines and clean processing history

Sign in as **admin** and open **Pipelines**. Archiving stops future use of a
pipeline while retaining its history and files. **Clean up processing data**
removes eligible finished history while retaining physical files. The actions
are independent: an active, inactive or archived pipeline can have history
cleaned up. An archived pipeline cannot be reactivated.

Arrange any required backup with IT support before cleanup. A definition export
is not a backup of documents or history. Follow the app steps below; technical
maintenance belongs with [IT support](../it-support/backup-and-restore.md).

## Find a pipeline or change its name

1. Click **Pipelines** in the left menu.
2. At the top of the page, open the **Pipeline template** dropdown and choose
   the pipeline. Wait for its name and task list to finish loading.
3. If the pipeline is missing, tick **Show archived** beneath the pipeline
   details, then look in **Pipeline template** again.
4. To rename an active or inactive pipeline, edit **Name**, then press **Tab**
   or click outside the field. Wait for **Pipeline details saved**. There is no
   separate Save button for the name.
5. Check that the new name appears in the **Pipeline template** dropdown.

Changing the name does not save task edits. Use **Save Draft** in the
**Editing draft** panel to save those separately. An archived pipeline's name
and task settings cannot be edited.

## Archive a pipeline

> **Before archiving.** Pause any enabled watch folders linked to this pipeline. Archiving stops new use of the pipeline and hides it from the usual list.
> **An archived pipeline cannot be reactivated.** Its existing jobs and reviews
> can still finish, and its history remains available unless you clean it up
> separately.

1. Open **Pipelines** and choose the pipeline in **Pipeline template**.
2. If you have unsaved task changes, click **Save Draft** in **Editing draft**.
   To discard only your unsaved changes instead, click **Refresh** at the top
   and accept the discard confirmation. **Reset draft to published version**
   also replaces the draft with the published settings, so use Refresh when you
   only want to abandon unsaved edits.
3. In **Availability status**, choose **Inactive**. Wait for the save message
   and check that the dropdown shows **Inactive**. This stops new intake;
   existing work continues. You do not need to click Publish.
4. Open **Pipeline maintenance** and click **Archive pipeline**. A confirmation
   window opens with the pipeline name, retained history, and linked watch folders.
5. Read any red messages. If enabled watch folders are listed, click **Cancel**,
   follow [Pause linked watch folders](#pause-linked-watch-folders), then return
   to **Pipelines**, choose the same pipeline, and click **Archive pipeline** again.
6. Check the pipeline name and the consequences in the window. Click
   **Archive pipeline** inside the window to confirm, or **Cancel** to leave
   the pipeline unchanged. You do not need to type its name for archiving.
7. Wait for **Pipeline archived**. Check that **Availability status** now shows
   **Archived** and **Show archived** is ticked. The selected pipeline stays
   visible, but its editing controls are disabled.

To find it on a later visit, open **Pipelines**, tick **Show archived**, and choose
it from **Pipeline template**. Untick **Show archived** to hide archived entries
again. If a message says the list could not refresh after a successful archive,
click **Refresh**; the pipeline has already been archived.

You can still inspect an archived pipeline or click **Clean up processing data**.
If it has a published version, **Clone** creates a separate inactive pipeline
from its latest published settings. Cloning does not restore the archived
pipeline or copy its history and watch-folder assignments.

## Pause linked watch folders

Pausing is the simplest option when you want a folder to stop sending new files
to the pipeline. Files already accepted for processing continue. Files waiting
in the folder stay there.

1. Click **Watch Folders** in the left menu.
2. In **Search folders or pipelines**, enter the pipeline name or a folder path
   shown in the archive window. Leave the status filter on **All statuses** so
   you can see both enabled and paused folders.
3. Check each matching row's **Pipeline** and **Folder** columns.
4. For a matching row with status **enabled**, click **Pause** in **Actions**.
5. In **Confirm change**, read the message and click **Confirm**.
6. Check that the row's status changes to **paused** and its action becomes
   **Resume**. Repeat for every enabled folder using this pipeline.
7. Return to **Pipelines**, choose the pipeline, and retry **Archive pipeline**.

A paused folder keeps its pipeline settings, and its path remains reserved in
DocFlow. If you want a different outcome, use these alternatives:

| What you want | Steps on Watch folders |
| --- | --- |
| Keep receiving files through a different pipeline | Click **Edit**, choose another active **Pipeline** and its **Published version**, set **Watch folder enabled** as needed, click **Save changes**, then **Confirm** |
| Keep the folder setting but remove its pipeline assignment | Click **Edit**, then **Unbind pipeline**, then **Confirm** |
| Retire the folder setting and allow its path to be used by a new setting | Click **Edit**, then **Retire binding**, then **Confirm**; tick **Show retired** to see it afterwards |

These actions do not delete the folder or its PDFs.

## Clean up processing data

> **Before deleting history.** Save any records you still need and arrange a backup with IT support. Deletion is permanent. The preview shows which finished batches qualify. Files on disk stay in place.

1. Click **Pipelines** in the left menu.
2. Choose the pipeline in **Pipeline template**. For an archived pipeline, tick
   **Show archived** first. Check the **Name** field to confirm your selection.
3. Open **Pipeline maintenance** and click **Clean up processing data**.
4. In **Finished before (UTC, exclusive)**, choose a date using the date field.
   Choose today or an earlier date; future dates are not accepted.
   Only batches whose processing activity finished before that date can qualify.
   For example, choosing **1 January 2026** keeps activity on or after
   **1 January 2026, 00:00 UTC** (**08:00 in Singapore**). The original upload date
   alone does not decide whether a batch is old enough.
5. Click **Preview cleanup**. No processing history has been deleted at this point.
6. In **Confirm cleanup**, review the eligible **Batches**, **Documents**, and
   other record counts. Read **Excluded whole batches** to see what will stay.
   The app keeps a whole batch if any of its documents still needs work.
   ![Cleanup preview with one eligible batch containing two documents, and one batch excluded for pending review or a review lock.](assets/cleanup-counts.png)

   Read both counts before confirming. Here, one batch with two documents qualifies for deletion. A different batch stays because it has a pending review or review lock.

7. Scroll down to the confirmation field. Type the pipeline name exactly as
   shown, including spaces and capital letters. **Delete processing data**
   becomes available only when the name matches and at least one batch qualifies.
8. To change the date, click **Back**, choose another date, and preview again.
   To cancel from the preview, click **Back**, then **Cancel**, or press **Esc**.
9. To proceed, click **Delete processing data** once and wait for the result.
10. Check for **Processing data cleaned up** and review the deleted counts.
    **Files deleted: 0** confirms that files on disk were left in place. Click
    **Done** to close the window.
11. Open **Batches & Reports** from the left menu to check the remaining history. Deleted
    batches no longer appear. Open **Admin Audit Log** to inspect the recorded admin
    cleanup event if needed.

### Understand the excluded batches

The app checks every document in a batch, including documents created by
splitting a PDF. These messages explain why an entire batch stays:

| Preview category | Why the entire batch stays |
| --- | --- |
| Pending review or review lock | A review is not completed, or a review lock remains live |
| Active or resumable work | Processing or a split decision still needs work, or a reviewed document is waiting for processing to continue |
| On or after cutoff | Recorded processing activity is on or after the exclusive cutoff |
| Incomplete or linked history | The app cannot safely separate the batch from other history; ask your support team to investigate if it needs removing |

Failed processing is not automatically eligible for deletion. Any pending review
or work waiting to continue still protects the batch. Each excluded batch is
counted once, under its first applicable reason.

### If you cannot continue

| What you see | What to do in the app |
| --- | --- |
| Archive asks you to save or discard changes | Close the message, click **Save Draft**, or use **Refresh** and accept the discard confirmation, then retry |
| Archive confirmation is unavailable | Read the red messages; set **Availability status** to **Inactive** and pause or move every enabled linked watch folder |
| Cleanup shows zero eligible batches | Review **Excluded whole batches**; use **Back** to choose a later allowed date, or finish outstanding processing/reviews and preview again |
| **Delete processing data** stays disabled | Check that eligible **Batches** is greater than zero and type the displayed name exactly |
| Preview expired or processing data changed | The window returns to date selection; choose the date again, click **Preview cleanup**, review the new counts, and re-enter the name |
| Retained records reference this history | No history was deleted by that attempt. Cancel and contact your support team with the message |
| A pipeline is missing from the list | Tick **Show archived**, then check **Pipeline template** again |

Previews expire after 15 minutes. If someone changes the pipeline or processing
history while you are reviewing it, the app asks for a new preview before
deleting anything. A rejected cleanup attempt does not partially delete history.

## What cleanup removes and retains

Cleanup removes the selected batches' processing records: document history,
processing steps, extraction results, completed reviews, split decisions, CSV
lookup revisions and candidate evidence, and the app's links to their files.

Deleted history disappears from **Batches & Reports**, batch/document pages, review pages,
and processing timelines. Application PDF/artifact links for removed records
stop resolving. Cleanup cannot be undone in the app; recovery requires an
appropriate database backup and a planned restore that accounts for newer work.

Cleanup retains:

- Pipeline settings, saved drafts, published versions, and review forms.
- Watch-folder settings and health information. Cleanup does not pause,
  disconnect, retire, or delete a watch-folder setting.
- Original audit records, even when the processing history they describe has
  been removed. A new event in **Admin Audit Log** records the cleanup cutoff and
  record counts.
- Physical source/split PDFs, archives, CSV/JSON exports, and other files.
  The result shows **Files deleted: 0**. Accepted web-upload PDFs stay on disk
  across web restarts, including after cleanup removes their file registrations.
  To retrieve a retained PDF after its preview link disappears, contact IT
  support for access to the retained file or its archive copy.
- Reference registers. Keep historical reference bytes under your backup
  policy when they may be required to rematch an open review.
- A small record of previous uploads to prevent accidental duplicates. If an
  old upload's history was cleaned up, the upload page explains this and waits
  for you to deliberately start a new upload.

Deleting history makes database space available for future work. The database
file may stay the same size, and PDFs and exports remain on disk. There is no
**Compact database** button in this workflow. If you need to reduce the database
file's size, ask your IT support team to arrange separate maintenance.

[What each button does](README.md#what-each-button-does)

<details>
<summary>About this page</summary>

| Item | Value |
| --- | --- |
| Audience | Application administrators |
| Owner | Application maintainers |
| Status | Current |
| Last verified | 2026-11-25 — repository/source review; no live deployment check. R3 lookup retention checked against persistence tests and the existing cleanup contract |
| Applies to | Current application screens |

</details>
