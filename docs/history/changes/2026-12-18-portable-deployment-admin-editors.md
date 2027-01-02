# Portable Windows package and admin editor usability, 2026-12-14 to 2026-12-18

| Item | Value |
| --- | --- |
| Audience | Operators, administrators, IT support and maintainers |
| Owner | Application maintainers |
| Status | Historical record |
| Last verified | 2026-12-18 — repository/source review; no live deployment check. Build, offline login and packaged editor checks are recorded in the linked task and verification records. |
| Applies to | December 2026 release and SQLite schema 12 |

## What changed

- **Portable Windows package.** `DocFlow.exe` expands its private Python runtime
  under `DocFlowData\runtime-<hash>` beside the executable, creates loopback-only
  configuration and a fresh database in `DocFlowData`, and opens the browser when
  the services are ready. First-launch setup prompts for a LlamaCloud key,
  verifies project access without uploading a PDF, and saves the key with
  Windows DPAPI for the current Windows account in
  `DocFlowData\llamacloud.dpapi`. `--set-key` replaces it; `--no-browser` skips
  opening the browser. The generated configuration opts into
  `use_llamacloud_environment: true`, so an inherited `LLAMA_CLOUD_API_KEY`
  supplies `llamacloud-primary` only when YAML does not define that alias. An
  omitted or null `pipeline_secrets` setting is treated as no aliases for that
  opt-in lookup; a non-mapping value is rejected as
  `Invalid pipeline secret aliases.`
- **Pipeline and Review Forms editors.** Both editors keep important actions
  visible in an action bar and offer **Save and validate**. Pipeline offers
  **Diff** or **Save and compare** for draft changes, **View step** for
  review-field differences and **Technical changes** in its publication dialog.
  Review Forms shows the form identity, proposed changes and usage before
  **Publish form version**. The Review Gate comparison reads enabled
  upstream extraction and CSV lookup steps and treats missing fields or columns
  as advisories. **Open in Review Forms** and **Return to pipeline** pass only
  selection context between the independent editors. The form editor can hide
  its library, reuse extraction fields from a saved source while retaining
  valid pending selections across edits and saves, preview structure-only
  sample values at full or narrow review-pane width, and add table columns
  through **Add column**, **Add next column** and **Column options**. The
  toolbar labels are **Text**, **Number**, **Integer**, **Yes/No**, **Enum**,
  **Group**, **List** and **Table**.
- **Reports progress sync.** **Recent Batches** calculates
  `progress_percent` with the same pinned steps and split-document rules as the
  processing dashboard, models review and worker state, refreshes every five
  seconds while a listed batch is active and once a minute when all listed
  batches are finished, pauses while the browser tab is hidden, and shows
  **Last updated** beside **Refresh**. Active-batch cell updates preserve focus.
- **Smaller fixes.** The admin password field is labelled **Current admin
  password** for both operator and admin password changes. The operator review
  source-value tooltip remains inside the pane when the source gets its own row.
  SQLite schema 12 remains current, with no supported downgrade.

## What the Windows test established

The [Phase 6 acceptance run](../../../tasks/uat-admin-usability-phase6.md)
verified the admin editing and publication workflow. Both live invoice attempts
timed out during local extraction, before operator review. A successful form
preview does not establish extraction accuracy or completion of the workflow.
See the [build comparison](../../it-support/deployment-and-upgrades.md#editor-build-evidence)
before applying these results to another package.

## Who is affected and what to do

- Operators can find the refreshed batch view in
  [Monitor processing and find results](../../operator/monitoring-and-results.md#find-your-batch)
  and the release summary in the [Operator guide](../../operator/README.md).
- Administrators should check the expanded
  [button reference](../../admin/README.md#what-each-button-does), the
  [gate comparison procedure](../../admin/managing-pipelines.md#compare-a-review-gate-with-extraction),
  [field reuse and preview](../../admin/managing-review-forms.md#reuse-extraction-fields-and-preview-a-draft),
  [validation guidance](../../admin/validation-and-audit.md), the updated
  **Table** wording in [business checks](../../admin/business-checks.md) and the
  **Current admin password** prompt in
  [Manage passwords and application settings](../../admin/accounts-and-settings.md#change-a-password).
- IT support should use
  [Try a portable Windows deployment](../../it-support/deployment-and-upgrades.md#try-a-portable-windows-deployment)
  and [Upgrade or roll back the EXE](../../it-support/deployment-and-upgrades.md#upgrade-or-roll-back-the-exe),
  keep `DocFlowData` private to the Windows account that saved the key, include
  the full data folder in
  [portable backup and restore](../../it-support/backup-and-restore.md#portable-backup-and-restore),
  and apply the omitted/null `pipeline_secrets` nuance in the
  [config-check reference](../../../tools/config_check/README.md) and
  [finding catalog](../../../tools/config_check/examples/ERROR_CODES.md).
- Developers and maintainers should review the shared admin-editor modules and
  asset version `admin-6a` in
  [frontend development](../../developer/frontend-development.md), the new
  source areas in the [codebase map](../../developer/codebase-map.md), the
  packaged editor smoke check in
  [testing and verification](../../developer/testing-and-verification.md), and
  the portable launcher boundaries in
  [security and trust](../../architecture/security-and-trust.md#portable-windows-launcher-boundary)
  and
  [runtime topology](../../architecture/runtime-and-boundaries.md#portable-windows-runtime).

The implementation checklist for the editor work is in the
[admin usability task list](../../../tasks/tasks-admin-usability.md), with
edge acceptance evidence in the
[Phase 6 record](../../../tasks/uat-admin-usability-phase6.md). API field changes
are recorded in [API contracts](../../reference/api-contracts.md#report-and-admin-summary-fields)
and deployment settings in the
[deployment configuration reference](../../reference/deployment-configuration.md#global-sections).
