# Investigate runtime incidents

| Item | Value |
| --- | --- |
| Audience | IT support and deployment owners |
| Owner | Application maintainers |
| Status | Current |
| Last verified | 2026-12-28 verified numeric editing in local Chromium. 2026-12-27 verified interrupted saves in local Chromium. 2026-12-14 portable setup reviewed. 2026-11-29 — repository/source review; no live deployment check. Reviewed recorded CSV digest and lookup recovery. 2026-11-25: CSV lookup recovery scenarios verified in synthetic workflows. |
| Applies to | Production application; SQLite schema 12 |

## Establish scope and preserve evidence

Confirm the active deployment YAML/database, run ID, failed component and first
observed time. Capture the batch, document, job or review identifier and pinned
pipeline version. Use Reports/Failures, admin runtime health and role logs;
developers can trace persistence using [execution walkthroughs](../developer/execution-walkthroughs.md).
Keep resolved secrets and raw document values out of shared evidence.

## App does not become ready

For `DocFlow.exe`, check the console first. A port conflict can stop launch
before a supervisor log exists. For `WinError 10048`, check the listener with
`Get-NetTCPConnection -LocalPort 8765 -State Listen`. Leave unrelated
services running. With DocFlow stopped, select an unused `web.port` in
`DocFlowData\config.yaml`, then restart and use the URL shown in the console.
Keep the loopback host and original database path. If the configuration is
missing, [restore the matching backup](backup-and-restore.md#portable-backup-and-restore).

1. Inspect the supervisor log, then web/worker logs for the first failure.
2. Run [config-check](config-check-troubleshooting.md) against the intended YAML.
   Check required folders, deployment-account permissions, database access and
   the exact supported schema.
3. Use the matching artifact and normal parent migration path. Back up before
   upgrade repair. The validator does not migrate and an older artifact cannot
   safely open an unsupported newer schema.
4. Restart through the supervisor after addressing the cause. Verify every
   component before resuming intake.

## Upload accepted but no processing begins

1. Confirm the batch exists before asking the operator to submit again.
2. Inspect worker heartbeat/logs and queued job/lease state through supported
   diagnostics. The web process accepts uploads; the worker runs queued roots.
3. Check for supervisor shutdown, provider delays and exhausted attempts.
   Expired job leases can requeue after interruption, subject to attempt limits.
4. Restore worker availability and observe the existing job before choosing a
   new submission. External side effects may already have happened; lease
   recovery does not guarantee exactly-once provider/storage execution.

## Incoming-folder file never appears in Reports

Check the binding is enabled, assigned to the intended eligible published
version, and healthy in the current run. Test listing access under the app
account, then inspect the coordinator log/health observations. Check file type,
copy completion and conflicts with another bound path. **Check now** does not
ingest a PDF or prove move/delete permissions. Verify with one approved synthetic
file after fixing the cause; avoid duplicate customer submissions.

## Whole-number warning

Check the field name, row and configured type. A local whole-number warning
blocks submission. If the source requires fractions, refer the form to its
owner before completing the review. Never advise rounding the source data.
For page size and review timeout, check for positive whole numbers across
the patch. An invalid value returns HTTP 400 to API clients and leaves
the entire update unapplied. A separate earlier timeout may still need
the checks below.

For a price warning, check the pinned form's decimal places and step
against the source. Do not round a price on the operator's behalf.
An unfinished number may still be visible in the editor even when the
browser cannot provide its text for comparison or recovery. Keep the
tab open and ask the user to check the original field before leaving.

## Review timeout pending or invalid

If settings show **Unavailable**, ask the administrator to retry the
settings read or refresh the dashboard. A loaded overview alone cannot
confirm the timeout. After a canceled conflict, check the **Saved** value
separately from any unsaved number in the field. Confirm the intended
saved value with the administrator before arranging a restart.

Compare **Active** and **Saved** in Overview & Settings. An unsupported
startup timeout falls back to 60 minutes. Saving any dashboard setting
requires a valid timeout. Preserve current work and have an administrator
explicitly correct the timeout to a whole number from 1 to 525600. If the settings
page cannot load, check the deployment configuration and escalate to the
deployment owner. Avoid editing lock records directly. Schedule the service
restart, click **Refresh** in the dashboard and verify that both durations
agree on each instance. If the active value is unconfirmed, verify service
availability and repeat the read before scheduling another restart. Check
a fresh claim against the expected expiry. Existing locks keep their timestamps.

## Save interrupted before confirmation

Ask the user to keep the original tab open and pause further writes.
A gateway response (HTTP 502, 503 or 504) can arrive after a successful
write. Verify the stored outcome before advising another submission.
The original request can also finish after a recovery read. A matching
value alone cannot establish that processing ended. For settings, keep
the tab open and compare the next Refresh with the update history.
Discarding local edits cannot cancel an earlier request. For a review,
preserve the row-change summaries along with current corrections and
compare rows before reapplying anything. Never infer identity from a
row number alone after insertions or removals.
For **Check claim** after Release, preserve any needed read-only corrections
securely, then reload to confirm ownership before resuming work.
Record the time, affected screen and permitted item identifier. Never
request a PDF, password, token or raw field values in the ticket.
For **Human Review**, wait for the draft check. If the claim or revision
cannot be verified, have the operator use Tab, Ctrl+A and Ctrl+C in
**Your edits · Read only** to preserve each correction securely before
reloading. Confirm ownership and the stored draft before reapplying edits.
For **Overview & Settings**, use **Refresh** and compare the values with
the authorized admin. Check the corresponding audit event. **Keep my edit**
requires a separate save. A settings conflict (HTTP 409) leaves the
whole update unapplied. If an older client lacks expected values (HTTP
400), preserve edits and reload the current page or update the client
using the [settings contract](../reference/api-contracts.md#admin-settings-updates).
Avoid retrying an unconfirmed write blindly.
Escalate an unresolved discrepancy without forcing a release or changing
the database manually.

## Review or saved split decision does not continue

Confirm the review kind, claim, draft revision and saved decision/application
phase. An extraction review resumes at the next task; manual split re-enters
its own pinned task to apply the accepted decision. Do not confuse HTTP 202 or
**Decision saved** with completed downstream work.

Use the offered manual **Retry continuation** only for unapplied accepted work
with no active attempt or queued children with no task runs. Started, failed
downstream, completed or ambiguous attempts require maintainer investigation;
the retry does not replay them. An abrupt crash can leave orphan split files.
See the exact [recovery boundary](../reference/tasks/splitting.md).

## CSV lookup is blocking release

1. Find the document and lookup task in its pinned pipeline version. Check the
   configured register under the worker and web accounts. A required missing
   result, ambiguity, and an unreadable or invalid CSV have different remedies.
2. For a pending valid lookup, compare the PDF, review inputs and candidate
   evidence. Correct inaccurate input and use **Revalidate**. If the match list
   is truncated, narrow the input or work with the register owner to repair the
   duplicates. A valid optional miss can use the configured continuation policy
   or the review action **Skip lookup** when offered.
3. If the original file is unavailable for rematching, locate its approved
   backup and verify it matches the register originally read for that review.
   The authenticated review detail API provides the recorded register digest
   as `recorded_source_sha256`. See the
   [lookup review contract](../reference/api-contracts.md#csv-lookup-on-extraction-reviews).
   On Windows, `Get-FileHash -LiteralPath <approved-csv-path> -Algorithm SHA256`
   verifies the recovered file. Coordinate any restore to the pinned path with
   the register owner because it can change results for new documents. When the
   replacement is approved instead, the reviewer uses **Use current reference
   file** with a reason and checks the new result before **Complete Review**.
4. If the file changes again during review, revalidate, approve the current
   replacement when prompted, and check the new evidence before completion.
   Recorded choices for unchanged inputs and
   completed lookup decisions can use their persisted evidence. If a completed
   review did not continue, confirm document state and registered outputs,
   then use the [document resume contract](../reference/api-contracts.md#csv-lookup-on-extraction-reviews).
   A pipeline change applies to new assignments. Escalate disputed or failed
   work using safe identifiers and preserve the existing files and decision history.

## Extraction failed or saved output is missing

Inspect the failed task, provider availability, configured secret alias/model,
timeouts and write permissions. Check existing files and registered artifacts
before retrying. Successful extraction does not prove storage completed.
History cleanup removes app file links while retaining physical files; ask the
admin whether cleanup occurred before treating those links as an incident.

## Close the incident

Verify readiness, affected work, review continuation and readable outputs.
Coordinate resumed intake and record the cause, recovery action and any work
needing reconciliation. Escalate ambiguous state to maintainers with safe IDs
and logs. Do not repair SQLite rows or delete workflow files while the app is
running; use supported recovery or a planned stopped-state repair/restore.
