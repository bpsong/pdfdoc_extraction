# Validate settings and inspect administrative history

Use **Validate** or **Save and validate** while editing a pipeline or review form. To find out who changed a setting, open **Admin Audit Log**.

On **Overview & Settings**, **Global configuration history** shows global version counts.
**Named pipeline templates** counts each active or inactive
template once, regardless of how many versions it has. Follow **View active
and inactive templates** to inspect their status and versions. Archived
templates are available separately through **Show archived** in the editor.

## Validate the draft you are changing

Click **Validate** in the draft you are editing. The app checks the saved
settings. **Save and validate** appears when the draft has unsaved edits and
saves them before checking. Open each finding, correct blocking errors and check
again. After publication, use a sample PDF to check what the app actually reads
and saves.

| Finding or outcome | What you should do |
| --- | --- |
| Blocking error | Correct the indicated task/field or missing dependency; save and validate again. Publication remains blocked. |
| Warning | Decide whether the reported situation is intentional. For example, duplicate output tasks may be deliberate; a questionable task order still needs checking. |
| No blocking findings | Proceed to publication and controlled document testing. This does not establish extraction accuracy, provider reachability or usable output. |
| Review field differences | A successful check can still show a difference count. Choose **View step** to open the affected **Review Gate** and compare its chosen form version with enabled extraction fields. Missing columns are advice; unknown coverage needs checking. |
| Newer revision reported | Reload the draft and review the changes before publishing. Record any local edits first so they are not lost, then validate the current draft again. |
| Missing/inactive review form | Publish and activate the form, then choose its exact published version in Review Gate. |
| Input/output/runtime-limit finding | Read the extraction guide's limits. Change only settings that preserve required evidence and fit the deployment; ask IT about memory/model capacity. |

After any draft edit, save and check that revision again. A successful check does
not prove that a **Review Gate** matches extraction; inspect the difference
count and use **View step** when it appears. Record the published pipeline and
form versions used in acceptance so later results can be compared. For a
complete acceptance matrix, see
[Verify before routine use](managing-pipelines.md#verify-before-routine-use).

The separate **Configuration Checks** page provides additional checks for IT support.
**Check config.yaml** checks the active deployment configuration. **Check global
pipeline configuration** uses the saved global draft when one exists and the
active global pipeline otherwise. A blocked global result can coexist with a
validated named draft. Check the template name and revision in the pipeline
editor before using **Validate** there.

**Check review forms** checks configured forms. **Check pasted YAML** uses the
text you enter without saving it. Read the source and outcome above the findings.
Run the check again after editing the text or changing either check option.
If the input is rejected, check indentation and punctuation and use top-level
key-value pairs. If the check is unavailable, retry it before drawing conclusions.

## Inspect the task catalog

**Task Catalog** lists available processing steps. Search for a step and check
whether it is **Importable**. Tab through the filters to the task name and press
Enter or Space to read its purpose. **Open pipeline editor** opens the editor
without changing the draft. Choose the pipeline and select the step under
**Add task** to configure it. Give support the task name if
the app cannot load it. **Importable** does not check whether Ollama is running,
a model is installed or a cloud connection accepts a document. Compare the
catalog with [the task guide](task-guide.md) for selection, prerequisites,
ordering and concrete setup steps. Custom task availability depends on deployment
approval; arrange that with maintainers rather than adding implementation names.

## Inspect administrative changes

1. Open **Admin Audit Log**.
2. Filter by **Event Type**, **User**, **From** or **To** and click **Apply**.
3. Compare the action and target. Folder entries show the recorded folder name
   and binding identifier when available. **Target unavailable** means the
   record lacks a recognized target. The user column identifies the actor.
4. Click **Details** for the event code. Expand **Raw event record** to inspect
   the existing data. Choose **Back to event** to return to the row.
5. Use **Previous**, **Next**, **Clear** or **Refresh** as needed.

This screen displays selected administrative events. An empty result does not
prove that no change occurred; ask support for a fuller investigation when
needed. Use **Batches & Reports** for document-processing history.

Record the affected pipeline/form/folder, its version, the action, time and
message when requesting help. Use an approved channel for any sensitive details.

[What each button does](README.md#what-each-button-does)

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
