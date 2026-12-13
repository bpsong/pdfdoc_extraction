# Standardized Rules and Guidelines for Creating New Tasks

Last reviewed: 2026-11-13 against repository source and offline regressions.

## Typed human decisions and shared split artifacts

Manual split reviews use `review_kind=manual_split` and their own revisioned
decision record; extraction review schemas and correction endpoints apply
only to extraction items. A human decision must commit before continuation.
The manual completion endpoint acknowledges that commit before starting
downstream work in the background; do not hold the approval response open
until child extraction finishes. UI save state and workflow progress are
separate states.
The manual step re-enters its pinned task index to apply a decision; extraction
reviews retain next-task resume. Persist a bounded business-context checkpoint
without credentials or task instances, restoring identity from SQLite.

Extraction review acceptance through the web API queues the next-task
continuation in the same transaction as the accepted review. The worker may
reclaim an expired lease before downstream task execution starts. A recorded
task start blocks automatic replay after an interruption because that task
may already have written artifacts or called a provider.

Both split providers use `SplitExecutionService` for child PDFs and records.
Use `register_document_artifact(..., connection=conn)` for strict artifact
registration inside the child transaction. Failures must compensate partial
outputs. A skipped split continues the original document and must not set
`split_children` or `pipeline_state=fan_out`. Child workflows start after the
split step, preserve version attribution, and use existing fan-in. Recovery
must never replay a started child or arbitrary downstream task. See
[manual split operations](../docs/reference/tasks/splitting.md) for the supported
recovery boundary and crash limitations.

Treat a claimed continuation as active even before it records its first task.
Load child workflows before claiming them. Successful internal cleanup does
not count as downstream business work when retrying a failed manual split;
failed cleanup does. Preserve failed attempts in history while excluding a
recovered split attempt from errors inherited by its continuation.

This document outlines the standardized structure, rules, and best practices for creating or substantially changing tasks within the PDF document processing system. Following these guidelines will ensure consistency, maintainability, safe dynamic imports, and integration with the Prefect-backed workflow runner and SQLite workflow state.

---

## 1. Task Structure Overview

Each task is a self-contained Python module that implements a specific step in the processing pipeline. Tasks must inherit from the `BaseTask` abstract class and implement required methods to integrate seamlessly with the workflow.

### Required Methods

- `__init__(self, config_manager: ConfigManager, **params)`
  Initialize the task instance and capture task parameters. Keep construction
  side-effect free beyond basic field initialization: do not perform network
  calls, durable file operations, or database writes here. Validation should
  normally occur in `validate_required_fields()` or `on_start()`.

- `on_start(self, context: dict) -> None`
  Initialize or normalize the shared context and perform lightweight setup
  before execution. `WorkflowLoader` calls this hook before `run()`.

- `run(self, context: dict) -> dict`
  Implement the core business logic of the task. This method receives the
  shared `context` dictionary and must return the same context, possibly
  mutated, with the task's output or error details. Do not return `None`;
  `WorkflowLoader` normalizes a falsey task result to an empty dictionary,
  which would discard the existing workflow context.

- `validate_required_fields(self, context: dict) -> None`
  Validate that all required configuration parameters and context data are
  present and correct. The base class and workflow loader do not call this
  method automatically. The task must invoke it from `on_start()` or `run()`
  before performing the operation. For terminal tasks, validation may be
  minimal.

### Error Handling

- Import and use `TaskError` from `modules.exceptions` to signal expected task
  failures.
- When a task handles an error and returns context, call
  `self.register_error(context, error)` so `error` and `error_step` are set
  consistently.
- When execution cannot continue normally, raise `TaskError`. The workflow
  loader translates raised task errors into failed task-run state and applies
  the configured `on_error` policy.
- Task implementation approval/import failures are runner-owned
  `TaskSetupError` failures. They always stop the affected document regardless
  of `on_error`, but must not terminate the application process. Task code
  should not raise `SystemExit` or call `ShutdownManager`.
