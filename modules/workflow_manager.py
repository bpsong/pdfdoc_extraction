"""Run pinned root, split-child and resumed Prefect workflows.

Load the document's exact published SQLite pipeline through
PipelineDefinitionService and invoke WorkflowLoader synchronously. Split children
run sequentially. Review continuation dispatch is owned by the caller; the manager
does not enqueue a new background flow by itself. Record load/trigger failures
and distinguish retryable pre-flow startup errors from terminal execution errors.
See docs/architecture/workflow-and-state.md."""
import errno
import logging
import sqlite3
from pathlib import Path
from typing import Dict, Any, Mapping

from modules.workflow_loader import WorkflowLoader
from modules.config_protocol import ConfigProvider as ConfigManager
from modules.db.connection import managed_connect, json_loads
from modules.db.repositories import BatchRepository, DocumentRepository, ExtractionRepository, LookupDecisionRepository, TaskRunRepository
from modules.exceptions import TaskError
from modules.services.artifact_service import artifact_sha256
from modules.services.failure_service import _redact, _redact_text
from modules.services.pipeline_definition_service import (
    ExecutablePipeline,
    PipelineDefinitionError,
    PipelineDefinitionService,
)
from modules.services.processing_lease import JobClaimLost, ProcessingLease, claim_write
from modules.services.csv_reference_lookup import CSV_LOOKUP_TASK, lookup_inputs
from modules.services.lookup_decision_service import LookupConflictError, merge_lookup_values
from modules.services.lookup_pipeline_validation import active_lookup_configs
from modules.services.lookup_review_service import LookupReviewService, lookup_nanoid
from modules.services.split_result_service import restore_single_document_context
from modules.services.task_registry_service import ASSIGN_NANOID_TASK, BUILTIN_TASKS, REVIEW_GATE_TASK
from modules.services.workflow_state_service import WorkflowStateService
from modules.utils import windows_long_path
from standard_step.extraction.llama_cloud_v2 import preflight_extract_v2_access


JSON_EXPORT_TASK = BUILTIN_TASKS["store_metadata_as_json"]


class RetryableWorkflowStartError(RuntimeError):
    """A transient failure occurred before the document flow began."""


def _is_transient_start_error(exc: OSError | sqlite3.OperationalError) -> bool:
    """Limit full-flow retries to recognizable temporary startup failures."""
    if isinstance(exc, sqlite3.OperationalError):
        return "locked" in str(exc).lower() or "busy" in str(exc).lower()
    return isinstance(exc, (TimeoutError, ConnectionError)) or exc.errno in {
        errno.EAGAIN,
        errno.EBUSY,
        errno.EINTR,
    }


