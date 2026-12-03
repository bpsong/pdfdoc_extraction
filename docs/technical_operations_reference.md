# Moved: Technical Operations Reference

| Item | Value |
| --- | --- |
| Audience | Readers following an earlier documentation link |
| Owner | Application maintainers |
| Status | Compatibility navigation |
| Last verified | 2026-10-10 — repository/source review; no live deployment check |
| Applies to | Previous documentation addresses; follow current links below |

This address is retained for navigation. Use the
[current documentation](it-support/README.md) or choose another
[reading path](README.md).
The [original document](history/archive/2026-10-10/docs/technical_operations_reference.md)
is preserved unchanged for historical reference.

## Previous section links

<a id="technical-operations-reference"></a>

[Technical Operations Reference](it-support/README.md)

<a id="find-the-technical-details"></a>

[Find the technical details](it-support/README.md)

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

<a id="account-provisioning-and-recovery"></a>

[Account provisioning and recovery](it-support/account-recovery.md#account-provisioning-and-recovery)

<a id="first-time-account-setup"></a>

[First-Time Account Setup](it-support/account-recovery.md#first-time-account-setup)

<a id="recover-access-when-the-administrator-cannot-sign-in"></a>

[Recover Access When the Administrator Cannot Sign In](it-support/account-recovery.md#recover-access-when-the-administrator-cannot-sign-in)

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

<a id="multiline-field-extraction-guidance"></a>

[Multiline field extraction guidance](reference/tasks/glm-ocr-extraction.md#multiline-field-extraction-guidance)

<a id="prompt-and-schema-order-sensitivity"></a>

[Prompt and schema-order sensitivity](reference/tasks/glm-ocr-extraction.md#prompt-and-schema-order-sensitivity)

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

<a id="overview"></a>

[Overview](reference/tasks/llamacloud-extraction.md#overview)

<a id="configuration"></a>

[Configuration](reference/tasks/llamacloud-extraction.md#configuration)

<a id="storage-behavior"></a>

[Storage Behavior](reference/tasks/llamacloud-extraction.md#storage-behavior)

<a id="confidence-persistence"></a>

[Confidence Persistence](reference/tasks/llamacloud-extraction.md#confidence-persistence)

<a id="json-storage"></a>

[JSON Storage](reference/tasks/llamacloud-extraction.md#json-storage)

<a id="csv-storage"></a>

[CSV Storage](reference/tasks/llamacloud-extraction.md#csv-storage)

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

<a id="technical-page-reference"></a>

[Technical Page Reference](reference/api-contracts.md)

<a id="example-configuration-files"></a>

[Example Configuration Files](reference/deployment-configuration.md#high-level-structure)