- Queue-level retries apply to transient failures detected before a document
  flow starts and to file-processor input I/O errors. Once a configured task runs,
  its own Prefect retry policy applies. Returning a failed workflow does not
  replay the entire document pipeline.
- Crash recovery consumes the same attempt budget. The worker renews its lease
  during execution and the runner checks ownership at task boundaries. A task
  already in progress can finish an external operation after ownership changes.
  Design retryable external operations to tolerate replay.
- For `on_error: continue`, the workflow loader preserves the failure in its
  internal `continued_failures` history and clears transient error fields before
  invoking the next task. Tasks must not use or overwrite
  `continued_failures`; finalization restores the earlier failure so it remains
  visible in terminal document state.
- Catch specific lower-level exceptions and translate them to useful
  `TaskError` messages. Do not include API keys, credentials, provider
  payloads, customer data, or other secrets in context, logs, or persisted
  failure details.
- Do not write text status files or call `StatusManager` from new configured workflow tasks. Workflow lifecycle state is recorded by `WorkflowLoader`/`WorkflowManager` through SQLite `task_runs` and `documents` when `document_id` context exists.

---

## 2. Initial Setup Before Core Logic

- Read configuration through the injected configuration provider and task
  parameters captured by `BaseTask`; do not create another configuration
  singleton inside the task or reload the task's own parameters from a fixed
  `tasks.<name>.params` path. The same implementation may be configured under
  more than one task key.
- For versioned execution, constructor parameters are an immutable,
  exact-version runtime copy assembled by the pipeline definition service.
  Tasks must not replace them with the active YAML pipeline, a newest
  published version, or mutable filesystem schema content.
- `WorkflowLoader` gives versioned tasks a deployment-only configuration view
  for shared infrastructure such as SQLite artifact registration. Workflow
  sections and deployment secrets are intentionally unavailable through that
  view; every task-specific option must be present in constructor parameters
  or use a stable built-in default.
- Resolved secret values in constructor parameters are runtime-only. Never
  copy task parameters wholesale into context, task-run summaries, audit
  events, logs, errors, API payloads, or durable artifacts.
- Schema-driven tasks may receive verified internal parameters such as
  `_review_schema` and `_review_schema_hash`. Treat these as read-only runtime
  dependencies. Published execution must fail closed when its required
  injected schema is absent instead of consulting a filesystem fallback.
- Prefer `pathlib.Path` for filesystem operations. Use `windows_long_path` from
  `modules/utils.py` where an underlying Windows API or library needs a
  long-path-compatible string.
- Use the logger initialized by `BaseTask` rather than creating unrelated
  logging configuration inside the task.
- Prepare any necessary data structures or models (for example, Pydantic models for data validation in extraction tasks).
- Use utilities like `normalize_field_path` and `resolve_field` from `modules/utils.py` for context access.

---

## 3. Core Functionality Expectations

The core functionality of tasks varies widely depending on their purpose. While many standard tasks perform operations such as data extraction, storage, or file handling, tasks may also implement other logic such as data validation, calculations, or conditional processing.

For example, a task might:

- Extract structured data from PDFs.
- Store metadata as CSV or JSON files.
- Save processed files to a local drive.
- Perform calculations on extracted data, such as computing total invoice amount after discounts.
- Validate or transform data before passing it along.
- Update the shared context with new or modified data for downstream tasks.

Tasks should focus on a single responsibility but are not limited to the common functions listed here. The key is to update and pass the shared `context` dictionary appropriately to enable seamless pipeline execution.

If a task needs state for resume, operator visibility, audit, reporting, or
cross-process behavior, persist that state through the appropriate repository
and service. The context dictionary is an execution protocol, not the
authoritative store for durable workflow state.

---

## 4. Final Step: Passing the Context Onward

