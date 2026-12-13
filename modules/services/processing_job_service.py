"""Durable document-processing queue coordination."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import sqlite3
from typing import Any

from modules.db.connection import immediate_transaction
from modules.db.repositories import DocumentRepository, ProcessingJobRepository, ReviewRepository, TaskRunRepository
from modules.services.fan_in_service import FanInService
from modules.services.workflow_state_service import WorkflowStateService


class ProcessingJobService:
    """Coordinate durable queue records without executing workflow code."""

    def __init__(self, conn: sqlite3.Connection, *, max_attempts: int = 3) -> None:
        self.conn = conn
        self.max_attempts = max(1, int(max_attempts))
        self.jobs = ProcessingJobRepository(conn)

    def enqueue_documents(
        self, *, batch_id: str, document_ids: list[str]
    ) -> list[dict[str, Any]]:
        """Create idempotent queued jobs for assigned root documents."""
        return [
            self.jobs.enqueue(
                batch_id=batch_id,
                document_id=document_id,
                max_attempts=self.max_attempts,
            )
            for document_id in document_ids
        ]

    def recover_expired(self) -> None:
        """Close exhausted jobs and reconcile unfinished documents before requeueing."""
        with immediate_transaction(self.conn):
            batches: set[str] = set()
            for row in self.jobs.fail_exhausted():
                document = DocumentRepository(self.conn).get(row["document_id"])
                if row["review_item_id"]:
                    self.fail_review_continuation(dict(row), "lease_expired_attempts_exhausted")
                elif document and document["status"] in {"pending", "received", "queued", "processing"}:
                    WorkflowStateService(self.conn).transition_document(
                        row["document_id"], "failed", reason="lease_expired_attempts_exhausted",
                    )
                    batches.add(row["batch_id"])
            for batch_id in batches:
                FanInService(self.conn).recompute_batch(batch_id)
            self.jobs.requeue_expired()

    def active_review_continuation(self, job: dict[str, Any]) -> dict[str, Any] | None:
        """Return the completed review if this job still owns the pending continuation."""
        document = DocumentRepository(self.conn).get(job["document_id"])
        if not document or document["status"] != "resuming":
            return None
        review = ReviewRepository(self.conn).find_latest_for_document(job["document_id"])
        if review and review["id"] == job["review_item_id"] and review["status"] == "completed":
            return review
        return None

    def continuation_task_runs(self, job: dict[str, Any]) -> list[dict[str, Any]]:
        """Detect downstream execution even when the system clock changes."""
        started_at = job["started_at"]
        if not started_at:
            return []
        return TaskRunRepository(self.conn).list_after_review(
            job["document_id"], job["review_item_id"], started_at,
        )

    def fail_review_continuation(self, job: dict[str, Any], reason: str) -> None:
        """Close an interrupted continuation without replaying downstream side effects."""
        if self.active_review_continuation(job) is None:
            return
        state = WorkflowStateService(self.conn)
        for run in self.continuation_task_runs(job):
            if run["status"] in {"started", "running"}:
                state.fail_task(run["id"], reason)
        state.transition_document(job["document_id"], "failed", reason=reason)
        FanInService(self.conn).finalize_leaf({"document_id": job["document_id"], "error": reason})

    @staticmethod
    def retry_at(delay_seconds: float) -> str:
        """Return an ISO timestamp for the next retry attempt."""
        return (datetime.now(timezone.utc) + timedelta(seconds=max(0, delay_seconds))).isoformat()
