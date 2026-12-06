# Moved: PDF Processing System: User Guide

| Item | Value |
| --- | --- |
| Audience | Readers following an earlier documentation link |
| Owner | Application maintainers |
| Status | Compatibility navigation |
| Last verified | 2026-10-10 — repository/source review; no live deployment check |
| Applies to | Previous documentation addresses; follow current links below |

This address is retained for navigation. Use the
[current documentation](operator/README.md) or choose another
[reading path](README.md).
The [original document](history/archive/2026-10-10/docs/user_guide.md)
is preserved unchanged for historical reference.

## Previous section links

<a id="pdf-processing-system-user-guide"></a>

[PDF Processing System: User Guide](operator/README.md)

<a id="table-of-contents"></a>

[Table of Contents](README.md)

<a id="history-of-changes"></a>

[History of Changes](history/changes/user-guide-history.md#history-of-changes)

<a id="quick-start-guide"></a>

[Quick Start Guide](operator/quick-start.md)

<a id="find-the-right-section"></a>

[Find the right section](operator/quick-start.md)

<a id="1-overview"></a>

[1. Overview](operator/README.md)

<a id="2-system-architecture--data-flow"></a>

[2. System Architecture & Data Flow](architecture/workflow-and-state.md#ingestion-and-workflow-execution)

<a id="components"></a>

[Components](architecture/runtime-and-boundaries.md)

<a id="data-flow-diagram"></a>

[Data Flow Diagram](architecture/workflow-and-state.md#ingestion-and-workflow-execution)

<a id="what-happens-to-your-document"></a>

[What happens to your document?](operator/monitoring-and-results.md)

<a id="3-operator-guide"></a>

[3. Operator Guide](operator/README.md)

<a id="31-using-the-watch-folder"></a>

[3.1. Using the Watch Folder](operator/submitting-documents.md#use-an-incoming-folder)

<a id="32-using-the-web-interface"></a>

[3.2. Using the Web Interface](operator/submitting-documents.md#upload-through-the-browser)

<a id="compact-upload-steps"></a>

[Compact upload steps](operator/submitting-documents.md#upload-through-the-browser)

<a id="finding-failures-from-a-batch"></a>

[Finding failures from a batch](operator/troubleshooting.md#investigate-a-failed-document)

<a id="33-operator-workflows-in-the-unified-app"></a>

[3.3. Operator Workflows in the Unified App](operator/README.md)

<a id="human-review"></a>

[Human Review](operator/reviewing-extracted-data.md)

<a id="manual-split-review"></a>

[Manual Split Review](operator/manual-splitting.md)

<a id="review-gate-example"></a>

[Review Gate Example](admin/first-invoice.md)

<a id="schema-based-review-migration"></a>

[Schema-Based Review Migration](reference/review-schema-format.md#legacy-schema_file-migration)

<a id="split-results"></a>

[Split Results](operator/monitoring-and-results.md#check-documents-created-by-splitting)

<a id="failures"></a>

[Failures](operator/troubleshooting.md#investigate-a-failed-document)

<a id="4-administrator-guide"></a>

[4. Administrator Guide](admin/README.md)

<a id="41-starting-and-stopping-services"></a>

[4.1. Starting and Stopping Services](it-support/starting-and-stopping.md#starting-and-stopping-services)

<a id="42-required-folders-and-permissions"></a>

[4.2. Required Folders and Permissions](reference/deployment-configuration.md#required-folders-and-permissions)

<a id="421-pre-existing-vs-auto-created-folders-consolidated"></a>

[4.2.1 Pre-existing vs Auto-created folders (consolidated)](reference/deployment-configuration.md#pre-existing-vs-auto-created-folders-consolidated)

<a id="43-configuration-management"></a>

[4.3. Configuration Management](reference/deployment-configuration.md)

<a id="431-high-level-structure"></a>

[4.3.1. High-level Structure](reference/deployment-configuration.md#high-level-structure)

<a id="432-global-sections"></a>

[4.3.2. Global Sections](reference/deployment-configuration.md#global-sections)

<a id="433-pipeline-configuration"></a>

[4.3.3. Pipeline Configuration](reference/pipeline-definition-format.md)

<a id="44-managing-application-accounts-and-passwords"></a>

[4.4. Managing Application Accounts and Passwords](admin/accounts-and-settings.md)

<a id="first-time-account-setup"></a>

[First-Time Account Setup](it-support/account-recovery.md#first-time-account-setup)

<a id="change-a-password-normally"></a>

[Change a Password Normally](admin/accounts-and-settings.md#change-a-password)

<a id="recover-access-when-the-administrator-cannot-sign-in"></a>

[Recover Access When the Administrator Cannot Sign In](it-support/account-recovery.md#recover-access-when-the-administrator-cannot-sign-in)

<a id="password-and-login-rules"></a>

[Password and Login Rules](admin/accounts-and-settings.md)

<a id="production-web-hardening"></a>

[Production Web Hardening](it-support/configuration-and-access.md#production-web-hardening)

<a id="45-database-state-and-artifact-storage"></a>

[4.5. Database, State, and Artifact Storage](architecture/persistence-and-artifacts.md)

<a id="451-database-initialization"></a>

[4.5.1. Database Initialization](developer/database-migrations.md)

<a id="452-what-sqlite-stores"></a>

[4.5.2. What SQLite Stores](architecture/persistence-and-artifacts.md#persistence-and-artifacts)

<a id="453-filesystem-artifact-boundaries"></a>

[4.5.3. Filesystem Artifact Boundaries](architecture/persistence-and-artifacts.md#animated-artifact-storage-lifecycle)

<a id="454-operator-and-administrator-state-views"></a>

[4.5.4. Operator and Administrator State Views](operator/monitoring-and-results.md)

<a id="455-administrator-workflow-details"></a>

[4.5.5. Administrator Workflow Details](admin/README.md)

<a id="create-and-publish-a-pipeline-visually"></a>

[Create and publish a pipeline visually](admin/managing-pipelines.md#create-and-publish-a-pipeline)

<a id="create-and-publish-a-review-form-visually"></a>

[Create and publish a review form visually](admin/managing-review-forms.md#create-and-publish-a-form)

<a id="add-a-watch-folder-binding-visually"></a>

[Add a watch-folder binding visually](admin/managing-watch-folders.md#add-a-folder)

<a id="use-overview-task-catalog-and-validation"></a>

[Use Overview, Task Catalog, and Validation](admin/validation-and-audit.md)

<a id="administrator-audit-history"></a>

[Administrator Audit History](admin/validation-and-audit.md#inspect-administrative-changes)

<a id="456-backup-and-recovery"></a>

[4.5.6. Backup and Recovery](it-support/backup-and-restore.md#backup-and-recovery)

<a id="46-log-files-and-troubleshooting"></a>

[4.6. Log Files and Troubleshooting](it-support/monitoring-and-logs.md#log-files-and-troubleshooting)

<a id="47-graceful-shutdown-and-error-recovery"></a>

[4.7. Graceful Shutdown and Error Recovery](it-support/starting-and-stopping.md#graceful-shutdown-and-error-recovery)

<a id="48-task-system-standard-steps-and-parameters"></a>

[4.8. Task System: Standard Steps and Parameters](reference/tasks/README.md)

<a id="481-extraction"></a>

[4.8.1. extraction](reference/tasks/llamacloud-extraction.md#extraction)

<a id="glm-ocr-extraction-local-ollama"></a>

[GLM-OCR extraction (local Ollama)](reference/tasks/glm-ocr-extraction.md#glm-ocr-extraction-local-ollama)

<a id="liteparse-extraction-local-ollama"></a>

[LiteParse extraction (local Ollama)](reference/tasks/liteparse-extraction.md)

<a id="482-splitllamacloud_split"></a>

[4.8.2. split.llamacloud_split](reference/tasks/splitting.md#splitllamacloud_split)

<a id="483-storagestore_metadata_as_csv"></a>

[4.8.3. storage.store_metadata_as_csv](reference/tasks/storage-and-archiving.md#storagestore_metadata_as_csv)

<a id="484-storagestore_metadata_as_json"></a>

[4.8.4. storage.store_metadata_as_json](reference/tasks/storage-and-archiving.md#storagestore_metadata_as_json)

<a id="485-storagestore_file_to_localdrive"></a>

[4.8.5. storage.store_file_to_localdrive](reference/tasks/storage-and-archiving.md#storagestore_file_to_localdrive)

<a id="486-archiverarchive_pdf"></a>

[4.8.6. archiver.archive_pdf](reference/tasks/storage-and-archiving.md#archiverarchive_pdf)

<a id="487-rulesupdate_reference"></a>

[4.8.7. rules.update_reference](reference/tasks/rules-context-housekeeping.md#rulesupdate_reference)

<a id="488-reviewreview_gate"></a>

[4.8.8. review.review_gate](reference/tasks/review-gate.md#reviewreview_gate)

<a id="489-assign-nanoid-standard_stepcontext"></a>

[4.8.9. Assign Nanoid (standard_step/context)](reference/tasks/rules-context-housekeeping.md#assign-nanoid-standard_stepcontext)

<a id="4810-housekeepingcleanup"></a>

[4.8.10. housekeeping.cleanup](reference/tasks/rules-context-housekeeping.md#housekeepingcleanup)

<a id="4811-validation-and-failure-behavior"></a>

[4.8.11. Validation and Failure Behavior](reference/tasks/rules-context-housekeeping.md#validation-and-failure-behavior)

<a id="49-llamacloud-extract-v2-structured-data-support"></a>

[4.9. LlamaCloud Extract v2 Structured Data Support](reference/tasks/llamacloud-extraction.md#llamacloud-extract-v2-structured-data-support)

<a id="491-flat-objects"></a>

[4.9.1. Flat objects](reference/tasks/llamacloud-extraction.md#flat-objects)

<a id="492-scalar-lists"></a>

[4.9.2. Scalar lists](reference/tasks/llamacloud-extraction.md#scalar-lists)

<a id="493-arrays-of-objects"></a>

[4.9.3. Arrays of objects](reference/tasks/llamacloud-extraction.md#arrays-of-objects)

<a id="494-migration-guide"></a>

[4.9.4. Migration Guide](reference/tasks/llamacloud-extraction.md#migration-guide)

<a id="495-current-limitations"></a>

[4.9.5. Current Limitations](reference/tasks/llamacloud-extraction.md#current-limitations)

<a id="410-example-workflows"></a>

[4.10. Example Workflows](admin/managing-pipelines.md#worked-example-local-invoice-review-and-export)

<a id="411-housekeeping-and-the-processing-folder"></a>

[4.11. Housekeeping and the Processing Folder](reference/tasks/rules-context-housekeeping.md#housekeeping-and-the-processing-folder)

<a id="412-config-check-validation-tool"></a>

[4.12. Config Check Validation Tool](it-support/config-check-troubleshooting.md)

<a id="5-frequently-asked-questions-faq"></a>

[5. Frequently Asked Questions (FAQ)](operator/troubleshooting.md)

<a id="6-appendix"></a>

[6. Appendix](reference/README.md)

<a id="glossary"></a>

[Glossary](reference/glossary.md)

<a id="technical-page-reference"></a>

[Technical Page Reference](reference/api-contracts.md)

<a id="example-configuration-files"></a>

[Example Configuration Files](reference/deployment-configuration.md#high-level-structure)

<a id="further-documentation"></a>

[Further Documentation](README.md)