- After completing the core logic, the task must return the updated `context` dictionary.
- Preserve existing context keys unless the task intentionally owns their
  transition. Representative keys include:
  - identity: `id`, `batch_id`, and `document_id`;
  - version attribution: `pipeline_template_id` and `pipeline_version_id`
    (cached execution identity only; SQLite remains authoritative);
  - input: `file_path`, `original_filename`, and `source`;
  - workflow position: `current_task_index`, `current_task_key`, and
    `task_run_id`;
  - `data`: The processed or extracted data.
  - `metadata`: Supporting extraction or task metadata.
  - `error`: Any error messages encountered during execution.
  - `error_step`: The name of the task where an error occurred.
  - `fatal_failure`: A redacted structured failure summary where a task has
    domain-specific operator guidance.
  - `continued_failures`: Runner-owned history for failures whose configured
    policy allowed later tasks to execute; tasks must preserve it unchanged.
  - control-flow keys such as `pipeline_state`, `review_item_id`,
    `split_children`, and `fan_out_start_task_index`.
- Keep workflow identity separate from extracted business identifiers. JSON
  storage reserves the filename placeholder `{id}` for `document_id` (falling
  back to legacy context `id`); an extracted `data.id` remains business data and
  must not replace that binding or be modified during filename preparation.
- Ensure that the context is passed unchanged if the task is skipped or
  encounters a non-critical condition.
- A task that intentionally pauses review sets `pipeline_state` to `paused`.
  A split task that creates child workflows sets it to `fan_out`. These are
  workflow-runner signals: downstream tasks in the current flow do not execute.
- A validated single segment covering all source pages exactly once in source
  order continues on the original document. Preserve workflow identity and do
  not set fan-out keys or `split_completed` without children. Save the
  `single_document` outcome, classification, and page list in SQLite and expose
  `split_category`, `split_confidence`, and `split_pages` in context. Apply split
  failure policy before continuation. Partial or reordered segments still need
  generated child PDFs.
- Do not overwrite workflow-owned identity or position keys with unrelated
  task data.

### Structured review flags

Tasks that produce reviewable business findings may add `review_flags` to the
shared context. Producers must preserve flags already supplied by earlier
tasks. The review gate accepts the legacy forms—a list of flag names or a
boolean map—and a structured map whose entries contain a stable reason and the
top-level extracted field keys that need operator attention:

```python
context.setdefault("review_flags", {})["provider_output_unscored"] = {
    "reason": "unscored_extraction",
    "field_keys": ["invoice_number", "line_items"],
}
```

Structured `field_keys` must use configured top-level extraction keys, not
aliases or extracted values. Do not place prompts, provider responses,
credentials, or customer values in a review flag. A review flag is inert until
a configured review gate consumes it; tasks must not set `pipeline_state` or
durable `requires_review` state merely because they emitted a flag. When the
gate runs, it owns highlighting fields, updating `extracted_fields`, creating
the review item, and pausing the workflow.

When an extraction provider supplies no numeric field confidence, persist
confidence as null and use a structured flag when policy requires named fields
to be reviewed. Never invent a numeric score to activate threshold logic. A
consumer review gate must combine structured field keys with its other review
conditions and preserve document-wide editing when `review_scope` is
`document`. Downstream execution without a review gate must remain valid.

### Pinned business validation at the review gate

Business-rule forms require a published format-2 form pinned by the pipeline's
schema dependency. Load the exact schema, content hash, and capability through
the pipeline definition service; never enable rules from a mutable YAML file or
silently substitute the latest form. Legacy format-1 rule forms must be explicitly
republished and the pipeline repinned before execution. No-rules forms retain
their existing behavior.

The review gate evaluates authoritative SQLite final extracted fields, not
unpersisted `context["data"]`. Extraction/enrichment tasks must persist changed
values before this gate. It combines business findings with confidence, schema,
and structured/legacy flags. Blocking/inconclusive findings require review;
nonblocking findings respect their review policy; evaluator failure blocks release.

On a worker retry, verify recorded lookup inputs against the context rebuilt
from the pinned extraction before projecting returned values. A mismatch stops
recovery. Project upstream CSV lookup values from `lookup_decisions` before
evaluating the gate and review rules. A pending lookup stays in SQLite and the
downstream gate owns the pause. Accepted lookup returns remain derived fields.
Review acceptance stores their decision identities alongside the source
corrections, and resume projects those exact decisions into `context["data"]`.