class WorkflowManager:
    """Orchestrates workflow triggering for file processing.

    This manager coordinates between collaborators to start a workflow for
    a specific file:
    - ConfigManager: Provides configuration used by workflow loading and status handling.
    - WorkflowLoader: Loads the Prefect flow function to execute.

    Responsibilities include initializing collaborators, creating the initial
    SQLite context, loading the workflow, triggering it with the initial context,
    and marking SQLite-backed documents failed on load/trigger failures.

    Architecture Reference:
        For detailed system architecture, component interactions, and workflow orchestration
        patterns, refer to docs/design_architecture.md.
    """
    def __init__(self, config_manager: ConfigManager, *, lease: ProcessingLease | None = None) -> None:
        """Initialize WorkflowManager with required collaborators.

        Args:
            config_manager: Configuration provider used to construct the
                WorkflowLoader and to supply settings.
        """
        self.lease = lease
        self.config_manager = config_manager
        self.logger = logging.getLogger(__name__)
        
    def trigger_workflow_for_file(
        self,
        file_path: str,
        unique_id: str,
        original_filename: str,
        source: str,
        batch_id: str | None = None,
        document_id: str | None = None,
    ):
        """Trigger a new Prefect flow instance for the given file.

        Loads the workflow, assembles the initial context, and starts the flow.
        Permanent load or execution failures mark the SQLite document failed
        and return False. Recognizable transient failures before execution
        raise RetryableWorkflowStartError for the processing queue.

        Args:
            file_path: Absolute or project-relative path to the input file.
            unique_id: Unique identifier for this processing instance.
            original_filename: Original filename provided for logging/status.
            source: Source label of the file (e.g., watch folder, API).

        Returns:
            bool: True if the workflow trigger was successfully initiated,
            otherwise False.

        Notes:
            - The flow is invoked directly. Prefect execution controls task-run
              state through ``WorkflowStateService``.

        Architecture Reference:
            For detailed system architecture, component interactions, and workflow
            orchestration patterns, refer to docs/design_architecture.md.
        """
        flow_started = False
        try:
            executable = self._load_document_pipeline(document_id)
            loader = WorkflowLoader(
                self.config_manager,
                definition=executable.definition,
                pipeline_version_id=executable.version_id,
                pipeline_template_id=executable.template_id,
                lease=self.lease,
            )
            flow_func = loader.load_workflow()
            if not flow_func:
                self.logger.error("Failed to load workflow")
                self._mark_document_failed(document_id, "Workflow Load Failed")
                return False
                
            # Create context with file-specific parameters
            initial_context = {
                "id": unique_id,
                "file_path": file_path,
                "original_filename": original_filename,
                "source": source
            }
            if batch_id:
                initial_context["batch_id"] = batch_id
            if document_id:
                initial_context["document_id"] = document_id
            if executable is not None:
                initial_context["pipeline_version_id"] = executable.version_id
                initial_context["pipeline_template_id"] = executable.template_id
            if document_id and self.lease and self.lease.claim.attempt_count > 1:
                initial_context.update(self._recover_csv_lookup(document_id, executable))
            
            # Start the flow (Prefect executes synchronously; log before and after for clarity)
            self.logger.info(
                f"Workflow triggered for file: {original_filename} (ID: {unique_id}) from source: {source}"
            )
            flow_started = True
            final_context = flow_func(initial_context)
            if self.lease:
                self.lease.check()
            if isinstance(final_context, dict) and final_context.get("pipeline_state") == "fan_out":
                self._trigger_child_workflows(final_context)
            self.logger.info(
                f"Workflow completed for file: {original_filename} (ID: {unique_id}) from source: {source}"
            )
            return True
            
        except (JobClaimLost, LookupConflictError):
            raise
        except (sqlite3.OperationalError, OSError, TimeoutError, ConnectionError) as e:
            if not flow_started and _is_transient_start_error(e):
                raise RetryableWorkflowStartError(
                    f"Transient workflow startup failure: {type(e).__name__}"
                ) from e
            self.logger.error("Failed to trigger workflow for %s: %s", original_filename, e)
            self._mark_document_failed(document_id, f"Workflow Trigger Failed: {e}")
            return False
        except Exception as e:
            self.logger.error(f"Failed to trigger workflow for {original_filename}: {e}")
            self._mark_document_failed(document_id, f"Workflow Trigger Failed: {e}")
            return False

    def _recover_csv_lookup(
        self, document_id: str, executable: ExecutablePipeline,
    ) -> dict[str, Any]:
        """Restart from persisted lookup decisions and verifiable JSON exports."""
        if not active_lookup_configs(executable.definition):
            return {}
        with managed_connect(self.config_manager) as conn, claim_write(conn, self.lease):
            document = DocumentRepository(conn).get(document_id)
            extractions = ExtractionRepository(conn)
            extraction = extractions.get_latest_result(document_id)
            if not document or not extraction or not LookupDecisionRepository(conn).has_for_extraction(
                document_id, executable.version_id, extraction["id"],
            ):
                return {}
            index = int(document["current_task_index"])
            pairs = [
                (executable.tasks[key].get("module"), executable.tasks[key].get("class"))
                for key in executable.pipeline
            ]
            supported_prefix = {
                BUILTIN_TASKS[key] for key in ("extract_pdf", "liteparse_extract", "glm_ocr_extract", "llamacloud_split")
            } | {CSV_LOOKUP_TASK, REVIEW_GATE_TASK, ASSIGN_NANOID_TASK, JSON_EXPORT_TASK}
            retryable = {CSV_LOOKUP_TASK, REVIEW_GATE_TASK, ASSIGN_NANOID_TASK, JSON_EXPORT_TASK}
            if (index >= len(pairs) or pairs[index] not in retryable
                    or any(pair not in supported_prefix for pair in pairs[:index])):
                raise LookupConflictError("The interrupted CSV lookup workflow has no safe recovery point.")
            task_runs = TaskRunRepository(conn)
            output_path = None
            for output_index in range(index + 1):
                if pairs[output_index] == JSON_EXPORT_TASK:
                    output_path = self._recover_json_export(
                        conn, document_id, executable.version_id, output_index, at_cursor=output_index == index,
                    )
            start_index = index
            completed_nanoid = pairs[index] == ASSIGN_NANOID_TASK and task_runs.latest_completed_at(
                document_id, executable.version_id, index,
            )
            if pairs[index] == JSON_EXPORT_TASK or completed_nanoid:
                start_index += 1
            lookups = LookupReviewService(conn).load_before(
                document_id, executable.version_id, extraction["id"], start_index,
            )
            values = json_loads(extraction.get("data_json"), {})
            for field in extractions.get_fields(document_id):
                if field["extraction_result_id"] == extraction["id"]:
                    values[field["field_key"]] = json_loads(field.get("final_value_json"))
            values.update(lookup_nanoid(task_runs, document_id, executable, start_index))
            for lookup in lookups.values():
                lookup.decision.require_inputs(lookup_inputs(lookup.config, values))
            context = {
                "data": merge_lookup_values(values, (lookup.decision.returned_values() for lookup in lookups.values())),
                "extraction_result_id": extraction["id"],
                "start_task_index": start_index,
            }
            if output_path is not None:
                context["output_path"] = output_path
            restore_single_document_context(context, document)
            task_runs.cancel_interrupted_runs(document_id, executable.version_id, index)
            return context

    @staticmethod
    def _recover_json_export(
        conn: sqlite3.Connection, document_id: str, version_id: str, index: int, *, at_cursor: bool,
    ) -> str:
        """Continue past an exact, verified JSON export without invoking its writer."""
        task_runs = TaskRunRepository(conn)
        run = task_runs.latest_at(document_id, version_id, index)
        allowed = {"completed", "running"} if at_cursor else {"completed"}
        error = "The interrupted JSON export cannot be verified. Inspect the existing output before retrying."
        if run is None or run["status"] not in allowed:
            raise LookupConflictError(error)
        artifacts = DocumentRepository(conn).files_for_task_run(document_id, "export_json", run["id"])
        if len(artifacts) != 1:
            raise LookupConflictError(error)
        artifact = artifacts[0]
        expected = json_loads(artifact["metadata_json"], {}).get("sha256")
        path = Path(artifact["file_path"])
        readable_path = Path(windows_long_path(str(path)))
        try:
            if not expected or not readable_path.is_file() or artifact_sha256(readable_path) != expected:
                raise LookupConflictError(error)
        except OSError:
            raise LookupConflictError(error) from None
        if run["status"] == "running":
            task_runs.mark_completed(run["id"], {"recovered_artifact_id": artifact["id"]})
        return str(path)

    def _load_document_pipeline(
        self, document_id: str | None
    ) -> ExecutablePipeline:
        """Load the exact published definition assigned to a document."""
        if not document_id:
            raise PipelineDefinitionError(
                "A document ID is required for versioned workflow execution."
            )
        with managed_connect(self.config_manager) as conn:
            document = DocumentRepository(conn).get(document_id)
            if document is None:
                raise PipelineDefinitionError("Document does not exist.")
            if not document.get("pipeline_version_id"):
                raise PipelineDefinitionError(
                    "Document has no exact published pipeline assignment."
                )
            return PipelineDefinitionService(conn, self.config_manager).load_for_document(
                document_id
            )

    def _mark_document_failed(self, document_id: str | None, reason: str) -> None:
        """The queue worker commits its own failure together with the job result."""
        if not document_id or self.lease is not None:
            return
        try:
            with managed_connect(self.config_manager) as conn:
                if DocumentRepository(conn).get(str(document_id)):
                    WorkflowStateService(conn).transition_document(
                        str(document_id), "failed", reason=reason
                    )
        except Exception:
            self.logger.debug("Failed to persist workflow launch failure: %s", reason, exc_info=True)

    def _trigger_child_workflows(self, parent_context: Dict[str, Any]) -> None:
        """Start child document workflows after a split fan-out."""
        child_ids = [str(child_id) for child_id in parent_context.get("split_children") or []]
        if not child_ids:
            return

        start_task_index = int(parent_context.get("fan_out_start_task_index") or 0)
        with managed_connect(self.config_manager) as conn:
            documents = DocumentRepository(conn)
            child_documents = [documents.get(child_id) for child_id in child_ids]

        first_child = next((child for child in child_documents if child is not None), None)
        executable = self._load_document_pipeline(str(first_child["id"])) if first_child else None
        if executable is None:
            self.logger.error("Cannot start child workflows without a pinned pipeline.")
            return
        if self.lease:
            self.lease.check()
        if self._fail_children_when_extract_preflight_fails(
            parent_context,
            child_documents,
            start_task_index,
            executable=executable,
        ):
            return

        for child in child_documents:
            if child is None:
                continue
            if self.lease:
                self.lease.check()
            child_context = self._build_child_context(child, parent_context, start_task_index)
            child_executable = (
                executable
                if executable.version_id == child.get("pipeline_version_id")
                else self._load_document_pipeline(str(child["id"]))
            )
            loader = WorkflowLoader(
                self.config_manager,
                definition=child_executable.definition,
                pipeline_version_id=child_executable.version_id,
                pipeline_template_id=child_executable.template_id,
                lease=self.lease,
            )
            flow_func = loader.load_workflow(start_task_index=start_task_index)
            if not flow_func:
                self.logger.error("Failed to load child workflow for %s", child["id"])
                continue
            if parent_context.get("manual_split_decision_id"):
                with managed_connect(self.config_manager) as conn, claim_write(conn, self.lease):
                    cursor = conn.execute(
                        """UPDATE documents SET status='processing'
                        WHERE id=? AND status='queued'
                          AND NOT EXISTS (SELECT 1 FROM task_runs WHERE document_id=documents.id)""",
                        (child["id"],),
                    )
                    if cursor.rowcount != 1:
                        continue
            self.logger.info(
                "Starting child workflow for document %s from task index %s",
                child["id"],
                start_task_index,
            )
            flow_func(child_context)

    def _fail_children_when_extract_preflight_fails(
        self,
        parent_context: Dict[str, Any],
        child_documents: list[dict[str, Any] | None],
        start_task_index: int,
        executable: ExecutablePipeline | None = None,
    ) -> bool:
        """Return True when child workflows were stopped by extract preflight failure."""
        task_key, task_config = self._task_at_index(
            start_task_index,
            definition=executable.definition if executable is not None else None,
        )
        if not task_key or not self._is_llamacloud_extract_task(task_config):
            return False
        raw_params = task_config.get("params")
        params: dict[str, Any] = raw_params if isinstance(raw_params, dict) else {}
        try:
            preflight_extract_v2_access(
                api_key=str(params.get("api_key") or ""),
                configuration_id=params.get("configuration_id") if isinstance(params.get("configuration_id"), str) else None,
                project_id=params.get("project_id") if isinstance(params.get("project_id"), str) else None,
                organization_id=params.get("organization_id") if isinstance(params.get("organization_id"), str) else None,
            )
            return False
        except TaskError as exc:
            self._record_extract_preflight_failure(
                parent_context=parent_context,
                child_documents=[child for child in child_documents if child is not None],
                start_task_index=start_task_index,
                task_key=task_key,
                task_config=task_config,
                message=getattr(exc, "message", str(exc)),
                params=params,
                pipeline_version_id=(
                    executable.version_id if executable is not None else None
                ),
            )
            return True

    def _record_extract_preflight_failure(
        self,
        *,
        parent_context: Dict[str, Any],
        child_documents: list[dict[str, Any]],
        start_task_index: int,
        task_key: str,
        task_config: dict[str, Any],
        message: str,
        params: dict[str, Any],
        pipeline_version_id: str | None = None,
    ) -> None:
        """Persist one source-level failure when downstream extract config is invalid."""
        root_document_id = str(parent_context.get("document_id") or parent_context.get("id") or "")
        batch_id = str(parent_context.get("batch_id") or "")
        if not root_document_id or not batch_id:
            return
        module_name = str(task_config.get("module") or "")
        class_name = str(task_config.get("class") or "")
        configuration_id = params.get("configuration_id") if isinstance(params.get("configuration_id"), str) else None
        safe_message = _redact_text(message)
        affected_segments = [self._segment_failure_payload(child) for child in child_documents]
        fatal_failure = {
            "failure_type": "extract_preflight_failed",
            "message": safe_message,
            "provider": "llamacloud_extract_v2",
            "configuration_id": configuration_id,
            "affected_split_documents": len(child_documents),
            "segments": affected_segments,
            "operator_action": (
                "Correct the LlamaCloud Extract API key or configuration_id, "
                "then re-ingest the original source PDF."
            ),
        }
        output = {
            "error": safe_message,
            "error_step": task_key,
            "fatal_failure": _redact(fatal_failure),
            "document_id": root_document_id,
            "batch_id": batch_id,
            "affected_child_documents": [child.get("id") for child in child_documents],
        }
        with managed_connect(self.config_manager) as conn, claim_write(conn, self.lease):
            documents = DocumentRepository(conn)
            task_runs = TaskRunRepository(conn)
            root = documents.get(root_document_id)
            if root is None:
                return
            run = task_runs.create_started(
                batch_id=batch_id,
                document_id=root_document_id,
                task_key=task_key,
                task_index=start_task_index,
                module_name=module_name,
                class_name=class_name,
                input_data={
                    "preflight": True,
                    "configuration_id": configuration_id,
                    "affected_split_documents": len(child_documents),
                },
                pipeline_version_id=pipeline_version_id,
            )
            task_runs.mark_failed(run["id"], safe_message, output)
            self._merge_document_metadata(documents, root_document_id, fatal_failure, safe_message, task_key)
            WorkflowStateService(conn).transition_document(
                root_document_id, "failed", reason="extract_preflight_failed"
            )
            for child in child_documents:
                child_id = str(child.get("id"))
                documents.update_current_task(child_id, start_task_index, task_key)
                self._merge_document_metadata(documents, child_id, fatal_failure, safe_message, task_key)
                WorkflowStateService(conn).transition_document(
                    child_id, "failed", reason="extract_preflight_failed"
                )
            BatchRepository(conn).recompute_counts(batch_id)

    @staticmethod
    def _merge_document_metadata(
        documents: DocumentRepository,
        document_id: str,
        fatal_failure: dict[str, Any],
        message: str,
        task_key: str,
    ) -> None:
        document = documents.get(document_id)
        if document is None:
            return
        metadata = json_loads(document.get("metadata_json"), {})
        if not isinstance(metadata, dict):
            metadata = {}
        metadata["fatal_failure"] = _redact(fatal_failure)
        metadata["fatal_error"] = _redact_text(message)
        metadata["fatal_error_step"] = task_key
        documents.update_metadata(document_id, metadata)

    @staticmethod
    def _segment_failure_payload(child: dict[str, Any]) -> dict[str, Any]:
        metadata = json_loads(child.get("metadata_json"), {})
        if not isinstance(metadata, dict):
            metadata = {}
        return {
            "document_id": child.get("id"),
            "filename": child.get("original_filename"),
            "category": child.get("split_category"),
            "confidence": child.get("split_confidence"),
            "pages": metadata.get("split_pages") or [],
            "page_start": child.get("page_start"),
            "page_end": child.get("page_end"),
        }

    def _task_at_index(
        self,
        task_index: int,
        *,
        definition: Any | None = None,
    ) -> tuple[str | None, dict[str, Any]]:
        """Return a task from the explicitly loaded pipeline definition."""
        if not isinstance(definition, Mapping):
            return None, {}
        pipeline = definition.get("pipeline", [])
        if not isinstance(pipeline, list) or task_index < 0 or task_index >= len(pipeline):
            return None, {}
        task_key = str(pipeline[task_index])
        tasks = definition.get("tasks", {})
        task_config = tasks.get(task_key, {}) if isinstance(tasks, dict) else {}
        return task_key, task_config if isinstance(task_config, dict) else {}

    @staticmethod
    def _is_extract_task(task_key: str, task_config: dict[str, Any]) -> bool:
        module_name = str(task_config.get("module") or "").lower()
        class_name = str(task_config.get("class") or "").lower()
        key = task_key.lower()
        return "extract" in key or ".extraction" in module_name or "extract" in class_name

    @staticmethod
    def _is_llamacloud_extract_task(task_config: dict[str, Any]) -> bool:
        """Return whether split-child preflight must call LlamaCloud Extract."""
        return (
            task_config.get("module") == "standard_step.extraction.extract_pdf"
            and task_config.get("class") == "ExtractPdfTask"
        )

    @staticmethod
    def _build_child_context(
        child: Dict[str, Any],
        parent_context: Dict[str, Any],
        start_task_index: int,
    ) -> Dict[str, Any]:
        """Build a workflow context for one split child document."""
        metadata = json_loads(child.get("metadata_json"), {})
        child_id = str(child["id"])
        context: Dict[str, Any] = {
            "id": child_id,
            "batch_id": child["batch_id"],
            "document_id": child_id,
            "parent_document_id": child.get("parent_document_id"),
            "root_document_id": metadata.get("root_document_id") or child.get("parent_document_id"),
            "file_path": child["file_path"],
            "original_filename": child.get("original_filename"),
            "source": "split",
            "source_original_filename": metadata.get("source_original_filename") or parent_context.get("original_filename"),
            "source_file_path": metadata.get("source_file_path") or parent_context.get("file_path"),
            "split_category": child.get("split_category"),
            "split_confidence": child.get("split_confidence"),
            "split_pages": metadata.get("split_pages") or [],
            "page_start": child.get("page_start"),
            "page_end": child.get("page_end"),
            "data": dict(metadata.get("inherited_context") or {}) if isinstance(metadata.get("inherited_context"), dict) else {},
            "start_task_index": start_task_index,
            "pipeline_template_id": child.get("pipeline_template_id"),
            "pipeline_version_id": child.get("pipeline_version_id"),
            "metadata": {
                "split": metadata,
                "parent_document_id": child.get("parent_document_id"),
                "root_document_id": metadata.get("root_document_id") or child.get("parent_document_id"),
            },
        }
        if "inherited_context" in metadata:
            context["metadata"]["inherited_context"] = metadata["inherited_context"]
        if isinstance(metadata.get("continued_failures"), list):
            context["continued_failures"] = metadata["continued_failures"]
        return context
