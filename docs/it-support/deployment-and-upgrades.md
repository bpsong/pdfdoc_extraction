# Deploy, upgrade and roll back the application

| Item | Value |
| --- | --- |
| Audience | IT support and deployment owners |
| Owner | Application maintainers |
| Status | Current |
| Last verified | 2026-11-29 — repository/source review; no live deployment check. Reviewed release assets, archive blockers and cleanup previews. 2026-11-18: isolated browser and retention restart verification. |
| Applies to | Production application; SQLite schema 12 |

## Prepare a compatible release

1. Obtain the approved code/static/template artifact and its verification
   record. Developers prepare assets using [frontend development](../developer/frontend-development.md).
2. Record the current artifact, schema, configuration and a verified consistent
   [backup](backup-and-restore.md). Plan how to handle work accepted afterward.
3. Exercise the upgrade on an isolated staging database with synthetic input.
   Validate the configuration, normal parent startup, both roles, processing,
   review and outputs. Do not point regression checks at production state.
4. Pause intake, stop the current supervised deployment, and deploy matching
   server code, templates and static assets. Make referenced assets available
   before serving templates that need them.
5. Start the [application supervisor](starting-and-stopping.md) with the deployment's
   configuration. It upgrades the database before starting the web service and worker.
6. Check readiness, logs, role access and representative work; coordinate
   resuming intake and monitor errors, queued work and folder health.

This app's default topology is one local supervised deployment sharing SQLite.
Release planning must preserve its single worker/migration ownership; a staged
rollout does not establish multi-host database or worker support.

### Check browser assets before reopening intake

In staging, sign in and open the changed screen in a fresh browser session.
Check the browser network log for missing scripts or styles and the console for
module-loading errors. On the processing dashboard, watch successive status
requests while a synthetic batch runs. Each poll should finish before the next
one starts. Repeat the screen check after deploying the matching templates and
assets. Keep the previous artifact and its release values available through
verification.

## Pipeline archive and cleanup release

The server requires schema **12**. After starting the supervisor, check that both
the web service and worker report ready before reopening intake.

Schema 12 preserves existing processing jobs and allows the worker to continue
approved extraction reviews. In staging, approve a synthetic review and verify
that the browser returns to the queue before a slow downstream task finishes.
Check that the worker finishes the workflow and registers the expected outputs.