The runner checkpoints a completed built-in `assign_nanoid` result in lookup
pipelines so review continuation and safe worker recovery can reuse the
generated ID. A committed review handoff survives reclamation of the original
worker job. The worker can continue past a built-in JSON export when a single
registered artifact identifies the exact pinned task attempt and its content
digest matches the file. Restore its output path and continue with the next
task. An uncertain export requires inspection before any retry.

The gate sets `context["business_validation"]` to the report and stores the latest
gate report in document metadata through repositories. Reports contain business
data: do not log their values/messages or place them in audit events. Audit only
rule/form identities and outcome counts. The final accepted report is retained
with the review and completed gate task output. Read/revalidation requests do not
create report history or rerun extraction.

Review completion must independently evaluate the submitted values and recheck
the source revision and live lock owner before atomically committing corrections,
report, task/review/document state, and audit summary. Resume only after commit,
so a downstream task sees the accepted values. A UI report or prior passing draft
is not authorization to skip completion-time checks.

Approved specialized checks belong in the business validator registry, separate
from pipeline task imports. Supply a strict frozen configuration, exact version
identifier, field-binding metadata, and a pure bounded evaluator. Do not perform
network/disk/database I/O or mutate the submitted snapshot from a validator.
The engine isolates each rule, checks result contracts, and turns exceptions or
invalid results into blocking findings while continuing independent rules.
Retain old implementations for published forms. See the
[validator development contract](../docs/developer/business-validation-plugins.md).

---

## 5. Workflow State, Audit, and Artifact Convention

SQLite is the primary workflow-state source. New tasks must integrate with the shared workflow context and services instead of writing status text files.

Configured execution requires a document assigned to an exact published SQLite
pipeline version; the runner does not fall back to deployment YAML. Supply
storage paths and extraction field metadata through the published task params.
Use `WorkflowStateService.transition_document()` for document status changes so
the state update and its audit event are persisted together.

Root ingestion jobs run through the durable SQLite processing queue. Expired
leases can cause interrupted work to run again, so task side effects must remain
idempotent where possible. Queue recovery does not make external provider calls
transactional or replace task-level retry handling.

### 5.1. Task-Run State

The workflow runner records standardized task lifecycle events:

- On start: a SQLite `task_runs` row is started for the configured task key.
- On success: the task run is completed with output summary data from the returned context.
- On failure: the task run is failed with error details, and document status is updated where appropriate.
- After configured execution finishes or stops on an ordinary failure, the
  runner records the internally managed cleanup operation under the reserved
  `cleanup_task` key at the index immediately after the configured pipeline.
  This internal run does not move the document's configured pipeline cursor
  and must not be added to user-authored `tasks` or `pipeline` configuration.

Task implementations should:

- treat the key referenced by the stored/portable definition's `pipeline` list
  as the authoritative configured task key used for task-run tracking;
- read that identity from `context["current_task_key"]`; the workflow loader
  sets the task key and index before task setup even when SQLite state is not
  available;
- do not define a separate `task_slug` parameter. Legacy `task_slug` values are
  accepted temporarily, logged as deprecated, and ignored by built-in tasks;
- use `self.task_key(context)` when error or artifact metadata needs producer
  attribution. It returns the configured key and falls back to the task class
  name only for direct execution outside the workflow loader;
- return meaningful context changes so the workflow runner can summarize outputs;
- call `self.register_error(context, TaskError(...))` before returning context
  with a handled error;
- raise `TaskError` for failures that should stop the current happy path;
- avoid direct writes to `StatusManager`, status `.txt` files, `/api/files`, or `/api/status/{file_id}` compatibility shapes.

Common configured task-key examples:

- `ExtractPdfTask` -> `extract_document_data`
- `LiteParseExtractTask` -> `liteparse_extract` (configured instance keys may differ)
- `StoreMetadataAsCsv` -> `store_metadata_csv`
- `StoreMetadataAsJson` -> `store_metadata_json`
- `StoreFileToLocaldrive` -> `store_file_to_localdrive`
- `ArchivePdfTask` -> `archive_pdf`

`cleanup_task` is reserved for the runner-managed `CleanupTask`; it is not a
configured task-key example and must not be reused by another task.

### 5.2. Audit Events

Use audit events for meaningful user, administrator, or business actions, not for every low-level task lifecycle event. Examples include:

- admin pipeline or settings publish;
- review claim, draft, diff, or completion;
- split settings changes or connection checks;
- explicit retention, archive, or delete actions that affect durable records.

Task lifecycle start/completion/failure belongs in `task_runs`; business or administrative accountability belongs in audit services.

### 5.3. Artifact Registration

When a task creates or copies a durable file, it must register the artifact when `document_id` exists in context.

Preferred helper:

```python
from modules.services.artifact_service import register_document_artifact

register_document_artifact(
    config_manager=self.config_manager,
    context=context,
    file_type="export_json",
    file_path=output_path,
    metadata={"task_key": self.task_key(context)},
)
```

Common artifact roles:

- `source_original`: uploaded or watched source PDF.
- `split_pdf`: child PDF generated by split processing.
- `export_pdf`: final PDF output.
- `export_json`: JSON metadata output.
- `export_csv`: CSV metadata output.
- `source_archive`: archived source PDF.

Do not encode artifact paths only in status details. Store durable files on disk and register them in SQLite `document_files`.

Default artifact registration is currently best-effort and may return `None` when
there is no persisted document or when registration fails. A task should still
report the primary file-operation outcome accurately, while logging enough
non-sensitive information to diagnose missing artifact registration. The
shared helper logs database failures centrally using the document identifier,
artifact role, and exception type; do not add artifact paths, extracted values,
or exception messages that may contain sensitive data to this warning.
Supplying `connection=conn` selects strict registration inside the caller's
transaction; missing documents and database failures then propagate. Identity
uses `document_id`, falling back to legacy `id`. Use strict registration when
file/row compensation and atomic publication require a registration to succeed.

