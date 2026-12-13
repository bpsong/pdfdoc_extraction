"""Build Prefect flows from explicit approved task definitions.

Execute the pinned task order, persist SQLite task runs, and apply stop/continue
failure policy. Review pauses and split fan-out return before terminal cleanup;
finished or ordinarily failed flows run internal cleanup before finalization."""

import importlib
import logging
from typing import Dict, Any, Callable, Mapping, Type, cast

from prefect import flow, task, get_run_logger
from prefect.futures import PrefectFuture
from prefect.cache_policies import NO_CACHE

from modules.config_protocol import (
    ConfigProvider as ConfigManager,
    VersionedTaskConfig,
)
from modules.shutdown_manager import ShutdownManager
from modules.base_task import BaseTask
from modules.db.connection import connect, managed_connect
from modules.exceptions import TaskError, TaskSetupError
from modules.services.csv_reference_lookup import CSV_LOOKUP_TASK
from modules.services.failure_service import _redact, _redact_text
from modules.services.fan_in_service import FanInService
from modules.services.processing_lease import JobClaimLost, ProcessingLease, claim_write
from modules.services.task_registry_service import ASSIGN_NANOID_TASK, ApprovedTaskRegistry, REVIEW_GATE_TASK, TaskApprovalError
from modules.services.workflow_state_service import WorkflowStateService
from standard_step.housekeeping.cleanup_task import CleanupTask


INTERNAL_CLEANUP_TASK_KEY = "cleanup_task"
INTERNAL_CLEANUP_MODULE = "standard_step.housekeeping.cleanup_task"
INTERNAL_CLEANUP_CLASS = "CleanupTask"