Schema 11 lets lookup pipelines record matches and gives reviewers tools to
resolve ambiguous matches. The upgrade preserves existing documents, pinned
pipeline versions and review records. Before activating a lookup pipeline,
verify [register access](configuration-and-access.md#prepare-a-csv-lookup-register)
and run one synthetic invoice with a unique match and one with an ambiguous
match through the published version.

Schema 10 adds an empty `pending_upload_files` journal. Startup uses it to
remove finalized files from interrupted new submissions. It leaves older
unregistered PDFs in place because they may have been retained by history
cleanup. Recover any PDF already lost on an earlier release from an archive or backup.
Upgrades from releases before schema 9 also preserve the audit history and
add expiring cleanup previews.

### Staging smoke checks

Use an isolated staging deployment with synthetic data. On desktop and mobile,
open the archive preview for an active pipeline. It should ask you to set the
pipeline to inactive. An enabled watch folder bound to the pipeline also blocks
archiving. After archiving an eligible staging pipeline, select **Show archived**
and verify its settings are read-only. Open the cleanup preview and check the
counts before confirming the pipeline name. If the eligible records change,
verify that cleanup asks for a fresh preview. After a successful cleanup,
check the reported counts. See the
[retention guide](../admin/archiving-and-retention.md).

### Maintainer handoff

Ask maintainers for the release verification record before promotion.
Match these cache query
values to the server, templates, and committed assets in the release artifact.

| Asset | Cache query value |
| --- | --- |
| Pipeline entry, controller and feature imports | `liteparse-backend-3` |
| Human Review entry and local module imports | `durable-review-1` |
| Upload entry and feature imports, including purged-receipt recovery | `pipeline-cleanup-1` |
| Shared `app.css` | `r3-lookup-1` |
| Shared `vendor.css` | `tailwind-3.4.17-daisyui-4.12.10-r3-lookup-1` |

Maintainers run the following regression checks with synthetic configuration and
database fixtures:

```powershell
.\.venv\Scripts\python.exe -m pytest -q test\db\test_pipeline_cleanup_migration.py test\services\test_pipeline_cleanup_service.py test\integration\test_pipeline_cleanup_api.py test\visual\test_pipeline_cleanup_visual.py test\visual\test_pipeline_metadata_visual.py test\visual\test_pipeline_controller_modules.py --tb=short
.\.venv\Scripts\python.exe -m pytest -q test\integration\test_batch_upload_api.py test\services\test_upload_receiver.py --tb=short
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
npm run build:css
```

Maintainers also run the full pytest suite before promotion. See the
[verification record](../../tasks/archive/tasks-pipeline-archive-cleanup.md).

## Pilot and roll back LiteParse OCR

Record the exact Tesseract publication used for new uploads and the exact
version bound to the pilot watch folder. Provision Nano and verify both OCR
engines under the worker account before enabling the pilot. Copy the
representative pipeline into a pilot template and publish it with
`ocr_backend: ocria-nano`, the qualified model and token settings, and its
review gate. A separate template lets you control upload availability for
the pilot independently of the known-good template.
[Worker setup](installation-and-provider-setup.md#liteparse-with-ollama)

1. Submit a document through **Upload & Process** against the exact Nano
   publication. Verify the recorded backend, review routing and outputs.
2. Rebind one watch folder to the Nano publication and test a new arrival.
   Record its version, extracted invoice data after review, and exported files.
3. To roll back, restore the watch binding to the recorded Tesseract
   publication. Restore operator upload access to the known-good template and
   remove the pilot template from operator upload selection.
4. Verify one new upload and one new watch arrival use Tesseract. Complete an
   already accepted Nano review and verify that its corrected output still
   uses the Nano publication. Keep the backend-aware runtime and both OCR
   installations available while pinned work can run or resume.

An OCR error calls for checking the scan and worker model installation.
An Ollama token-limit failure calls for checking the selected pages and
qualified output budget. Check those failure categories separately while
comparing processing time and review corrections.
[LiteParse troubleshooting](../reference/tasks/liteparse-extraction.md#troubleshooting)

### Workspace LiteParse invoice pilot

The workspace pilot uses **LiteParse Invoice Review JSON v2**
(`liteparse-invoice-review-json`). Its dedicated `watch_fts_liteparse_nano`
folder is under the repository root and is enabled on that exact version.
The shared FTS GLM-OCR intake has its own binding.

| Item | Workspace setting |
| --- | --- |
| OCR | OCRia-nano 1.0.1 through LiteParse 2.22.0, at 300 DPI |
| Ollama | Local `qwen3.5:9b-q4_K_M`, 32,768 context and 4,096 output tokens |
| Review and output | Required Human Review, then JSON in `data/liteparse_invoice_json` |
| Watch-folder rollback | Pause the dedicated folder, select **LiteParse Invoice Review JSON v1** (Tesseract), save, resume, and verify with a controlled scan |
| Browser-upload rollback | If v1 is unavailable in **Upload & Process**, save and validate a draft with the v1 settings and publish it as a new version before directing operators to it |

The live smoke test on 2026-12-02 used OCRia-nano 1.0.0 with LiteParse 2.21.4
on a single synthetic raster invoice.
The watcher assigned v2, Nano extracted all five header values, and Human
Review corrected the quantity and unit price. The registered JSON contained
both corrections. The pilot continues with reviewed invoices. Compare row
corrections, budget failures and elapsed time before expanding intake.
[Qualification and smoke-test record](../../tasks/design-liteparse-nano-migration.md#phase-5--roll-out-and-retain-a-working-rollback)

### Verify retained files after restart

For the retention restart check, upload a synthetic PDF through the browser
using a staging pipeline and record the SHA-256 of its stored original. Once
the batch is finished and eligible, clean up its history through **Pipeline**.
Verify **Files deleted: 0** and confirm the next preview shows zero eligible
batches for that fixture. Restart the web process and check the stored PDF
again. Its SHA-256 should match even though the old preview links are gone.

The isolated November 18 check completed the cleanup at 390 × 844 and
inspected the result at 1366 × 950. The stored PDF's SHA-256 matched after
restart, and startup removed a separate synthetic interrupted upload with a
pending journal record.

## Business-rule runtime compatibility

Business rules can send documents to review and block completion until findings
are resolved. After upgrading, verify that an administrator can open **Add rule**,
that operators see neutral rule titles, and that warnings and blocking findings
behave as configured. The business-rule release itself required no schema migration.

Startup verifies that every published form's business rules have compatible
validator versions and field bindings. Keep implementations required by older
published forms in the release; publishing a replacement form does not remove
that requirement. The same check runs when loading an exact form version.
Do not bypass it or alter immutable stored versions to force startup.
Conditional enum validation now covers both `choices` and `enum`, including
label-only choices and equivalent numeric values. Preflight stored definitions
with `--all-stored` before upgrading. Previously accepted invalid enum constants
can now block exact loading/startup; publishing a replacement alone does not
remove invalid historical versions. If preflight finds one, keep the previous
release and backups until the maintainer has prepared a migration/recovery plan.
Do not rewrite published rows or assume processing-data cleanup removes forms.
An older release that understands format 2 but lacks a referenced date,
conditional, comparison, or specialized validator also refuses that version.
Keep reviewed validator code, catalog metadata, and compatible generic frontend
widgets together in the release. Operators cannot access the admin catalog.
Catalog retries must retain existing drafts unchanged.

**Maintainer release detail.** The schema editor uses `generic-rules-1`; use the
current Human Review and shared CSS values in the table above. A release needs
`compare_number:v1` if any published form references it. The catalog does not
migrate existing forms or hashes. Validators ship in the backend registry.

Business-rule forms now publish with mandatory outer format 2, which older
loaders reject. Existing format-1 rule forms remain available for inspection
and republishing, but execution refuses them. Republish each required form,
select the resulting version in a pipeline draft, and publish the pipeline.
Existing versions and in-flight assignments are not silently upgraded. Resolve
old assignments operationally before processing/resuming them with rules.
Forms without rules retain format 1. Do not downgrade to a release that cannot
load published format-2 forms. Test using isolated state and synthetic documents.
Operators can inspect field/row findings and revalidate unsaved edits. Verify
stale-result handling, saved drafts, and warning/blocking completion after upgrade.

## Rollback

For a feature-only frontend regression, restore that feature directory and its
template from the previous artifact, preserving their previous shared release
value. Include any controller outside the feature directory, such as
`pipeline_config.js`, and its matching imports. Other feature entries do not
need to change. For a shared-module,
template-shell, CSS, or server/API regression, restore a complete compatible
artifact. Check database schema compatibility before starting it.

Schema 11 has no supported downgrade. Run an older artifact only with its
supported schema. Recover a schema-changing deployment using a matching
artifact and verified consistent database backup, with a plan
for any work accepted since that backup. Restoring static assets does not undo
confirmed processing-data cleanup; that action has no in-app undo. Keep database
backup/restore planning separate from frontend asset rollback.

After rollback, run the release checker and smoke-test the affected route in a
fresh browser context. A rollback is complete only when the template entry and
every feature-local import resolve to the same release value and no module 404s
appear in the browser console or network log.


For operator/admin smoke procedures use their [reading paths](../README.md).
Record release-specific compatibility and required action under
[change records](../history/README.md), rather than extending every guide's history.