Runner cleanup consumes `cleanup_paths` or falls back to `file_path`; its
`processing_dir` parameter does not restrict deletion. Only supply owned transient
paths. Preservation checks the current document's registrations when database
lookup succeeds, not every document's files; a failed lookup cannot guarantee
preservation. See the [cleanup reference](../docs/reference/tasks/rules-context-housekeeping.md#housekeepingcleanup).

### 5.4. Task Approval and Dynamic Imports

Dynamic task imports are allow-listed by exact module/class pair.

- A built-in task must use the `standard_step.*` namespace and be added to
  `BUILTIN_TASKS` in `modules/services/task_registry_service.py`.
- A deployment-specific custom task must use the `custom_step.*` namespace,
  be enabled under `custom_steps.enabled`, and have its exact module/class pair
  listed under `custom_steps.registry`.
- Do not place customer-specific code under `standard_step.*` or weaken the
  approval check to accept arbitrary imports.
- Keep the registry-coverage tests passing so every `BaseTask` subclass under
  `standard_step/` is explicitly approved.
- CSV reference lookup requires a published pipeline and `on_error: stop`.
  Persist its decision before merging returned text into `context["data"]`.
  Keep reference evidence in SQLite and leave extraction records intact.
  [CSV lookup task reference](../docs/reference/tasks/rules-context-housekeeping.md#csv-reference-lookup)
  and [R3 verification](archive/tasks-r3-csv-reference-lookup.md).

---

## 6. Additional Best Practices

- **Retry Logic:** Configured tasks already receive one Prefect retry from
  `WorkflowLoader`. Add task- or provider-level retries only for clearly
  transient operations, and avoid multiplying retries unintentionally.
  Retries reuse the mutable context. After an attempt succeeds, clear a prior
  transient `error` and `error_step` only when `error_step` equals
  `self.task_key(context)`. Preserve failures belonging to other tasks and any
  durable failure history. Test a registered failure followed by success using
  the same context, so a recovered attempt does not remain failed downstream.
- **Idempotency:** Assume `run()` may execute more than once. Use unique-path,
  existence, transaction, or deduplication safeguards so retries do not create
  duplicate database rows or corrupt durable files. Overlapping workflows must
  reserve generated output paths atomically (for example with
  `reserve_unique_filepath`) rather than relying on a separate existence check.
  Remove a reservation when the subsequent write fails.
- **Single-document split reuse:** Attribute cached decisions to the configured
  task key, pinned pipeline version, and source content digest. Recheck policy
  before reuse, persist classification/decision/audit atomically, and avoid
  duplicate audit events. Restore classification on review resume without
  replacing corrected extraction fields. Keep existing split-child reuse for
  historical documents; do not flatten their records.
- **Compensation:** When a task creates multiple related files or database rows,
  compensate already-created state if a later item fails. If compensation
  cannot remove partial workflow records, mark those records terminal so fan-in
  and operator views cannot remain indefinitely in a queued/processing state.
- **Sanitization:** Sanitize all filenames and paths to remove invalid characters and prevent collisions.
- **Logging:** Log useful task milestones, errors, and warnings without logging
  secrets, raw provider payloads, or unnecessary customer content.
- **Configuration:** Obtain configuration through the injected configuration
  provider and constructor parameters to maintain consistency and testability.
- **Extensibility:** Design tasks to be modular and easily extendable for future enhancements or customizations.
- **Testing:** Add focused unit tests for validation, success, handled errors,
  raised `TaskError`, retries or idempotency where relevant, and context
  preservation. Add workflow or integration tests when the task affects
  SQLite state, artifacts, pause/resume, split fan-out, or pipeline ordering.
- **Configuration validation:** Update the runtime/config-check validators,
  schemas, examples, and documentation when a task introduces new parameters
  or pipeline-order constraints.
- **Bounded multimodal evidence:** When a local resolver combines structured
  candidates with source images, map each image to its source page explicitly
  and send only the pages needed for that decision. If an output-token limit is
  reached, reduce or split the evidence before retrying rather than repeating an
  unchanged oversized request.

---

## 7. Accessing the UUID PDF Document in Context

For tasks that need to access the UUID-named PDF document in the processing folder, always use the `file_path` key in the shared `context` dictionary to retrieve the file path.

This convention is used consistently across standard tasks such as:

- `standard_step.extraction.extract_pdf`
- `standard_step.extraction.liteparse_extract`
- `standard_step.storage.store_file_to_localdrive`
- `standard_step.archiver.archive_pdf`

Avoid using other keys like `processed_file_path` for this purpose, as they may not be set or consistent across tasks.

---

## 8. Example Task Modules

Refer to the following standard task modules as examples of best practices and structure:

- `standard_step.extraction.extract_pdf`
- `standard_step.extraction.liteparse_extract`: generic local parsing and typed
  extraction with nullable confidence and diagnostic source evidence; see the
  [task guide](../docs/reference/tasks/liteparse-extraction.md) for its provider-specific limits.
- `standard_step.split.llamacloud_split`
- `standard_step.review.review_gate`
- `standard_step.storage.store_metadata_as_csv`
- `standard_step.storage.store_metadata_as_json`
- `standard_step.storage.store_file_to_localdrive`
- `standard_step.archiver.archive_pdf`
- `standard_step.rules.update_reference`
- `standard_step.context.assign_nanoid`
- `standard_step.housekeeping.cleanup_task`

Helper modules such as provider adapters do not need to inherit `BaseTask`
unless they are directly configured as pipeline steps.

---

This document should be updated as new standards emerge or improvements are made to the task creation process.

Note: Terminal tasks, for example housekeeping, may omit artifact registration
when they only delete transient processing files, but they must return the
context, log operations, and preserve registered business artifacts. The
built-in housekeeping task is invoked and tracked by `WorkflowLoader`, not
listed in deployment YAML.