class WorkflowLoader:
    """Execute one explicit definition with approved dynamic task imports.

    Published tasks receive a restricted database-only deployment configuration view
    and exact resolved parameters. The loader calls on_start then run; each task owns
    calling validate_required_fields. Setup failures stop the affected document,
    without shutting down the application. Cleanup is internal and deferred across
    review pauses and split handoffs."""

    _instance = None  # Legacy test compatibility; loaders are no longer singletons.

    def __init__(
        self,
        config_manager: ConfigManager,
        *,
        definition: Mapping[str, Any] | None = None,
        pipeline_version_id: str | None = None,
        pipeline_template_id: str | None = None,
        lease: ProcessingLease | None = None,
    ) -> None:
        """Initialize an isolated loader for one explicit definition."""
        self.config_manager = config_manager
        # Workflow definitions are loaded from an exact published SQLite
        # version by WorkflowManager. Do not silently fall back to deployment
        # YAML when a definition is absent.
        self.cfg = dict(definition) if isinstance(definition, Mapping) else {}
        self.task_defs = self.cfg.get("tasks", {})
        self.lease = lease
        self.pipeline_version_id = pipeline_version_id
        self.pipeline_template_id = pipeline_template_id
        self.task_config_manager: ConfigManager = (
            VersionedTaskConfig(config_manager)
            if pipeline_version_id is not None
            else config_manager
        )
        self.logger = logging.getLogger(__name__)
        self.shutdown_manager = ShutdownManager()

    def _import_task_class(self, module_name: str, class_name: str) -> Type[BaseTask]:
        """Import and validate a task class specified by module and class name.

        Purpose:
            Dynamically import the task class and ensure it inherits from BaseTask.

        Args:
            module_name: The dotted-path of the module to import.
            class_name: The name of the class within the module.

        Returns:
            The imported class object, guaranteed to be a subclass of BaseTask.

        Raises:
            TaskSetupError: If approval, import, lookup, or inheritance
                validation fails.
        """
        try:
            ApprovedTaskRegistry(self.config_manager).assert_approved(module_name, class_name)
            module = importlib.import_module(module_name)
            task_class = getattr(module, class_name)
            if not issubclass(task_class, BaseTask):
                raise TypeError(f"'{class_name}' in '{module_name}' is not a subclass of BaseTask.")
            return task_class
        except TaskApprovalError as exc:
            self.logger.error(
                "Configured task is not approved: %s.%s",
                module_name,
                class_name,
                exc_info=True,
            )
            raise TaskSetupError(
                f"Configured task '{module_name}.{class_name}' is not approved or available."
            ) from exc
        except Exception as exc:
            self.logger.error(
                "Failed to load configured task: %s.%s",
                module_name,
                class_name,
                exc_info=True,
            )
            raise TaskSetupError(
                f"Configured task '{module_name}.{class_name}' could not be loaded."
            ) from exc

    @staticmethod
    def _context_summary(context: Dict[str, Any]) -> Dict[str, Any]:
        """Return a compact, JSON-friendly task run summary."""
        data = context.get("data")
        metadata = context.get("metadata")
        return {
            "id": context.get("id"),
            "batch_id": context.get("batch_id"),
            "document_id": context.get("document_id"),
            "file_path": context.get("file_path"),
            "pipeline_state": context.get("pipeline_state"),
            "review_item_id": context.get("review_item_id"),
            "error": _redact_text(str(context.get("error") or "")) if context.get("error") else None,
            "error_step": context.get("error_step"),
            "fatal_failure": _redact(context.get("fatal_failure")),
            "split_result": ({key: data["split_result"].get(key) for key in ("status", "reason", "children", "decision_id")} if isinstance(data, dict) and isinstance(data.get("split_result"), dict) else None),
            "data_keys": sorted(data.keys()) if isinstance(data, dict) else [],
            "metadata_keys": sorted(metadata.keys()) if isinstance(metadata, dict) else [],
        }

    @staticmethod
    def _ensure_fatal_failure(
        context: Dict[str, Any],
        *,
        task_key: str,
        task_index: int,
        module_name: str,
        class_name: str,
        error: Any,
    ) -> None:
        """Attach a consistent fatal-failure payload for failed task reporting."""
        if isinstance(context.get("fatal_failure"), dict):
            context["fatal_failure"].setdefault("task_key", task_key)
            context["fatal_failure"].setdefault("task_index", task_index)
            context["fatal_failure"].setdefault("module_name", module_name)
            context["fatal_failure"].setdefault("class_name", class_name)
            return
        context["fatal_failure"] = {
            "failure_type": "task_failed",
            "task_key": task_key,
            "task_index": task_index,
            "module_name": module_name,
            "class_name": class_name,
            "message": _redact_text(str(error)),
            "operator_action": (
                "Inspect the source PDF or task configuration outside this failed workflow, "
                "then re-ingest as a new document if appropriate."
            ),
        }

    @staticmethod
    def _continue_after_failure(context: Dict[str, Any]) -> None:
        """Preserve a failure without poisoning the next configured task run."""
        failures = context.setdefault("continued_failures", [])
        if not isinstance(failures, list):
            failures = []
            context["continued_failures"] = failures
        failures.append(
            {
                "error": context.get("error"),
                "error_step": context.get("error_step"),
                "fatal_failure": context.get("fatal_failure"),
            }
        )
        context["error"] = None
        context["error_step"] = None
        context.pop("fatal_failure", None)

    @staticmethod
    def _restore_continued_failure(context: Dict[str, Any]) -> None:
        """Restore the latest continued failure before final leaf status is derived."""
        if context.get("error"):
            return
        failures = context.get("continued_failures")
        if not isinstance(failures, list) or not failures:
            return
        latest = failures[-1]
        if not isinstance(latest, dict):
            return
        context["error"] = latest.get("error") or "Pipeline completed with an earlier task failure."
        context["error_step"] = latest.get("error_step")
        fatal_failure = latest.get("fatal_failure")
        if isinstance(fatal_failure, dict):
            context["fatal_failure"] = fatal_failure

    def _state_service(self, context: Dict[str, Any]) -> WorkflowStateService | None:
        """Create a workflow state service when SQLite document context exists."""
        if not context.get("batch_id") or not context.get("document_id"):
            return None
        conn = connect(self.config_manager)
        return WorkflowStateService(
            conn,
            pipeline=self.cfg.get("pipeline", []),
            pipeline_version_id=self.pipeline_version_id,
        )

    def load_workflow(self, start_task_index: int = 0) -> Callable[[Dict[str, Any]], Any] | None:
        """Build a synchronous Prefect flow for one exact published definition.

        Set task identity/index, start SQLite tracking, import approved classes, call
        on_start and run, and persist each outcome. on_error defaults to stop; continue
        preserves failure history while allowing subsequent tasks. Review pause and split
        fan-out return before cleanup; terminal execution runs cleanup and fan-in.

        Returns:
            The flow callable, or None for a missing/invalid executable definition.
            Some malformed-definition guards invoke registered shutdown cleanup;
            runtime task approval/import failures fail only the affected document."""
        # Validate the pinned definition before constructing a runnable flow;
        # deployment YAML must not silently replace a missing published version.
        if self.pipeline_version_id is None or not self.cfg:
            self.logger.critical(
                "Cannot build a workflow without an exact published pipeline definition."
            )
            return None
        pipeline_config = self.cfg.get("pipeline", [])
        if not isinstance(pipeline_config, list):
            self.logger.critical("Pipeline configuration must be a list of task names.")
            self.shutdown_manager.shutdown()
            return None
        if INTERNAL_CLEANUP_TASK_KEY in self.task_defs or INTERNAL_CLEANUP_TASK_KEY in pipeline_config:
            self.logger.critical(
                "Task key '%s' is reserved for internally managed housekeeping.",
                INTERNAL_CLEANUP_TASK_KEY,
            )
            self.shutdown_manager.shutdown()
            return None
        first_lookup_index = next((
            index for index, key in enumerate(pipeline_config)
            if isinstance(key, str) and isinstance(config := self.task_defs.get(key), Mapping)
            and (config.get("module"), config.get("class")) == CSV_LOOKUP_TASK
        ), len(pipeline_config))

        @flow(name="Dynamic PDF Processing Flow")
        def dynamic_flow(initial_context: Dict[str, Any]):
            current_context = initial_context
            if self.pipeline_version_id:
                current_context["pipeline_version_id"] = self.pipeline_version_id
            if self.pipeline_template_id:
                current_context["pipeline_template_id"] = self.pipeline_template_id
            # Consume the resume cursor once so later context reuse does not
            # accidentally skip tasks in another invocation.
            effective_start_index = int(current_context.pop("start_task_index", start_task_index) or 0)

            for task_index, task_key in enumerate(pipeline_config):
                if task_index < effective_start_index:
                    continue
                if self.lease:
                    self.lease.check()
                step_cfg = self.task_defs.get(task_key)
                if not step_cfg:
                    self.logger.critical(f"Unknown pipeline step: '{task_key}' not found in 'tasks' definition.")
                    self.shutdown_manager.shutdown()
                    return current_context

                task_name = task_key # Use the key as the task name
                module_name = step_cfg.get("module")
                class_name = step_cfg.get("class")
                params = step_cfg.get("params", {})
                on_error = step_cfg.get("on_error", "stop")
                lookup_gate = (module_name, class_name) == REVIEW_GATE_TASK and first_lookup_index < task_index
                if lookup_gate:
                    on_error = "stop"
                lookup_pipeline_gate = (
                    (module_name, class_name) == REVIEW_GATE_TASK and first_lookup_index < len(pipeline_config)
                )
                if lookup_pipeline_gate:
                    current_context["_lookup_pipeline_gate"] = True
                    if self.lease:
                        current_context["_lookup_job_claim"] = tuple(self.lease.claim)

                if not module_name or not class_name:
                    self.logger.critical(f"Task '{task_name}' missing 'module' or 'class' path.")
                    self.shutdown_manager.shutdown()
                    return current_context

                self.logger.info(f"Loading task '{task_name}' from '{module_name}.{class_name}'")

                task_run_id = None
                state_service = None
                try:
                    current_context["current_task_key"] = task_key
                    current_context["current_task_index"] = task_index
                    state_service = self._state_service(current_context)
                    if state_service is not None:
                        with claim_write(state_service.conn, self.lease):
                            task_run = state_service.start_task(
                                batch_id=str(current_context["batch_id"]),
                                document_id=str(current_context["document_id"]),
                                task_key=task_key,
                                task_index=task_index,
                                module_name=str(module_name),
                                class_name=str(class_name),
                                input_data=self._context_summary(current_context),
                            )
                            task_run_id = task_run["id"]
                            current_context["task_run_id"] = task_run_id

                    if (module_name, class_name) == CSV_LOOKUP_TASK and (
                        self.pipeline_version_id is None or on_error != "stop"
                    ):
                        raise TaskSetupError("CSV lookup requires a published pipeline and on_error: stop.")

                    # Import and instantiate the task class, passing config_manager and params
                    task_class = self._import_task_class(module_name, class_name)
                    task_instance = cast(
                        BaseTask,
                        task_class(
                            config_manager=self.task_config_manager,
                            **params,
                        ),
                    )

                    # Call on_start with context
                    if self.lease:
                        self.lease.check()
                    task_instance.on_start(current_context)

                    # Wrap the run method as a Prefect task with NO_CACHE to avoid serialization errors
                    def run_task(context: dict[str, Any]) -> dict[str, Any]:
                        logger = get_run_logger()
                        logger.info(f"--> Running {task_name}")
                        if self.lease:
                            self.lease.check()
                        result = task_instance.run(context)
                        return result or {}

                    wrapped_run_task = task(
                        name=f"{task_name}_run",
                        retries=1,
                        retry_delay_seconds=3,
                        cache_policy=NO_CACHE,
                    )(run_task)

                    # Execute task and get PrefectFuture
                    task_future = wrapped_run_task(current_context)
                    # Await the future result asynchronously
                    if callable(getattr(task_future, "result", None)):
                        current_context = cast(PrefectFuture, task_future).result()
                    elif isinstance(task_future, dict) and "result" in task_future:
                        current_context = task_future["result"]
                    else:
                        current_context = current_context

                    if task_run_id:
                        current_context["task_run_id"] = task_run_id
                    if lookup_pipeline_gate:
                        current_context.pop("_lookup_job_claim", None)
                        current_context.pop("_lookup_pipeline_gate", None)

                    # Fan-out and review pause hand control to other workflows
                    # or an operator. Skip remaining tasks and the cleanup block.
                    if current_context.get("pipeline_state") == "fan_out":
                        output_summary = self._context_summary(current_context)
                        current_context.setdefault("fan_out_start_task_index", task_index + 1)
                        if state_service is not None and task_run_id:
                            with claim_write(state_service.conn, self.lease):
                                state_service.complete_task(task_run_id, output_summary)
                        self.logger.info("Pipeline fan-out after task '%s'.", task_name)
                        return current_context

                    if current_context.get("pipeline_state") == "paused":
                        output_summary = self._context_summary(current_context)
                        lookup_review_paused = lookup_pipeline_gate and current_context.pop("lookup_review_paused", False)
                        if state_service is not None and task_run_id and not lookup_review_paused:
                            with claim_write(state_service.conn, self.lease):
                                durable_run = state_service.task_runs.get(task_run_id)
                                if durable_run and durable_run["status"] != "completed":
                                    state_service.pause_task(task_run_id, output_summary)
                                    state_service.pause_document(str(current_context["document_id"]))
                                    FanInService(state_service.conn).finalize_leaf(current_context)
                        self.logger.info("Pipeline paused after task '%s'.", task_name)
                        return current_context

                    # Tasks may return a registered error instead of raising;
                    # both forms must fail the durable run and honor on_error.
                    if current_context.get("error"):
                        current_context["error"] = _redact_text(str(current_context["error"]))
                        self._ensure_fatal_failure(
                            current_context,
                            task_key=task_key,
                            task_index=task_index,
                            module_name=str(module_name),
                            class_name=str(class_name),
                            error=current_context["error"],
                        )
                        output_summary = self._context_summary(current_context)
                        if state_service is not None and task_run_id:
                            with claim_write(state_service.conn, self.lease):
                                state_service.fail_task(task_run_id, str(current_context["error"]), output_summary)
                        if on_error == "stop":
                            self.logger.critical(f"Stopping pipeline due to error in task '{task_name}'.")
                            break
                        else:
                            self.logger.warning(f"Continuing pipeline despite error in task '{task_name}'.")
                            # Clear transient errors for the next task while
                            # retaining history for terminal failure reporting.
                            self._continue_after_failure(current_context)
                    else:
                        output_summary = self._context_summary(current_context)
                        if (module_name, class_name) == ASSIGN_NANOID_TASK and first_lookup_index < len(pipeline_config):
                            output_summary["nanoid"] = current_context["data"]["nanoid"]
                        if state_service is not None and task_run_id:
                            with claim_write(state_service.conn, self.lease):
                                state_service.complete_task(task_run_id, output_summary)

                except JobClaimLost:
                    raise
                except TaskSetupError as e:
                    # Invalid/unapproved implementations always stop execution;
                    # on_error=continue cannot bypass the task approval boundary.
                    self.logger.error("Task '%s' setup failed: %s", task_name, e)
                    current_context["error"] = _redact_text(str(e))
                    current_context["error_step"] = task_name
                    current_context["fatal_failure"] = {
                        "failure_type": "task_setup_failed",
                        "task_key": task_key,
                        "task_index": task_index,
                        "module_name": str(module_name),
                        "class_name": str(class_name),
                        "message": current_context["error"],
                        "operator_action": (
                            "Restore the configured task implementation or approval, restart the application, "
                            "and re-ingest the source document."
                        ),
                    }
                    if state_service is not None and task_run_id:
                        with claim_write(state_service.conn, self.lease):
                            state_service.fail_task(
                                task_run_id,
                                str(current_context["error"]),
                                self._context_summary(current_context),
                            )
                    break
                except TaskError as e:
                    self.logger.error(f"Task '{task_name}' failed with TaskError: {e}")
                    current_context["error"] = str(e)
                    current_context["error"] = _redact_text(current_context["error"])
                    current_context["error_step"] = task_name
                    self._ensure_fatal_failure(
                        current_context,
                        task_key=task_key,
                        task_index=task_index,
                        module_name=str(module_name),
                        class_name=str(class_name),
                        error=e,
                    )
                    if state_service is not None and task_run_id:
                        with claim_write(state_service.conn, self.lease):
                            state_service.fail_task(
                                task_run_id,
                                str(current_context["error"]),
                                self._context_summary(current_context),
                            )
                    if on_error == "stop":
                        self.logger.critical(f"Stopping pipeline due to TaskError in task '{task_name}'.")
                        break
                    self._continue_after_failure(current_context)
                except SystemExit as e:
                    self.logger.error(f"Task '{task_name}' setup failed: {e}")
                    current_context["error"] = f"Task setup failed: {e}"
                    current_context["error"] = _redact_text(current_context["error"])
                    current_context["error_step"] = task_name
                    self._ensure_fatal_failure(
                        current_context,
                        task_key=task_key,
                        task_index=task_index,
                        module_name=str(module_name),
                        class_name=str(class_name),
                        error=current_context["error"],
                    )
                    if state_service is not None and task_run_id:
                        with claim_write(state_service.conn, self.lease):
                            state_service.fail_task(task_run_id, str(current_context["error"]), self._context_summary(current_context))
                    raise
                except Exception as e:
                    self.logger.error(f"Unexpected error in task '{task_name}': {e}")
                    current_context["error"] = f"Unexpected error: {e}"
                    current_context["error"] = _redact_text(current_context["error"])
                    current_context["error_step"] = task_name
                    self._ensure_fatal_failure(
                        current_context,
                        task_key=task_key,
                        task_index=task_index,
                        module_name=str(module_name),
                        class_name=str(class_name),
                        error=e,
                    )
                    if state_service is not None and task_run_id:
                        with claim_write(state_service.conn, self.lease):
                            state_service.fail_task(
                                task_run_id,
                                str(current_context["error"]),
                                self._context_summary(current_context),
                            )
                    if on_error == "stop":
                        self.logger.critical(f"Stopping pipeline due to unexpected error in task '{task_name}'.")
                        break
                    self._continue_after_failure(current_context)
                finally:
                    if state_service is not None:
                        state_service.conn.close()

            # Track cleanup as an internal run after normal completion or failure.
            # It must not advance the configured cursor used for recovery.
            if self.lease:
                self.lease.check()
            self.logger.info("Executing mandatory housekeeping task.")
            final_context = current_context
            cleanup_state_service = None
            cleanup_task_run_id = None
            cleanup_task_index = len(pipeline_config)
            previous_task_position = {
                key: (key in current_context, current_context.get(key))
                for key in ("current_task_key", "current_task_index", "task_run_id")
            }
            current_context["current_task_key"] = INTERNAL_CLEANUP_TASK_KEY
            current_context["current_task_index"] = cleanup_task_index
            try:
                cleanup_state_service = self._state_service(current_context)
                if cleanup_state_service is not None:
                    with claim_write(cleanup_state_service.conn, self.lease):
                        cleanup_task_run = cleanup_state_service.start_internal_task(
                            batch_id=str(current_context["batch_id"]),
                            document_id=str(current_context["document_id"]),
                            task_key=INTERNAL_CLEANUP_TASK_KEY,
                            task_index=cleanup_task_index,
                            module_name=INTERNAL_CLEANUP_MODULE,
                            class_name=INTERNAL_CLEANUP_CLASS,
                            input_data=self._context_summary(current_context),
                        )
                        cleanup_task_run_id = cleanup_task_run["id"]
                        current_context["task_run_id"] = cleanup_task_run_id

                housekeeping_task_instance = CleanupTask(
                    config_manager=self.task_config_manager
                )
                housekeeping_task_instance.on_start(current_context)

                @task(name="cleanup_task_run", retries=1, retry_delay_seconds=3, cache_policy=NO_CACHE)
                def wrapped_housekeeping_run_task(context: dict):
                    logger = get_run_logger()
                    logger.info("--> Running cleanup_task")
                    if self.lease:
                        self.lease.check()
                    result = housekeeping_task_instance.run(context)
                    return result or {}

                final_future = wrapped_housekeeping_run_task(current_context)
                if callable(getattr(final_future, "result", None)):
                    final_context = cast(PrefectFuture, final_future).result()
                elif isinstance(final_future, dict) and "result" in final_future:
                    final_context = final_future["result"]
                else:
                    final_context = current_context

                if cleanup_state_service is not None and cleanup_task_run_id:
                    with claim_write(cleanup_state_service.conn, self.lease):
                        cleanup_state_service.complete_task(
                            cleanup_task_run_id,
                            self._context_summary(final_context),
                        )
                # Successful cleanup must not hide an earlier continued failure
                # or leave recovery pointing at the internal cleanup task.
                self._restore_task_position(final_context, previous_task_position)
                self._restore_continued_failure(final_context)
                self._finalize_leaf(final_context)
                return final_context
            except JobClaimLost:
                raise
            except Exception as e:
                self.logger.critical(f"Housekeeping task failed: {e}")
                failure_context = final_context if isinstance(final_context, dict) else current_context
                failure_context["error"] = _redact_text(str(e))
                failure_context["error_step"] = INTERNAL_CLEANUP_TASK_KEY
                self._ensure_fatal_failure(
                    failure_context,
                    task_key=INTERNAL_CLEANUP_TASK_KEY,
                    task_index=cleanup_task_index,
                    module_name=INTERNAL_CLEANUP_MODULE,
                    class_name=INTERNAL_CLEANUP_CLASS,
                    error=e,
                )
                if cleanup_state_service is not None and cleanup_task_run_id:
                    with claim_write(cleanup_state_service.conn, self.lease):
                        cleanup_state_service.fail_task(
                            cleanup_task_run_id,
                            str(failure_context["error"]),
                            self._context_summary(failure_context),
                        )
                self._restore_task_position(failure_context, previous_task_position)
                self._finalize_leaf(failure_context)
                return failure_context
            finally:
                if cleanup_state_service is not None:
                    cleanup_state_service.conn.close()
        return dynamic_flow

    @staticmethod
    def _restore_task_position(
        context: Dict[str, Any],
        previous: Dict[str, tuple[bool, Any]],
    ) -> None:
        """Restore configured pipeline position after an internal task finishes."""
        for key, (was_present, value) in previous.items():
            if was_present:
                context[key] = value
            else:
                context.pop(key, None)

    def _finalize_leaf(self, context: Dict[str, Any]) -> None:
        """Run fan-in finalization for SQLite-backed leaf contexts."""
        if context.get("pipeline_state") == "fan_out":
            return
        if not context.get("document_id") and not context.get("id"):
            return
        try:
            with managed_connect(self.config_manager) as conn, claim_write(conn, self.lease):
                FanInService(conn).finalize_leaf(context)
        except JobClaimLost:
            raise
        except Exception:
            self.logger.exception("Fan-in finalization failed for %s", context.get("document_id") or context.get("id"))
