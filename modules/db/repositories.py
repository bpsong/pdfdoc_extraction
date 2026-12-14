"""Repository classes for SQLite-backed application state."""

from __future__ import annotations

import hashlib
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, NamedTuple

from modules.db.connection import (
    json_dumps,
    json_loads,
    json_value_dumps,
    immediate_transaction,
    transaction,
    utc_now,
)


TERMINAL_STATUSES = {"completed", "Pipeline Completed Successfully", "review_completed"}


class ManualSplitRepository:
    """Persist version-pinned manual decisions and optimistic draft revisions."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def get_for_task(self, document_id: str, version_id: str, task_key: str) -> dict[str, Any] | None:
        return _row_to_dict(self.conn.execute(
            "SELECT * FROM manual_split_decisions WHERE document_id=? AND pipeline_version_id=? AND task_key=?",
            (document_id, version_id, task_key),
        ).fetchone())

    def get_for_review(self, review_id: str) -> dict[str, Any] | None:
        return _row_to_dict(self.conn.execute(
            "SELECT * FROM manual_split_decisions WHERE review_item_id=?", (review_id,),
        ).fetchone())

    def create(self, *, context: dict[str, Any], source_sha256: str, page_count: int, checkpoint: dict[str, Any]) -> dict[str, Any]:
        decision_id, now = _new_id(), utc_now()
        self.conn.execute(
            """INSERT INTO manual_split_decisions
            (id,document_id,pipeline_version_id,task_key,task_index,task_run_id,source_sha256,page_count,checkpoint_json,created_at,updated_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (decision_id, context["document_id"], context["pipeline_version_id"],
             context["current_task_key"], context["current_task_index"], context["task_run_id"],
             source_sha256, page_count, json_dumps(checkpoint), now, now),
        )
        return self.get_for_task(str(context["document_id"]), str(context["pipeline_version_id"]), str(context["current_task_key"])) or {}

    def attach_review(self, decision_id: str, review_id: str) -> None:
        self.conn.execute("UPDATE manual_split_decisions SET review_item_id=? WHERE id=?", (review_id, decision_id))

    def save(self, decision_id: str, boundaries: list[int], revision: int, *, action: str | None = None, reason: str | None = None, user: str | None = None) -> bool:
        now = utc_now()
        return self.conn.execute(
            """UPDATE manual_split_decisions SET boundaries_json=?,revision=revision+1,action=?,skip_reason=?,
            decided_by=?,decided_at=?,updated_at=? WHERE id=? AND revision=? AND action IS NULL""",
            (json_dumps(boundaries), action, reason, user, now if action else None, now, decision_id, revision),
        ).rowcount == 1

    def set_phase(self, decision_id: str, phase: str) -> None:
        self.conn.execute("UPDATE manual_split_decisions SET phase=?,updated_at=? WHERE id=?", (phase, utc_now(), decision_id))


class PendingUploadRepository:
    """Track final paths owned by uploads that have yet to commit."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def reserve(self, paths: list[str]) -> None:
        self.conn.executemany(
            "INSERT INTO pending_upload_files(file_path) VALUES (?)",
            [(path,) for path in paths],
        )

    def list_paths(self, paths: list[str] | None = None) -> list[str]:
        if paths is None:
            rows = self.conn.execute("SELECT file_path FROM pending_upload_files")
        else:
            rows = self.conn.execute(
                "SELECT file_path FROM pending_upload_files "
                "WHERE file_path IN (SELECT value FROM json_each(?))",
                (json_dumps(paths),),
            )
        return [row["file_path"] for row in rows]

    def release(self, paths: list[str]) -> None:
        self.conn.executemany(
            "DELETE FROM pending_upload_files WHERE file_path = ?",
            [(path,) for path in paths],
        )


class UploadSubmissionRepository:
    """Retain accepted submission receipts for safe retries and status lookup."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def get(self, username: str, submission_id: str) -> dict | None:
        row = self.conn.execute(
            "SELECT * FROM upload_submissions WHERE username = ? AND submission_id = ?",
            (username, submission_id),
        ).fetchone()
        return dict(row) if row else None

    def record(self, username: str, submission_id: str, fingerprint: str, response: dict) -> None:
        """Write in the same transaction as the accepted batch and jobs."""
        self.conn.execute(
            "INSERT INTO upload_submissions VALUES (?, ?, ?, ?, ?)",
            (username, submission_id, fingerprint, json_dumps(response), utc_now()),
        )


class ProcessingHistoryRepository:
    """Query and remove explicitly selected whole-batch processing history.

    Callers own the transaction and eligibility policy. The temporary selection
    avoids SQLite parameter limits for large historical batches.
    """

    DOCUMENT_SCOPE = "document_id IN (SELECT id FROM documents WHERE batch_id IN (SELECT id FROM cleanup_batch_selection))"
    BATCH_SCOPE = "batch_id IN (SELECT id FROM cleanup_batch_selection)"
    SCOPES = {
        "review_locks": "review_item_id IN (SELECT id FROM review_items WHERE batch_id IN (SELECT id FROM cleanup_batch_selection))",
        "manual_split_decisions": DOCUMENT_SCOPE,
        "lookup_decisions": DOCUMENT_SCOPE,
        "extracted_fields": DOCUMENT_SCOPE,
        "extraction_results": DOCUMENT_SCOPE,
        "document_files": DOCUMENT_SCOPE,
        "processing_jobs": BATCH_SCOPE,
        "review_items": BATCH_SCOPE,
        "task_runs": BATCH_SCOPE,
        "documents": BATCH_SCOPE,
        "batches": "id IN (SELECT id FROM cleanup_batch_selection)",
        "upload_submissions": "json_extract(response_json, '$.batch.id') IN (SELECT id FROM cleanup_batch_selection)",
    }

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def candidate_rows(self, template_id: str) -> dict[str, list[dict[str, Any]]]:
        """Load processing state without extraction contents or file paths."""
        queries = {
            "batches": "SELECT id, status, updated_at FROM batches WHERE pipeline_template_id = ?",
            "documents": "SELECT id, batch_id, parent_document_id, pipeline_template_id, status, updated_at FROM documents WHERE batch_id IN (SELECT id FROM batches WHERE pipeline_template_id = ?)",
            "processing_jobs": "SELECT id, batch_id, status, updated_at FROM processing_jobs WHERE batch_id IN (SELECT id FROM batches WHERE pipeline_template_id = ?)",
            "task_runs": "SELECT id, batch_id, status, started_at, ended_at FROM task_runs WHERE batch_id IN (SELECT id FROM batches WHERE pipeline_template_id = ?)",
            "review_items": "SELECT id, batch_id, status, created_at, updated_at, completed_at FROM review_items WHERE batch_id IN (SELECT id FROM batches WHERE pipeline_template_id = ?)",
            "artifact_activity": "SELECT d.batch_id, f.created_at FROM document_files f JOIN documents d ON d.id=f.document_id WHERE d.batch_id IN (SELECT id FROM batches WHERE pipeline_template_id = ?)",
            "extraction_activity": "SELECT d.batch_id, e.created_at FROM extraction_results e JOIN documents d ON d.id=e.document_id WHERE d.batch_id IN (SELECT id FROM batches WHERE pipeline_template_id = ?)",
            "field_activity": "SELECT d.batch_id, e.updated_at FROM extracted_fields e JOIN documents d ON d.id=e.document_id WHERE d.batch_id IN (SELECT id FROM batches WHERE pipeline_template_id = ?)",
            "lookup_decisions": "SELECT d.batch_id, l.created_at FROM lookup_decisions l JOIN documents d ON d.id=l.document_id WHERE d.batch_id IN (SELECT id FROM batches WHERE pipeline_template_id = ?)",
            "manual_split_decisions": "SELECT m.id, d.batch_id, m.phase, m.updated_at FROM manual_split_decisions m JOIN documents d ON d.id = m.document_id WHERE d.batch_id IN (SELECT id FROM batches WHERE pipeline_template_id = ?)",
            "review_locks": "SELECT l.id, r.batch_id, l.expires_at FROM review_locks l JOIN review_items r ON r.id = l.review_item_id WHERE r.batch_id IN (SELECT id FROM batches WHERE pipeline_template_id = ?)",
            "external_children": "SELECT DISTINCT p.batch_id FROM documents c JOIN documents p ON p.id = c.parent_document_id WHERE c.batch_id != p.batch_id AND p.batch_id IN (SELECT id FROM batches WHERE pipeline_template_id = ?)",
            "external_parents": "SELECT DISTINCT c.batch_id FROM documents c JOIN documents p ON p.id = c.parent_document_id WHERE c.batch_id != p.batch_id AND c.batch_id IN (SELECT id FROM batches WHERE pipeline_template_id = ?)",
        }
        return {
            table: [dict(row) for row in self.conn.execute(sql, (template_id,))]
            for table, sql in queries.items()
        }

    def select_batches(self, batch_ids: list[str]) -> None:
        """Replace the connection-local selection; never persists customer data."""
        self.conn.execute("CREATE TEMP TABLE IF NOT EXISTS cleanup_batch_selection (id TEXT PRIMARY KEY)")
        self.conn.execute("DELETE FROM cleanup_batch_selection")
        self.conn.executemany(
            "INSERT INTO cleanup_batch_selection(id) VALUES (?)",
            ((batch_id,) for batch_id in batch_ids),
        )

    def selected_summary(self) -> tuple[dict[str, int], str]:
        """Return counts and a streamed content digest for the exact selection."""
        digest = hashlib.sha256()
        counts: dict[str, int] = {}
        for table, scope in self.SCOPES.items():
            counts[table] = 0
            order = "username, submission_id" if table == "upload_submissions" else "id"
            for row in self.conn.execute(f"SELECT * FROM {table} WHERE {scope} ORDER BY {order}"):
                counts[table] += 1
                digest.update(json_dumps([table, dict(row)]).encode("utf-8"))
        return counts, digest.hexdigest()

    def delete_selected_table(self, table: str) -> int:
        """Delete one allowed table in the service's dependency order."""
        if table not in self.SCOPES or table == "upload_submissions":
            raise ValueError("Unsupported cleanup table.")
        return self.conn.execute(
            f"DELETE FROM {table} WHERE {self.SCOPES[table]}"
        ).rowcount

    def tombstone_selected_receipts(self) -> int:
        """Keep idempotency keys while removing stale response payloads."""
        return self.conn.execute(
            f"UPDATE upload_submissions SET response_json = ? WHERE {self.SCOPES['upload_submissions']}",
            (json_dumps({"purged": True}),),
        ).rowcount

    def record_preview(
        self, *, template_id: str, user: str, cutoff: str,
        fingerprint: str, expires_at: str,
    ) -> dict[str, Any]:
        """Store a short-lived preview bound to its administrator and cutoff."""
        now, preview_id = utc_now(), _new_id()
        self.conn.execute("DELETE FROM pipeline_cleanup_previews WHERE expires_at <= ?", (now,))
        self.conn.execute(
            "INSERT INTO pipeline_cleanup_previews VALUES (?, ?, ?, ?, ?, ?, ?)",
            (preview_id, template_id, user, cutoff, fingerprint, now, expires_at),
        )
        return self.get_preview(preview_id) or {}

    def get_preview(self, preview_id: str) -> dict[str, Any] | None:
        return _row_to_dict(self.conn.execute(
            "SELECT * FROM pipeline_cleanup_previews WHERE id = ?", (preview_id,),
        ).fetchone())

    def consume_preview(self, preview_id: str) -> None:
        self.conn.execute("DELETE FROM pipeline_cleanup_previews WHERE id = ?", (preview_id,))

    def pipeline_impact(self, template_id: str) -> dict[str, Any]:
        """Return archive impact without modifying intake or processing state."""
        counts = {}
        for table, column in (
            ("pipeline_versions", "template_id"),
            ("batches", "pipeline_template_id"),
            ("documents", "pipeline_template_id"),
        ):
            counts[table] = self.conn.execute(
                f"SELECT COUNT(*) FROM {table} WHERE {column} = ?", (template_id,),
            ).fetchone()[0]
        bindings = self.conn.execute(
            "SELECT id, folder_path, enabled, retired_at FROM watch_folder_bindings WHERE pipeline_template_id = ? ORDER BY folder_path",
            (template_id,),
        ).fetchall()
        counts["pending_reviews"] = self.conn.execute(
            "SELECT COUNT(*) FROM review_items WHERE status != 'completed' AND batch_id IN (SELECT id FROM batches WHERE pipeline_template_id = ?)",
            (template_id,),
        ).fetchone()[0]
        counts["active_jobs"] = self.conn.execute(
            "SELECT COUNT(*) FROM processing_jobs WHERE status IN ('queued', 'running') AND batch_id IN (SELECT id FROM batches WHERE pipeline_template_id = ?)",
            (template_id,),
        ).fetchone()[0]
        return {"counts": counts, "bindings": [dict(row) for row in bindings]}


FAILED_STATUSES = {"failed", "Workflow Trigger Failed", "Pipeline Completed with Errors"}
FIXED_USERS = {"admin": "admin", "operator": "operator"}


class ReviewLockConflictError(ValueError):
    """Raised when an active review lock is owned by another operator."""


def _new_id() -> str:
    """Create a UUID string for database primary keys."""
    return str(uuid.uuid4())


def _row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    """Convert a SQLite row to a plain dictionary."""
    return dict(row) if row is not None else None


class UserRepository:
    """Persistence for the two fixed application users."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def get(self, username: str) -> dict[str, Any] | None:
        return _row_to_dict(
            self.conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        )

    def list(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT username, role, token_version, created_at, password_updated_at "
            "FROM users ORDER BY CASE username WHEN 'admin' THEN 0 ELSE 1 END"
        ).fetchall()
        return [dict(row) for row in rows]

    def initialize(self, password_hashes: dict[str, str], *, overwrite: bool = False) -> None:
        if set(password_hashes) != set(FIXED_USERS):
            raise ValueError("Exactly admin and operator credentials are required")
        existing = int(self.conn.execute("SELECT COUNT(*) FROM users").fetchone()[0])
        if existing and not overwrite:
            raise ValueError("Users are already initialized")
        now = utc_now()
        with transaction(self.conn):
            if overwrite:
                self.conn.execute("DELETE FROM users")
            for username, role in FIXED_USERS.items():
                self.conn.execute(
                    "INSERT INTO users(username, role, password_hash, token_version, created_at, password_updated_at) "
                    "VALUES (?, ?, ?, 1, ?, ?)",
                    (username, role, password_hashes[username], now, now),
                )

    def update_password(self, username: str, password_hash: str) -> None:
        if username not in FIXED_USERS:
            raise ValueError("Unknown fixed user")
        with transaction(self.conn):
            cursor = self.conn.execute(
                "UPDATE users SET password_hash = ?, token_version = token_version + 1, "
                "password_updated_at = ? WHERE username = ?",
                (password_hash, utc_now(), username),
            )
            if cursor.rowcount != 1:
                raise ValueError("User accounts are not initialized")


class RuntimeComponentHealthRepository:
    """Persistence for run-scoped process health and heartbeat records."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def upsert(
        self,
        *,
        run_id: str,
        component: str,
        status: str,
        process_id: int | None,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        now = utc_now()
        with transaction(self.conn):
            self.conn.execute(
                """
                INSERT INTO runtime_component_health(
                    run_id, component, process_id, status, started_at,
                    last_heartbeat_at, details_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(run_id, component) DO UPDATE SET
                    process_id = COALESCE(
                        excluded.process_id,
                        runtime_component_health.process_id
                    ),
                    status = excluded.status,
                    last_heartbeat_at = excluded.last_heartbeat_at,
                    details_json = excluded.details_json
                """,
                (
                    run_id,
                    component,
                    process_id,
                    status,
                    now,
                    now,
                    json_dumps(details),
                ),
            )
        return self.get(run_id, component) or {}

    def get(self, run_id: str, component: str) -> dict[str, Any] | None:
        return _row_to_dict(
            self.conn.execute(
                "SELECT * FROM runtime_component_health "
                "WHERE run_id = ? AND component = ?",
                (run_id, component),
            ).fetchone()
        )

    def list_for_run(self, run_id: str) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM runtime_component_health "
            "WHERE run_id = ? ORDER BY component",
            (run_id,),
        ).fetchall()
        return [dict(row) for row in rows]

class BatchRepository:
    """CRUD helpers for ingestion batches."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def create(
        self,
        *,
        source: str,
        original_filename: str | None = None,
        status: str = "pending",
        metadata: dict[str, Any] | None = None,
        batch_id: str | None = None,
        pipeline_template_id: str | None = None,
        pipeline_version_id: str | None = None,
        pipeline_assignment_source: str | None = None,
        ingress_binding_id: str | None = None,
    ) -> dict[str, Any]:
        now = utc_now()
        batch_id = batch_id or _new_id()
        with transaction(self.conn):
            self.conn.execute(
                """
                INSERT INTO batches(
                    id, source, original_filename, status, pipeline_template_id,
                    pipeline_version_id, pipeline_assignment_source, ingress_binding_id,
                    created_at, updated_at, metadata_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    batch_id,
                    source,
                    original_filename,
                    status,
                    pipeline_template_id,
                    pipeline_version_id,
                    pipeline_assignment_source,
                    ingress_binding_id,
                    now,
                    now,
                    json_dumps(metadata),
                ),
            )
        return self.get(batch_id) or {}

    def get(self, batch_id: str) -> dict[str, Any] | None:
        return _row_to_dict(self.conn.execute("SELECT * FROM batches WHERE id = ?", (batch_id,)).fetchone())

    def list(
        self,
        *,
        limit: int = 100,
        offset: int = 0,
        sort_by: str = "created_at",
        sort_dir: str = "desc",
    ) -> list[dict[str, Any]]:
        sort_columns = {
            "created_at": "created_at",
            "filename": "original_filename COLLATE NOCASE",
            "source": "source COLLATE NOCASE",
            "status": "status COLLATE NOCASE",
        }
        order_column = sort_columns.get(sort_by, "created_at")
        order_direction = "ASC" if sort_dir.lower() == "asc" else "DESC"
        rows = self.conn.execute(
            f"""
            SELECT batches.*, (
                SELECT d.original_filename FROM documents d
                WHERE d.batch_id = batches.id AND d.parent_document_id IS NULL
                ORDER BY d.created_at, d.id LIMIT 1
            ) AS source_filename
            FROM batches ORDER BY {order_column} {order_direction}, id {order_direction}
            LIMIT ? OFFSET ?
            """,
            (limit, offset),
        ).fetchall()
        return [dict(row) for row in rows]

    def count(self) -> int:
        """Return the total number of ingestion batches."""
        row = self.conn.execute("SELECT COUNT(*) AS count FROM batches").fetchone()
        return int(row["count"] if row else 0)

    def update_status(self, batch_id: str, status: str) -> None:
        with transaction(self.conn):
            self.conn.execute(
                "UPDATE batches SET status = ?, updated_at = ? WHERE id = ?",
                (status, utc_now(), batch_id),
            )

    def recompute_counts(self, batch_id: str) -> dict[str, Any] | None:
        row = self.conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN status IN ('completed', 'review_completed') THEN 1 ELSE 0 END) AS completed,
                SUM(CASE WHEN status IN ('failed') THEN 1 ELSE 0 END) AS failed,
                SUM(CASE WHEN status IN ('queued', 'received') THEN 1 ELSE 0 END) AS queued
            FROM documents
            WHERE batch_id = ?
            """,
            (batch_id,),
        ).fetchone()
        total = int(row["total"] or 0)
        completed = int(row["completed"] or 0)
        failed = int(row["failed"] or 0)
        queued = int(row["queued"] or 0)
        if failed:
            status = "failed"
        elif total and completed == total:
            status = "completed"
        elif total and queued == total:
            status = "queued"
        elif total:
            status = "processing"
        else:
            status = "pending"
        with transaction(self.conn):
            self.conn.execute(
                """
                UPDATE batches
                SET total_documents = ?, completed_documents = ?, failed_documents = ?,
                    status = ?, updated_at = ?
                WHERE id = ?
                """,
                (total, completed, failed, status, utc_now(), batch_id),
            )
        return self.get(batch_id)


class JobClaim(NamedTuple):
    """Identify one execution, including successive claims by the same worker."""

    job_id: str
    worker_id: str
    attempt_count: int


class ProcessingJobRepository:
    """Durable queue operations for document workflow dispatch."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def enqueue(
        self,
        *,
        batch_id: str,
        document_id: str,
        max_attempts: int = 3,
        available_at: str | None = None,
        review_item_id: str | None = None,
    ) -> dict[str, Any]:
        """Queue initial work once per document or continuation once per review."""
        if max_attempts < 1:
            raise ValueError("max_attempts must be positive")
        job_id = _new_id()
        now = utc_now()
        with immediate_transaction(self.conn):
            existing = self.get_for_document(document_id, review_item_id=review_item_id)
            if existing is not None:
                return existing
            self.conn.execute(
                """
                INSERT INTO processing_jobs(
                    id, batch_id, document_id, review_item_id, status, available_at,
                    max_attempts, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 'queued', ?, ?, ?, ?)
                """,
                (
                    job_id,
                    batch_id,
                    document_id,
                    review_item_id,
                    available_at or now,
                    max_attempts,
                    now,
                    now,
                ),
            )
        return self.get(job_id) or {}

    def get(self, job_id: str) -> dict[str, Any] | None:
        return _row_to_dict(
            self.conn.execute(
                "SELECT * FROM processing_jobs WHERE id = ?", (job_id,)
            ).fetchone()
        )

    def get_for_document(
        self, document_id: str, *, review_item_id: str | None = None,
    ) -> dict[str, Any] | None:
        return _row_to_dict(
            self.conn.execute(
                "SELECT * FROM processing_jobs WHERE document_id = ? AND review_item_id IS ?",
                (document_id, review_item_id),
            ).fetchone()
        )

    def list_for_batch(self, batch_id: str) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM processing_jobs WHERE batch_id = ? ORDER BY created_at",
            (batch_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def has_review_continuation(self, document_id: str) -> bool:
        """Check whether processing for a document already reached review approval."""
        return self.conn.execute(
            "SELECT 1 FROM processing_jobs WHERE document_id = ? AND review_item_id IS NOT NULL LIMIT 1",
            (document_id,),
        ).fetchone() is not None

    def claim_next(
        self,
        *,
        worker_id: str,
        lease_expires_at: str,
    ) -> dict[str, Any] | None:
        """Atomically claim the oldest job ready for execution."""
        now = utc_now()
        with immediate_transaction(self.conn):
            row = self.conn.execute(
                """
                SELECT job.* FROM processing_jobs AS job
                WHERE job.status = 'queued' AND job.attempt_count < job.max_attempts AND job.available_at <= ?
                  AND NOT EXISTS (
                      SELECT 1 FROM processing_jobs AS active
                      WHERE active.document_id = job.document_id AND active.status = 'running'
                  )
                ORDER BY available_at, created_at
                LIMIT 1
                """,
                (now,),
            ).fetchone()
            if row is None:
                return None
            cursor = self.conn.execute(
                """
                UPDATE processing_jobs
                SET status = 'running', attempt_count = attempt_count + 1,
                    worker_id = ?, lease_expires_at = ?, started_at = COALESCE(started_at, ?),
                    updated_at = ?
                WHERE id = ? AND status = 'queued' AND attempt_count < max_attempts
                """,
                (worker_id, lease_expires_at, now, now, row["id"]),
            )
            if cursor.rowcount != 1:
                return None
            return self.get(str(row["id"]))

    def requeue_expired(self) -> int:
        """Return expired leases to the queue for crash recovery."""
        now = utc_now()
        with transaction(self.conn):
            cursor = self.conn.execute(
                """
                UPDATE processing_jobs
                SET status = 'queued', worker_id = NULL, lease_expires_at = NULL,
                    available_at = ?, updated_at = ?
                WHERE status = 'running' AND lease_expires_at IS NOT NULL
                  AND lease_expires_at <= ? AND attempt_count < max_attempts
                """,
                (now, now, now),
            )
        return int(cursor.rowcount)

    def fail_exhausted(self) -> list[sqlite3.Row]:
        """Close expired final attempts and exhausted rows queued by older workers."""
        now = utc_now()
        return self.conn.execute(
            """UPDATE processing_jobs SET status = 'failed', worker_id = NULL,
                      lease_expires_at = NULL, last_error = 'lease_expired_attempts_exhausted',
                      updated_at = ?
               WHERE attempt_count >= max_attempts AND
                     (status = 'queued' OR (status = 'running' AND lease_expires_at <= ?))
               RETURNING document_id, batch_id, review_item_id, started_at""",
            (now, now),
        ).fetchall()

    _ACTIVE_CLAIM = ("id = ? AND worker_id = ? AND attempt_count = ? "
                     "AND status = 'running' AND lease_expires_at > ?")

    def owns_claim(self, claim: JobClaim) -> bool:
        """Check whether an attempt still has an unexpired lease."""
        return self.conn.execute(
            f"SELECT 1 FROM processing_jobs WHERE {self._ACTIVE_CLAIM}",
            (*claim, utc_now()),
        ).fetchone() is not None

    def renew(self, claim: JobClaim, lease_expires_at: str) -> bool:
        """Extend only the original, still-live claim."""
        with immediate_transaction(self.conn):
            now = utc_now()
            return self.conn.execute(
                f"UPDATE processing_jobs SET lease_expires_at = ?, updated_at = ? "
                f"WHERE {self._ACTIVE_CLAIM}", (lease_expires_at, now, *claim, now),
            ).rowcount == 1

    def mark_completed(self, claim: JobClaim) -> bool:
        """Commit completion only for the live owner of this attempt."""
        with immediate_transaction(self.conn):
            now = utc_now()
            return self.conn.execute(
                f"""UPDATE processing_jobs SET status = 'completed', completed_at = ?,
                    updated_at = ?, worker_id = NULL, lease_expires_at = NULL
                    WHERE {self._ACTIVE_CLAIM}""", (now, now, *claim, now),
            ).rowcount == 1

    def mark_failed(
        self, claim: JobClaim, *, error: str, retry_at: str | None = None,
    ) -> dict[str, Any] | None:
        """Retry or terminally fail an active attempt."""
        with immediate_transaction(self.conn):
            now = utc_now()
            row = self.conn.execute(
                f"""UPDATE processing_jobs SET status = CASE
                        WHEN ? IS NOT NULL AND attempt_count < max_attempts THEN 'queued'
                        ELSE 'failed' END,
                    available_at = ?, worker_id = NULL, lease_expires_at = NULL,
                    last_error = ?, updated_at = ?
                    WHERE {self._ACTIVE_CLAIM} RETURNING *""",
                (retry_at, retry_at or now, error, now, *claim, now),
            ).fetchone()
            return _row_to_dict(row)


class DocumentRepository:
    """CRUD helpers for source and child documents."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def create_root(
        self,
        *,
        batch_id: str,
        file_path: str,
        original_filename: str | None,
        status: str = "pending",
        document_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        pipeline_template_id: str | None = None,
        pipeline_version_id: str | None = None,
    ) -> dict[str, Any]:
        return self._create(
            batch_id=batch_id,
            parent_document_id=None,
            file_path=file_path,
            original_filename=original_filename,
            status=status,
            document_id=document_id,
            metadata=metadata,
            pipeline_template_id=pipeline_template_id,
            pipeline_version_id=pipeline_version_id,
        )

    def create_child(
        self,
        *,
        batch_id: str,
        parent_document_id: str,
        file_path: str,
        original_filename: str | None = None,
        document_type: str | None = None,
        page_start: int | None = None,
        page_end: int | None = None,
        split_category: str | None = None,
        split_confidence: str | None = None,
        status: str = "pending",
        metadata: dict[str, Any] | None = None,
        pipeline_template_id: str | None = None,
        pipeline_version_id: str | None = None,
    ) -> dict[str, Any]:
        return self._create(
            batch_id=batch_id,
            parent_document_id=parent_document_id,
            file_path=file_path,
            original_filename=original_filename,
            document_type=document_type,
            page_start=page_start,
            page_end=page_end,
            split_category=split_category,
            split_confidence=split_confidence,
            status=status,
            metadata=metadata,
            pipeline_template_id=pipeline_template_id,
            pipeline_version_id=pipeline_version_id,
        )

    def _create(self, **kwargs: Any) -> dict[str, Any]:
        now = utc_now()
        document_id = kwargs.get("document_id") or _new_id()
        with transaction(self.conn):
            self.conn.execute(
                """
                INSERT INTO documents(
                    id, batch_id, parent_document_id, original_filename, document_type, status,
                    current_task_index, current_task_key, file_path, page_start, page_end,
                    split_category, split_confidence, pipeline_template_id,
                    pipeline_version_id, created_at, updated_at, metadata_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    document_id,
                    kwargs["batch_id"],
                    kwargs.get("parent_document_id"),
                    kwargs.get("original_filename"),
                    kwargs.get("document_type"),
                    kwargs.get("status", "pending"),
                    0,
                    None,
                    kwargs["file_path"],
                    kwargs.get("page_start"),
                    kwargs.get("page_end"),
                    kwargs.get("split_category"),
                    kwargs.get("split_confidence"),
                    kwargs.get("pipeline_template_id"),
                    kwargs.get("pipeline_version_id"),
                    now,
                    now,
                    json_dumps(kwargs.get("metadata")),
                ),
            )
        return self.get(document_id) or {}

    def add_file(
        self,
        *,
        document_id: str,
        file_type: str,
        file_path: str,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        file_id = _new_id()
        with transaction(self.conn):
            self.conn.execute(
                """
                INSERT INTO document_files(id, document_id, file_type, file_path, created_at, metadata_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (file_id, document_id, file_type, file_path, utc_now(), json_dumps(metadata)),
            )
        return dict(self.conn.execute("SELECT * FROM document_files WHERE id = ?", (file_id,)).fetchone())

    def find_file(self, *, document_id: str, file_type: str, file_path: str) -> dict[str, Any] | None:
        """Return an existing document file by document, role, and path."""
        return _row_to_dict(
            self.conn.execute(
                """
                SELECT * FROM document_files
                WHERE document_id = ? AND file_type = ? AND file_path = ?
                LIMIT 1
                """,
                (document_id, file_type, file_path),
            ).fetchone()
        )

    def list_files(self, document_id: str) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM document_files WHERE document_id = ? ORDER BY created_at",
            (document_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def files_for_task_run(self, document_id: str, file_type: str, task_run_id: str) -> list[dict[str, Any]]:
        """Read artifacts registered by this exact document task attempt."""
        rows = self.conn.execute(
            """SELECT * FROM document_files
               WHERE document_id = ? AND file_type = ? AND json_extract(metadata_json, '$.task_run_id') = ?""",
            (document_id, file_type, task_run_id),
        )
        return [dict(row) for row in rows]

    def list_all(self, *, limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        """Return all documents for legacy list/status compatibility views."""
        rows = self.conn.execute(
            "SELECT * FROM documents ORDER BY updated_at DESC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
        return [dict(row) for row in rows]

    def list_children(self, parent_document_id: str) -> list[dict[str, Any]]:
        """Return child documents for a split/source document."""
        rows = self.conn.execute(
            """
            SELECT * FROM documents
            WHERE parent_document_id = ?
            ORDER BY page_start, created_at
            """,
            (parent_document_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def get(self, document_id: str) -> dict[str, Any] | None:
        return _row_to_dict(self.conn.execute("SELECT * FROM documents WHERE id = ?", (document_id,)).fetchone())

    def list_by_batch(self, batch_id: str, *, progress_only: bool = False) -> list[dict[str, Any]]:
        """Omit paths and metadata when only computing workflow progress."""
        columns = "id, parent_document_id, status, current_task_key, current_task_index" if progress_only else "*"
        rows = self.conn.execute(
            f"SELECT {columns} FROM documents WHERE batch_id = ? ORDER BY created_at",
            (batch_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def update_status(self, document_id: str, status: str) -> None:
        with transaction(self.conn):
            self.conn.execute(
                "UPDATE documents SET status = ?, updated_at = ? WHERE id = ?",
                (status, utc_now(), document_id),
            )

    def claim_review_resume(self, document_id: str) -> bool:
        """Atomically move a reviewed document into the resuming state."""
        with transaction(self.conn):
            cursor = self.conn.execute(
                """
                UPDATE documents
                SET status = 'resuming', updated_at = ?
                WHERE id = ? AND status = 'review_completed'
                """,
                (utc_now(), document_id),
            )
        return cursor.rowcount == 1

    def delete_pending_child(self, document_id: str) -> bool:
        """Delete a newly created child that has not begun processing."""
        with transaction(self.conn):
            row = self.conn.execute(
                """
                SELECT 1 FROM documents
                WHERE id = ? AND parent_document_id IS NOT NULL AND status = 'queued'
                """,
                (document_id,),
            ).fetchone()
            if row is None:
                return False
            self.conn.execute("DELETE FROM document_files WHERE document_id = ?", (document_id,))
            cursor = self.conn.execute(
                "DELETE FROM documents WHERE id = ? AND status = 'queued'",
                (document_id,),
            )
        return cursor.rowcount == 1

    def update_current_task(self, document_id: str, task_index: int, task_key: str | None) -> None:
        with transaction(self.conn):
            self.conn.execute(
                """
                UPDATE documents
                SET current_task_index = ?, current_task_key = ?, updated_at = ?
                WHERE id = ?
                """,
                (task_index, task_key, utc_now(), document_id),
            )

    def update_split_classification(
        self, document_id: str, *, category: str | None, confidence: str | None,
        page_start: int, page_end: int,
    ) -> None:
        """Apply a validated split classification to an existing document."""
        with transaction(self.conn):
            self.conn.execute(
                """UPDATE documents SET document_type = ?, split_category = ?,
                   split_confidence = ?, page_start = ?, page_end = ?, updated_at = ?
                   WHERE id = ?""",
                (category, category, confidence, page_start, page_end,
                 utc_now(), document_id),
            )

    def update_metadata(self, document_id: str, metadata: dict[str, Any]) -> None:
        """Replace a document's metadata JSON."""
        with transaction(self.conn):
            self.conn.execute(
                "UPDATE documents SET metadata_json = ?, updated_at = ? WHERE id = ?",
                (json_dumps(metadata), utc_now(), document_id),
            )


class TaskRunRepository:
    """CRUD helpers for pipeline task runs."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def create_started(
        self,
        *,
        batch_id: str,
        document_id: str,
        task_key: str,
        task_index: int,
        module_name: str,
        class_name: str,
        input_data: dict[str, Any] | None = None,
        pipeline_version_id: str | None = None,
    ) -> dict[str, Any]:
        task_run_id = _new_id()
        with transaction(self.conn):
            self.conn.execute(
                """
                INSERT INTO task_runs(
                    id, batch_id, document_id, task_key, task_index, module_name, class_name,
                    status, started_at, input_json, pipeline_version_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'running', ?, ?, ?)
                """,
                (
                    task_run_id,
                    batch_id,
                    document_id,
                    task_key,
                    task_index,
                    module_name,
                    class_name,
                    utc_now(),
                    json_dumps(input_data),
                    pipeline_version_id,
                ),
            )
        return self.get(task_run_id) or {}

    def get(self, task_run_id: str) -> dict[str, Any] | None:
        return _row_to_dict(self.conn.execute("SELECT * FROM task_runs WHERE id = ?", (task_run_id,)).fetchone())

    def mark_completed(self, task_run_id: str, output_data: dict[str, Any] | None = None) -> None:
        with transaction(self.conn):
            self.conn.execute(
                "UPDATE task_runs SET status = 'completed', ended_at = ?, output_json = ? WHERE id = ?",
                (utc_now(), json_dumps(output_data), task_run_id),
            )

    def mark_failed(self, task_run_id: str, error: str, output_data: dict[str, Any] | None = None) -> None:
        with transaction(self.conn):
            self.conn.execute(
                """
                UPDATE task_runs
                SET status = 'failed', ended_at = ?, error = ?, output_json = ?
                WHERE id = ?
                """,
                (utc_now(), error, json_dumps(output_data), task_run_id),
            )

    def mark_paused(self, task_run_id: str, output_data: dict[str, Any] | None = None) -> None:
        """Mark a task run paused after app-level workflow pause."""
        with transaction(self.conn):
            self.conn.execute(
                "UPDATE task_runs SET status = 'paused', ended_at = ?, output_json = ? WHERE id = ?",
                (utc_now(), json_dumps(output_data), task_run_id),
            )

    def cancel_interrupted_runs(self, document_id: str, version_id: str, task_index: int) -> None:
        """Close old running attempts before retrying a recoverable task cursor."""
        self.conn.execute(
            """UPDATE task_runs SET status = 'cancelled', ended_at = ?
               WHERE document_id = ? AND pipeline_version_id = ? AND task_index = ? AND status = 'running'""",
            (utc_now(), document_id, version_id, task_index),
        )

    def latest_completed_at(self, document_id: str, version_id: str, task_index: int) -> dict[str, Any] | None:
        """Read the most recently committed result at an exact pinned position."""
        return _row_to_dict(self.conn.execute(
            """SELECT * FROM task_runs
               WHERE document_id = ? AND pipeline_version_id = ? AND task_index = ? AND status = 'completed'
               ORDER BY ended_at DESC, rowid DESC LIMIT 1""",
            (document_id, version_id, task_index),
        ).fetchone())

    def latest_at(self, document_id: str, version_id: str, task_index: int) -> dict[str, Any] | None:
        """Read the latest started attempt at the exact pinned position."""
        return _row_to_dict(self.conn.execute(
            """SELECT * FROM task_runs
               WHERE document_id = ? AND pipeline_version_id = ? AND task_index = ?
               ORDER BY started_at DESC, rowid DESC LIMIT 1""",
            (document_id, version_id, task_index),
        ).fetchone())

    def list_by_document(self, document_id: str) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM task_runs WHERE document_id = ? ORDER BY task_index, started_at",
            (document_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def list_after_review(
        self, document_id: str, review_item_id: str, started_at: str,
    ) -> list[dict[str, Any]]:
        """Use insertion order after the gate, falling back to claim time for unlinked reviews."""
        rows = self.conn.execute(
            """
            SELECT run.* FROM task_runs AS run
            JOIN review_items AS review ON review.id = ? AND review.document_id = run.document_id
            LEFT JOIN task_runs AS gate ON gate.id = review.created_by_task_run_id
            WHERE run.document_id = ?
              AND (run.rowid > gate.rowid OR (gate.rowid IS NULL AND run.started_at >= ?))
            """,
            (review_item_id, document_id, started_at),
        ).fetchall()
        return [dict(row) for row in rows]

    def list_by_documents(
        self, document_ids: list[str], *, progress_only: bool = False,
    ) -> dict[str, list[dict[str, Any]]]:
        """Load task runs for a batch of documents in bounded SQL queries."""
        columns = "document_id, task_key, task_index, status" if progress_only else "*"
        grouped: dict[str, list[dict[str, Any]]] = {document_id: [] for document_id in document_ids}
        for start in range(0, len(document_ids), 500):
            chunk = document_ids[start:start + 500]
            placeholders = ", ".join("?" for _ in chunk)
            rows = self.conn.execute(
                f"SELECT {columns} FROM task_runs WHERE document_id IN ({placeholders}) "
                "ORDER BY document_id, task_index, started_at, rowid",
                chunk,
            ).fetchall()
            for row in rows:
                grouped[str(row["document_id"])].append(dict(row))
        return grouped

    def has_completed_at_or_after(
        self,
        document_id: str,
        task_index: int,
        *,
        pipeline_version_id: str | None = None,
    ) -> bool:
        """Return True when a downstream task has already completed."""
        sql = """
            SELECT 1 FROM task_runs
            WHERE document_id = ? AND task_index >= ? AND status = 'completed'
        """
        params: list[Any] = [document_id, task_index]
        if pipeline_version_id is not None:
            sql += " AND pipeline_version_id = ?"
            params.append(pipeline_version_id)
        sql += " LIMIT 1"
        row = self.conn.execute(sql, params).fetchone()
        return row is not None


class ExtractionRepository:
    """Persistence helpers for extraction results and normalized fields."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def save_result(
        self,
        *,
        document_id: str,
        provider: str,
        data: Any,
        task_run_id: str | None = None,
        provider_job_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        result_id = _new_id()
        with transaction(self.conn):
            self.conn.execute(
                """
                INSERT INTO extraction_results(
                    id, document_id, task_run_id, provider, provider_job_id,
                    data_json, metadata_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result_id,
                    document_id,
                    task_run_id,
                    provider,
                    provider_job_id,
                    json_dumps(data),
                    json_dumps(metadata),
                    utc_now(),
                ),
            )
        return self.get_result(result_id) or {}

    def get_result(self, result_id: str) -> dict[str, Any] | None:
        return _row_to_dict(self.conn.execute("SELECT * FROM extraction_results WHERE id = ?", (result_id,)).fetchone())

    def save_fields(self, *, document_id: str, extraction_result_id: str | None, fields: list[dict[str, Any]]) -> None:
        now = utc_now()
        with transaction(self.conn):
            for field in fields:
                value = field.get("extracted_value", field.get("value"))
                final_value = field.get("final_value", value)
                self.conn.execute(
                    """
                    INSERT INTO extracted_fields(
                        id, document_id, extraction_result_id, field_key, field_alias,
                        extracted_value_json, corrected_value_json, final_value_json,
                        confidence, confidence_label, requires_review, review_status,
                        source_json, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        _new_id(),
                        document_id,
                        extraction_result_id,
                        field["field_key"],
                        field.get("field_alias"),
                        json_value_dumps(value),
                        json_value_dumps(field.get("corrected_value")) if "corrected_value" in field else None,
                        json_value_dumps(final_value),
                        field.get("confidence"),
                        field.get("confidence_label"),
                        1 if field.get("requires_review") else 0,
                        field.get("review_status", "not_required"),
                        json_dumps(field.get("source")),
                        now,
                        now,
                    ),
                )

    def get_latest_result(self, document_id: str) -> dict[str, Any] | None:
        return _row_to_dict(
            self.conn.execute(
                """
                SELECT * FROM extraction_results
                WHERE document_id = ?
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (document_id,),
            ).fetchone()
        )

    def get_fields(self, document_id: str) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM extracted_fields WHERE document_id = ? ORDER BY created_at",
            (document_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def apply_corrections(
        self, document_id: str, corrections: dict[str, Any], *, create_missing: bool = False,
    ) -> None:
        """Persist corrections, optionally materializing validated missing form fields."""
        now = utc_now()
        with transaction(self.conn):
            for field_key, corrected_value in corrections.items():
                cursor = self.conn.execute(
                    """
                    UPDATE extracted_fields
                    SET corrected_value_json = ?, final_value_json = ?,
                        review_status = 'corrected', updated_at = ?
                    WHERE document_id = ? AND field_key = ?
                    """,
                    (json_value_dumps(corrected_value), json_value_dumps(corrected_value), now, document_id, field_key),
                )
                if create_missing and cursor.rowcount == 0:
                    latest = self.get_latest_result(document_id)
                    self.conn.execute(
                        """
                        INSERT INTO extracted_fields(
                            id, document_id, extraction_result_id, field_key,
                            extracted_value_json, corrected_value_json, final_value_json,
                            requires_review, review_status, source_json, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, 'null', ?, ?, 1, 'corrected', ?, ?, ?)
                        """,
                        (_new_id(), document_id, latest["id"] if latest else None, field_key,
                         json_value_dumps(corrected_value), json_value_dumps(corrected_value),
                         json_dumps({"review_added": True}), now, now),
                    )

    def set_review_requirements(self, document_id: str, required_field_keys: list[str]) -> None:
        """Mark which extracted fields require human review for the current gate run."""
        now = utc_now()
        required = set(required_field_keys)
        with transaction(self.conn):
            rows = self.conn.execute(
                "SELECT field_key FROM extracted_fields WHERE document_id = ?",
                (document_id,),
            ).fetchall()
            for row in rows:
                field_key = str(row["field_key"])
                requires_review = field_key in required
                self.conn.execute(
                    """
                    UPDATE extracted_fields
                    SET requires_review = ?, review_status = ?, updated_at = ?
                    WHERE document_id = ? AND field_key = ?
                    """,
                    (
                        1 if requires_review else 0,
                        "required" if requires_review else "not_required",
                        now,
                        document_id,
                        field_key,
                    ),
                )


class LookupKey(NamedTuple):
    """Identify one configured lookup in a pinned document pipeline."""

    document_id: str
    pipeline_version_id: str
    task_key: str


class LookupDecisionRepository:
    """Store immutable revisions and read their latest projection."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def current(self, key: LookupKey) -> dict[str, Any] | None:
        return _row_to_dict(self.conn.execute(
            """SELECT * FROM lookup_decisions
               WHERE document_id=? AND pipeline_version_id=? AND task_key=?
               ORDER BY revision DESC LIMIT 1""", key,
        ).fetchone())

    def get(self, key: LookupKey, decision_id: str) -> dict[str, Any] | None:
        """Read one historical revision within its exact lookup scope."""
        return _row_to_dict(self.conn.execute(
            """SELECT * FROM lookup_decisions
               WHERE document_id=? AND pipeline_version_id=? AND task_key=? AND id=?""",
            (*key, decision_id),
        ).fetchone())

    def has_for_extraction(self, document_id: str, version_id: str, extraction_id: str) -> bool:
        return self.conn.execute(
            """SELECT 1 FROM lookup_decisions
               WHERE document_id=? AND pipeline_version_id=? AND extraction_result_id=? LIMIT 1""",
            (document_id, version_id, extraction_id),
        ).fetchone() is not None

    def append(
        self, key: LookupKey, *, extraction_result_id: str, revision: int,
        supersedes_id: str | None, state: str, evaluation_json: str,
        selected_record_number: int | None, actor: str | None, reason: str | None,
    ) -> dict[str, Any]:
        """Insert one revision inside the service's transaction."""
        row = self.conn.execute(
            """INSERT INTO lookup_decisions (
                id, document_id, pipeline_version_id, task_key, extraction_result_id, revision,
                supersedes_id, state, evaluation_json, selected_record_number, actor, reason, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING *""",
            (_new_id(), *key, extraction_result_id, revision, supersedes_id, state,
             evaluation_json, selected_record_number, actor, reason, utc_now()),
        ).fetchone()
        return dict(row)

    def current_for_document(
        self, document_id: str, pipeline_version_id: str, extraction_result_id: str,
    ) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            """SELECT decision.* FROM lookup_decisions decision
               JOIN (
                   SELECT task_key, MAX(revision) AS revision FROM lookup_decisions
                   WHERE document_id=? AND pipeline_version_id=? AND extraction_result_id=?
                   GROUP BY task_key
               ) latest USING (task_key, revision)
               WHERE decision.document_id=? AND decision.pipeline_version_id=?
                 AND decision.extraction_result_id=?
               ORDER BY decision.task_key""",
            (document_id, pipeline_version_id, extraction_result_id, document_id, pipeline_version_id, extraction_result_id),
        )
        return [dict(row) for row in rows]


class ReviewRepository:
    """Persistence helpers for review queue items and locks."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def create_review_item(
        self,
        *,
        batch_id: str,
        document_id: str,
        queue_name: str,
        reason: str,
        scope: str,
        status: str = "pending",
        created_by_task_run_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        review_schema_version_id: str | None = None,
        review_kind: str = "extraction",
    ) -> dict[str, Any]:
        item_id = _new_id()
        now = utc_now()
        with transaction(self.conn):
            self.conn.execute(
                """
                INSERT INTO review_items(
                    id, batch_id, document_id, queue_name, status, reason, scope,
                    created_by_task_run_id, created_at, updated_at, metadata_json,
                    review_schema_version_id, review_kind
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item_id,
                    batch_id,
                    document_id,
                    queue_name,
                    status,
                    reason,
                    scope,
                    created_by_task_run_id,
                    now,
                    now,
                    json_dumps(metadata),
                    review_schema_version_id, review_kind,
                ),
            )
        return self.get(item_id) or {}

    def get(self, review_item_id: str) -> dict[str, Any] | None:
        return _row_to_dict(self.conn.execute("SELECT * FROM review_items WHERE id = ?", (review_item_id,)).fetchone())

    def list_queue(self, *, status: str | None = None, queue_name: str | None = None) -> list[dict[str, Any]]:
        sql = "SELECT * FROM review_items WHERE 1=1"
        params: list[Any] = []
        if status:
            sql += " AND status = ?"
            params.append(status)
        if queue_name:
            sql += " AND queue_name = ?"
            params.append(queue_name)
        sql += " ORDER BY created_at"
        return [dict(row) for row in self.conn.execute(sql, params).fetchall()]

    def list_queue_page(
        self,
        *,
        limit: int,
        offset: int,
        status: str | None = None,
        queue_name: str | None = None,
        low_confidence: bool = False,
        search: str | None = None,
        ownership: str | None = None,
        operator: str = "",
        pipeline_id: str | None = None,
        sort_by: str = "created_at",
        sort_dir: str = "desc",
    ) -> list[dict[str, Any]]:
        """Return one filtered, sorted review-queue page."""
        where_sql, params = self._queue_page_filters(
            status=status,
            queue_name=queue_name,
            low_confidence=low_confidence,
            search=search,
            ownership=ownership,
            operator=operator,
            pipeline_id=pipeline_id,
        )
        sort_columns = {
            "document": "COALESCE(documents.original_filename, documents.file_path) COLLATE NOCASE",
            "type": "COALESCE(documents.document_type, documents.split_category, '') COLLATE NOCASE",
            "fields": "(SELECT COUNT(*) FROM extracted_fields ef WHERE ef.document_id = review_items.document_id AND ef.requires_review = 1)",
            "confidence": "(SELECT MIN(ef.confidence) FROM extracted_fields ef WHERE ef.document_id = review_items.document_id AND ef.requires_review = 1)",
            "queue": "review_items.queue_name COLLATE NOCASE",
            "status": "review_items.status COLLATE NOCASE",
            "created_at": "review_items.created_at",
            "pipeline": "COALESCE((SELECT name FROM pipeline_templates WHERE id = documents.pipeline_template_id), '') COLLATE NOCASE",
            "completed_at": "review_items.completed_at",
        }
        order_column = sort_columns.get(sort_by, sort_columns["created_at"])
        order_direction = "ASC" if sort_dir.lower() == "asc" else "DESC"
        rows = self.conn.execute(
            f"""
            SELECT review_items.*,
                (SELECT name FROM pipeline_templates WHERE id = documents.pipeline_template_id) AS pipeline_name
            FROM review_items
            JOIN documents ON documents.id = review_items.document_id
            {where_sql}
            ORDER BY {order_column} {order_direction}, review_items.id {order_direction}
            LIMIT ? OFFSET ?
            """,
            [*params, limit, offset],
        ).fetchall()
        return [dict(row) for row in rows]

    def count_queue_page(
        self,
        *,
        status: str | None = None,
        queue_name: str | None = None,
        low_confidence: bool = False,
        search: str | None = None,
        ownership: str | None = None,
        operator: str = "",
        pipeline_id: str | None = None,
    ) -> int:
        """Count review items matching the paginated queue filters."""
        where_sql, params = self._queue_page_filters(
            status=status,
            queue_name=queue_name,
            low_confidence=low_confidence,
            search=search,
            ownership=ownership,
            operator=operator,
            pipeline_id=pipeline_id,
        )
        row = self.conn.execute(
            f"""
            SELECT COUNT(*) AS count
            FROM review_items
            JOIN documents ON documents.id = review_items.document_id
            {where_sql}
            """,
            params,
        ).fetchone()
        return int(row["count"] if row else 0)

    def queue_pipelines(self) -> list[dict[str, Any]]:
        """Return pipeline choices represented in review history or active work."""
        return [dict(row) for row in self.conn.execute(
            """SELECT DISTINCT p.id, p.name FROM pipeline_templates p
            JOIN documents d ON d.pipeline_template_id = p.id
            JOIN review_items r ON r.document_id = d.id ORDER BY p.name COLLATE NOCASE"""
        )]

    @staticmethod
    def _queue_page_filters(
        *,
        status: str | None,
        queue_name: str | None,
        low_confidence: bool,
        search: str | None,
        ownership: str | None = None,
        operator: str = "",
        pipeline_id: str | None = None,
    ) -> tuple[str, list[Any]]:
        clauses = ["1=1"]
        params: list[Any] = []
        if ownership:
            clauses.append("review_items.status IN ('pending', 'in_review')")
            active_lock = "EXISTS (SELECT 1 FROM review_locks l WHERE l.review_item_id = review_items.id AND l.expires_at > ?)"
            if ownership == "unclaimed":
                clauses.append("NOT " + active_lock)
                params.append(utc_now())
            elif ownership in {"mine", "others"}:
                comparison = "=" if ownership == "mine" else "!="
                clauses.append(f"EXISTS (SELECT 1 FROM review_locks l WHERE l.review_item_id = review_items.id AND l.expires_at > ? AND l.locked_by {comparison} ?)")
                params.extend([utc_now(), operator])
        if pipeline_id:
            clauses.append("documents.pipeline_template_id = ?")
            params.append(pipeline_id)
        if status:
            clauses.append("review_items.status = ?")
            params.append(status)
        if queue_name:
            clauses.append("review_items.queue_name = ?")
            params.append(queue_name)
        if low_confidence:
            clauses.append(
                """(
                    LOWER(review_items.reason) LIKE '%confidence%'
                    OR COALESCE(json_array_length(json_extract(review_items.metadata_json, '$.low_confidence_fields')), 0) > 0
                    OR EXISTS (
                        SELECT 1 FROM extracted_fields ef
                        WHERE ef.document_id = review_items.document_id AND ef.requires_review = 1
                    )
                )"""
            )
            clauses.append("review_items.status != 'completed'")
        if search:
            pattern = f"%{search.strip().lower()}%"
            clauses.append(
                """(
                    LOWER(COALESCE(documents.original_filename, documents.file_path, '')) LIKE ?
                    OR LOWER(COALESCE(documents.document_type, documents.split_category, '')) LIKE ?
                    OR LOWER(COALESCE(review_items.reason, '')) LIKE ?
                    OR LOWER(COALESCE(review_items.queue_name, '')) LIKE ?
                    OR EXISTS (
                        SELECT 1 FROM extracted_fields ef
                        WHERE ef.document_id = review_items.document_id
                          AND LOWER(COALESCE(ef.field_alias, ef.field_key, '')) LIKE ?
                    )
                )"""
            )
            params.extend([pattern] * 5)
        return f"WHERE {' AND '.join(clauses)}", params

    def find_open_for_document(
        self,
        document_id: str,
        *,
        created_by_task_run_id: str | None = None,
        review_kind: str | None = None,
    ) -> dict[str, Any] | None:
        """Find a non-completed review item for a document and optional task run."""
        sql = """
            SELECT * FROM review_items
            WHERE document_id = ? AND status IN ('pending', 'in_review')
        """
        params: list[Any] = [document_id]
        if review_kind:
            sql += " AND review_kind = ?"
            params.append(review_kind)
        if created_by_task_run_id:
            sql += " AND created_by_task_run_id = ?"
            params.append(created_by_task_run_id)
        sql += " ORDER BY created_at DESC LIMIT 1"
        return _row_to_dict(self.conn.execute(sql, params).fetchone())

    def find_latest_for_document(self, document_id: str, *, review_kind: str | None = None) -> dict[str, Any] | None:
        """Return the most recently created review item for a document."""
        return _row_to_dict(
            self.conn.execute(
                """
                SELECT * FROM review_items
                WHERE document_id = ? AND (? IS NULL OR review_kind = ?)
                ORDER BY created_at DESC, rowid DESC
                LIMIT 1
                """,
                (document_id, review_kind, review_kind),
            ).fetchone()
        )

    def update_metadata(self, review_item_id: str, metadata: dict[str, Any]) -> None:
        """Replace review item metadata JSON."""
        with transaction(self.conn):
            self.conn.execute(
                "UPDATE review_items SET metadata_json = ?, updated_at = ? WHERE id = ?",
                (json_dumps(metadata), utc_now(), review_item_id),
            )

    def claim(self, review_item_id: str, locked_by: str, *, timeout_minutes: int = 60) -> dict[str, Any]:
        """Atomically acquire, renew, or take over an expired review lock."""
        now_dt = datetime.now(timezone.utc)
        expires_at = (now_dt + timedelta(minutes=timeout_minutes)).isoformat()
        now = now_dt.isoformat()
        with transaction(self.conn):
            cursor = self.conn.execute(
                """
                INSERT INTO review_locks(id, review_item_id, locked_by, locked_at, expires_at)
                SELECT ?, ?, ?, ?, ?
                FROM review_items
                WHERE id = ? AND status IN ('pending', 'in_review')
                ON CONFLICT(review_item_id) DO UPDATE SET
                    id = CASE WHEN review_locks.locked_by = excluded.locked_by
                                  AND review_locks.expires_at > excluded.locked_at
                              THEN review_locks.id ELSE excluded.id END,
                    locked_by = excluded.locked_by,
                    locked_at = CASE WHEN review_locks.locked_by = excluded.locked_by
                                         AND review_locks.expires_at > excluded.locked_at
                                     THEN review_locks.locked_at ELSE excluded.locked_at END,
                    expires_at = excluded.expires_at
                WHERE review_locks.locked_by = excluded.locked_by
                   OR review_locks.expires_at <= excluded.locked_at
                """,
                (_new_id(), review_item_id, locked_by, now, expires_at, review_item_id),
            )
            if cursor.rowcount != 1:
                item = self.conn.execute(
                    "SELECT status FROM review_items WHERE id = ?",
                    (review_item_id,),
                ).fetchone()
                if item is None or item["status"] not in {"pending", "in_review"}:
                    raise ReviewLockConflictError("Review item is no longer available for review.")
                raise ReviewLockConflictError(
                    "Review item is locked by another operator."
                )
            self.conn.execute(
                """
                UPDATE review_items
                SET status = 'in_review', assigned_to = ?, updated_at = ?
                WHERE id = ? AND (status <> 'in_review' OR assigned_to IS NOT ?)
                """,
                (locked_by, now, review_item_id, locked_by),
            )
        return self.get(review_item_id) or {}

    def release(self, review_item_id: str) -> None:
        with transaction(self.conn):
            self.conn.execute("DELETE FROM review_locks WHERE review_item_id = ?", (review_item_id,))
            self.conn.execute(
                """
                UPDATE review_items
                SET status = 'pending', assigned_to = NULL, updated_at = ?
                WHERE id = ? AND status IN ('pending', 'in_review')
                """,
                (utc_now(), review_item_id),
            )

    def delete_lock(self, review_item_id: str) -> None:
        """Delete a review lock without changing review item status."""
        with transaction(self.conn):
            self.conn.execute("DELETE FROM review_locks WHERE review_item_id = ?", (review_item_id,))

    def complete(self, review_item_id: str, assigned_to: str | None = None) -> None:
        now = utc_now()
        with transaction(self.conn):
            self.conn.execute("DELETE FROM review_locks WHERE review_item_id = ?", (review_item_id,))
            self.conn.execute(
                """
                UPDATE review_items
                SET status = 'completed', assigned_to = COALESCE(?, assigned_to),
                    completed_at = ?, updated_at = ?
                WHERE id = ?
                """,
                (assigned_to, now, now, review_item_id),
            )

    def get_lock(self, review_item_id: str) -> dict[str, Any] | None:
        return _row_to_dict(self.conn.execute("SELECT * FROM review_locks WHERE review_item_id = ?", (review_item_id,)).fetchone())


class AuditRepository:
    """Append-only audit event storage."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def append(
        self,
        *,
        event_type: str,
        event: dict[str, Any],
        batch_id: str | None = None,
        document_id: str | None = None,
        review_item_id: str | None = None,
        user: str | None = None,
    ) -> dict[str, Any]:
        with transaction(self.conn):
            return self.append_uncommitted(
                event_type=event_type,
                event=event,
                batch_id=batch_id,
                document_id=document_id,
                review_item_id=review_item_id,
                user=user,
            )

    def append_uncommitted(
        self,
        *,
        event_type: str,
        event: dict[str, Any],
        batch_id: str | None = None,
        document_id: str | None = None,
        review_item_id: str | None = None,
        user: str | None = None,
    ) -> dict[str, Any]:
        """Append without committing so a caller can include it in its transaction."""
        event_id = _new_id()
        self.conn.execute(
            """
            INSERT INTO audit_events(
                id, batch_id, document_id, review_item_id, user, event_type,
                event_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event_id,
                batch_id,
                document_id,
                review_item_id,
                user,
                event_type,
                json_dumps(event),
                utc_now(),
            ),
        )
        return dict(self.conn.execute("SELECT * FROM audit_events WHERE id = ?", (event_id,)).fetchone())

    def list_for_document(self, document_id: str) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM audit_events WHERE document_id = ? ORDER BY created_at",
            (document_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def list_status_changes_by_documents(
        self, document_ids: list[str]
    ) -> dict[str, list[dict[str, Any]]]:
        """Load status history for multiple documents in bounded SQL queries."""
        grouped: dict[str, list[dict[str, Any]]] = {document_id: [] for document_id in document_ids}
        for start in range(0, len(document_ids), 500):
            chunk = document_ids[start:start + 500]
            placeholders = ", ".join("?" for _ in chunk)
            rows = self.conn.execute(
                f"SELECT * FROM audit_events WHERE document_id IN ({placeholders}) "
                "AND event_type = 'document.status_changed' "
                "ORDER BY document_id, created_at, rowid",
                chunk,
            ).fetchall()
            for row in rows:
                grouped[str(row["document_id"])].append(dict(row))
        return grouped

    def list_admin_events(
        self,
        *,
        event_type: str | None = None,
        user: str | None = None,
        created_from: str | None = None,
        created_to: str | None = None,
        limit: int = 100,
        offset: int = 0,
        sort_by: str = "created_at",
        sort_dir: str = "desc",
    ) -> list[dict[str, Any]]:
        sql, params = self._admin_event_query(
            event_type=event_type,
            user=user,
            created_from=created_from,
            created_to=created_to,
        )
        sort_columns = {
            "created_at": "created_at",
            "user": "user",
            "event_type": "event_type",
        }
        order_column = sort_columns.get(sort_by, "created_at")
        order_direction = "ASC" if sort_dir.lower() == "asc" else "DESC"
        sql += f" ORDER BY {order_column} {order_direction}, id {order_direction} LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        rows = self.conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]

    def count_admin_events(
        self,
        *,
        event_type: str | None = None,
        user: str | None = None,
        created_from: str | None = None,
        created_to: str | None = None,
    ) -> int:
        """Return the number of admin-scoped audit events matching filters."""
        sql, params = self._admin_event_query(
            event_type=event_type,
            user=user,
            created_from=created_from,
            created_to=created_to,
            select_clause="SELECT COUNT(*) AS count",
        )
        row = self.conn.execute(sql, params).fetchone()
        return int(row["count"] if row else 0)

    @staticmethod
    def _admin_event_query(
        *,
        event_type: str | None = None,
        user: str | None = None,
        created_from: str | None = None,
        created_to: str | None = None,
        select_clause: str = "SELECT *",
    ) -> tuple[str, list[Any]]:
        """Build an admin-audit query over immutable audit events."""
        sql = f"{select_clause} FROM audit_events WHERE (event_type LIKE 'admin_%' OR event_type LIKE 'watch_binding.%')"
        params: list[Any] = []
        if event_type:
            sql += " AND event_type = ?"
            params.append(event_type)
        if user:
            sql += " AND user = ?"
            params.append(user)
        if created_from:
            sql += " AND created_at >= ?"
            params.append(created_from)
        if created_to:
            sql += " AND created_at <= ?"
            params.append(created_to)
        return sql, params


class AppSettingsRepository:
    """Key-value JSON settings storage."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def set(self, key: str, value: Any) -> None:
        with transaction(self.conn):
            self.conn.execute(
                """
                INSERT INTO app_settings(key, value_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value_json = excluded.value_json,
                    updated_at = excluded.updated_at
                """,
                (key, json_dumps(value), utc_now()),
            )

    def get(self, key: str, default: Any = None) -> Any:
        row = self.conn.execute("SELECT value_json FROM app_settings WHERE key = ?", (key,)).fetchone()
        if row is None:
            return default
        return json_loads(row["value_json"], default)


class ConfigVersionRepository:
    """Draft and published configuration version storage."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def create_draft(
        self,
        *,
        config_type: str,
        name: str,
        content_text: str,
        created_by: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self._create(
            config_type=config_type,
            name=name,
            status="draft",
            content_text=content_text,
            created_by=created_by,
            metadata=metadata,
        )

    def _create(self, **kwargs: Any) -> dict[str, Any]:
        version_id = _new_id()
        content_hash = hashlib.sha256(kwargs["content_text"].encode("utf-8")).hexdigest()
        with transaction(self.conn):
            self.conn.execute(
                """
                INSERT INTO config_versions(
                    id, config_type, name, status, content_text, content_hash,
                    created_by, created_at, metadata_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    version_id,
                    kwargs["config_type"],
                    kwargs["name"],
                    kwargs["status"],
                    kwargs["content_text"],
                    content_hash,
                    kwargs.get("created_by"),
                    utc_now(),
                    json_dumps(kwargs.get("metadata")),
                ),
            )
        return dict(self.conn.execute("SELECT * FROM config_versions WHERE id = ?", (version_id,)).fetchone())

    def get_active(self, config_type: str, name: str) -> dict[str, Any] | None:
        return self._get_by_status(config_type, name, "published")

    def get_draft(self, config_type: str, name: str) -> dict[str, Any] | None:
        return self._get_by_status(config_type, name, "draft")

    def _get_by_status(self, config_type: str, name: str, status: str) -> dict[str, Any] | None:
        return _row_to_dict(
            self.conn.execute(
                """
                SELECT * FROM config_versions
                WHERE config_type = ? AND name = ? AND status = ?
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (config_type, name, status),
            ).fetchone()
        )

    def publish(self, version_id: str) -> dict[str, Any] | None:
        now = utc_now()
        row = self.conn.execute("SELECT * FROM config_versions WHERE id = ?", (version_id,)).fetchone()
        if row is None:
            return None
        with transaction(self.conn):
            self.conn.execute(
                """
                UPDATE config_versions
                SET status = 'archived'
                WHERE config_type = ? AND name = ? AND status = 'published'
                """,
                (row["config_type"], row["name"]),
            )
            self.conn.execute(
                "UPDATE config_versions SET status = 'published', published_at = ? WHERE id = ?",
                (now, version_id),
            )
        return _row_to_dict(self.conn.execute("SELECT * FROM config_versions WHERE id = ?", (version_id,)).fetchone())

    def list_versions(self, config_type: str | None = None, name: str | None = None) -> list[dict[str, Any]]:
        sql = "SELECT * FROM config_versions WHERE 1=1"
        params: list[Any] = []
        if config_type:
            sql += " AND config_type = ?"
            params.append(config_type)
        if name:
            sql += " AND name = ?"
            params.append(name)
        sql += " ORDER BY created_at DESC"
        return [dict(row) for row in self.conn.execute(sql, params).fetchall()]

    def status_counts(self) -> dict[str, int]:
        """Count version states without loading stored configuration bodies."""
        row = self.conn.execute(
            """
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN status = 'draft' THEN 1 ELSE 0 END) AS drafts,
                   SUM(CASE WHEN status = 'published' THEN 1 ELSE 0 END) AS published
            FROM config_versions
            """
        ).fetchone()
        return {
            "total": int(row["total"] or 0),
            "drafts": int(row["drafts"] or 0),
            "published": int(row["published"] or 0),
        }


class _VersionedDefinitionRepository:
    """Shared read helpers for immutable definition version tables."""

    table: str
    owner_column: str

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def get(self, version_id: str) -> dict[str, Any] | None:
        return _row_to_dict(
            self.conn.execute(
                f"SELECT * FROM {self.table} WHERE id = ?", (version_id,)
            ).fetchone()
        )

    def list_for_owner(self, owner_id: str) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            f"SELECT * FROM {self.table} WHERE {self.owner_column} = ? "
            "ORDER BY version_number DESC",
            (owner_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def next_version_number(self, owner_id: str) -> int:
        row = self.conn.execute(
            f"SELECT COALESCE(MAX(version_number), 0) + 1 FROM {self.table} "
            f"WHERE {self.owner_column} = ?",
            (owner_id,),
        ).fetchone()
        return int(row[0])


class ReviewSchemaTemplateRepository:
    """Persistence primitives for named review schema templates."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def create(
        self,
        *,
        schema_key: str,
        name: str,
        description: str,
        status: str,
        user: str | None,
        template_id: str | None = None,
    ) -> dict[str, Any]:
        template_id = template_id or _new_id()
        now = utc_now()
        self.conn.execute(
            """
            INSERT INTO review_schema_templates(
                id, schema_key, name, description, status, created_by, created_at,
                updated_by, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (template_id, schema_key, name, description, status, user, now, user, now),
        )
        return self.get(template_id) or {}

    def get(self, template_id: str) -> dict[str, Any] | None:
        return _row_to_dict(
            self.conn.execute(
                "SELECT * FROM review_schema_templates WHERE id = ?", (template_id,)
            ).fetchone()
        )

    def get_by_key(self, schema_key: str) -> dict[str, Any] | None:
        return _row_to_dict(
            self.conn.execute(
                "SELECT * FROM review_schema_templates WHERE schema_key = ?",
                (schema_key,),
            ).fetchone()
        )

    def list(self, *, include_archived: bool = False) -> list[dict[str, Any]]:
        where = "" if include_archived else " WHERE status <> 'archived'"
        rows = self.conn.execute(
            f"SELECT * FROM review_schema_templates{where} ORDER BY name, schema_key"
        ).fetchall()
        return [dict(row) for row in rows]

    def update(
        self,
        template_id: str,
        *,
        schema_key: str,
        name: str,
        description: str,
        status: str,
        user: str | None,
        archived_at: str | None,
    ) -> dict[str, Any]:
        self.conn.execute(
            """
            UPDATE review_schema_templates
            SET schema_key = ?, name = ?, description = ?, status = ?,
                updated_by = ?, updated_at = ?, archived_at = ?
            WHERE id = ?
            """,
            (
                schema_key,
                name,
                description,
                status,
                user,
                utc_now(),
                archived_at,
                template_id,
            ),
        )
        return self.get(template_id) or {}


class ReviewSchemaDraftRepository:
    """Persistence primitives for the single draft of each schema template."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def get(self, template_id: str) -> dict[str, Any] | None:
        return _row_to_dict(
            self.conn.execute(
                "SELECT * FROM review_schema_drafts WHERE schema_template_id = ?",
                (template_id,),
            ).fetchone()
        )

    def create(
        self,
        *,
        template_id: str,
        schema_json: str,
        content_hash: str,
        user: str | None,
        base_version_id: str | None = None,
    ) -> dict[str, Any]:
        self.conn.execute(
            """
            INSERT INTO review_schema_drafts(
                schema_template_id, revision, base_version_id, schema_json,
                content_hash, updated_by, updated_at
            ) VALUES (?, 1, ?, ?, ?, ?, ?)
            """,
            (template_id, base_version_id, schema_json, content_hash, user, utc_now()),
        )
        return self.get(template_id) or {}

    def update_if_revision(
        self,
        *,
        template_id: str,
        expected_revision: int,
        schema_json: str,
        content_hash: str,
        user: str | None,
    ) -> dict[str, Any] | None:
        cursor = self.conn.execute(
            """
            UPDATE review_schema_drafts
            SET revision = revision + 1, schema_json = ?, content_hash = ?,
                updated_by = ?, updated_at = ?
            WHERE schema_template_id = ? AND revision = ?
            """,
            (
                schema_json,
                content_hash,
                user,
                utc_now(),
                template_id,
                expected_revision,
            ),
        )
        return self.get(template_id) if cursor.rowcount == 1 else None

    def reset_to_version(
        self,
        *,
        template_id: str,
        version_id: str,
        schema_json: str,
        content_hash: str,
        user: str | None,
    ) -> dict[str, Any]:
        self.conn.execute(
            """
            UPDATE review_schema_drafts
            SET revision = revision + 1, base_version_id = ?, schema_json = ?,
                content_hash = ?, updated_by = ?, updated_at = ?
            WHERE schema_template_id = ?
            """,
            (version_id, schema_json, content_hash, user, utc_now(), template_id),
        )
        return self.get(template_id) or {}


class ReviewSchemaVersionRepository(_VersionedDefinitionRepository):
    """Read and insert primitives for immutable review schema versions."""

    table = "review_schema_versions"
    owner_column = "schema_template_id"

    def create(
        self,
        *,
        template_id: str,
        version_number: int,
        format_version: int,
        schema_json: str,
        content_hash: str,
        validation_summary_json: str,
        user: str | None,
        version_id: str | None = None,
    ) -> dict[str, Any]:
        version_id = version_id or _new_id()
        self.conn.execute(
            """
            INSERT INTO review_schema_versions(
                id, schema_template_id, version_number, format_version, schema_json,
                content_hash, validation_summary_json, published_by, published_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                version_id,
                template_id,
                version_number,
                format_version,
                schema_json,
                content_hash,
                validation_summary_json,
                user,
                utc_now(),
            ),
        )
        return self.get(version_id) or {}


class PipelineTemplateRepository:
    """Persistence primitives for named pipeline templates."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def create(
        self,
        *,
        template_key: str,
        name: str,
        description: str,
        document_type: str | None,
        operator_instructions: str,
        status: str,
        operator_selectable: bool,
        user: str | None,
        template_id: str | None = None,
    ) -> dict[str, Any]:
        template_id = template_id or _new_id()
        now = utc_now()
        self.conn.execute(
            """
            INSERT INTO pipeline_templates(
                id, template_key, name, description, document_type,
                operator_instructions, status, operator_selectable, created_by,
                created_at, updated_by, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                template_id,
                template_key,
                name,
                description,
                document_type,
                operator_instructions,
                status,
                int(operator_selectable),
                user,
                now,
                user,
                now,
            ),
        )
        return self.get(template_id) or {}

    def get(self, template_id: str) -> dict[str, Any] | None:
        return _row_to_dict(
            self.conn.execute(
                "SELECT * FROM pipeline_templates WHERE id = ?", (template_id,)
            ).fetchone()
        )

    def count_current(self) -> int:
        """Count the active and inactive templates shown in the pipeline editor."""
        row = self.conn.execute(
            "SELECT COUNT(*) FROM pipeline_templates WHERE status <> 'archived'"
        ).fetchone()
        return int(row[0])

    def get_by_key(self, template_key: str) -> dict[str, Any] | None:
        return _row_to_dict(
            self.conn.execute(
                "SELECT * FROM pipeline_templates WHERE template_key = ?",
                (template_key,),
            ).fetchone()
        )

    def list(self, *, include_archived: bool = False) -> list[dict[str, Any]]:
        where = "" if include_archived else " WHERE status <> 'archived'"
        rows = self.conn.execute(
            f"SELECT * FROM pipeline_templates{where} ORDER BY name, template_key"
        ).fetchall()
        return [dict(row) for row in rows]

    def update(self, template_id: str, **values: Any) -> dict[str, Any]:
        allowed = {
            "template_key",
            "name",
            "description",
            "document_type",
            "operator_instructions",
            "status",
            "operator_selectable",
            "updated_by",
            "archived_at",
        }
        unexpected = set(values) - allowed
        if unexpected:
            raise ValueError(f"Unsupported template fields: {sorted(unexpected)}")
        values["updated_at"] = utc_now()
        assignments = ", ".join(f"{key} = ?" for key in values)
        params = [int(value) if key == "operator_selectable" else value for key, value in values.items()]
        self.conn.execute(
            f"UPDATE pipeline_templates SET {assignments} WHERE id = ?",
            (*params, template_id),
        )
        return self.get(template_id) or {}


class PipelineDraftRepository:
    """Persistence primitives for the single draft of each pipeline template."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def get(self, template_id: str) -> dict[str, Any] | None:
        return _row_to_dict(
            self.conn.execute(
                "SELECT * FROM pipeline_drafts WHERE template_id = ?", (template_id,)
            ).fetchone()
        )

    def create(
        self,
        *,
        template_id: str,
        definition_json: str,
        content_hash: str,
        user: str | None,
        base_version_id: str | None = None,
    ) -> dict[str, Any]:
        self.conn.execute(
            """
            INSERT INTO pipeline_drafts(
                template_id, revision, base_version_id, definition_json,
                content_hash, updated_by, updated_at
            ) VALUES (?, 1, ?, ?, ?, ?, ?)
            """,
            (template_id, base_version_id, definition_json, content_hash, user, utc_now()),
        )
        return self.get(template_id) or {}

    def update_if_revision(
        self,
        *,
        template_id: str,
        expected_revision: int,
        definition_json: str,
        content_hash: str,
        user: str | None,
    ) -> dict[str, Any] | None:
        cursor = self.conn.execute(
            """
            UPDATE pipeline_drafts
            SET revision = revision + 1, definition_json = ?, content_hash = ?,
                updated_by = ?, updated_at = ?
            WHERE template_id = ? AND revision = ?
            """,
            (
                definition_json,
                content_hash,
                user,
                utc_now(),
                template_id,
                expected_revision,
            ),
        )
        return self.get(template_id) if cursor.rowcount == 1 else None

    def reset_to_version(
        self,
        *,
        template_id: str,
        version_id: str,
        definition_json: str,
        content_hash: str,
        user: str | None,
    ) -> dict[str, Any]:
        self.conn.execute(
            """
            UPDATE pipeline_drafts
            SET revision = revision + 1, base_version_id = ?, definition_json = ?,
                content_hash = ?, updated_by = ?, updated_at = ?
            WHERE template_id = ?
            """,
            (
                version_id,
                definition_json,
                content_hash,
                user,
                utc_now(),
                template_id,
            ),
        )
        return self.get(template_id) or {}


class PipelineVersionRepository(_VersionedDefinitionRepository):
    """Read and insert primitives for immutable pipeline versions."""

    table = "pipeline_versions"
    owner_column = "template_id"

    def create(
        self,
        *,
        template_id: str,
        version_number: int,
        schema_version: int,
        definition_json: str,
        content_hash: str,
        display_snapshot_json: str,
        validation_summary_json: str,
        user: str | None,
        version_id: str | None = None,
    ) -> dict[str, Any]:
        version_id = version_id or _new_id()
        self.conn.execute(
            """
            INSERT INTO pipeline_versions(
                id, template_id, version_number, schema_version, definition_json,
                content_hash, display_snapshot_json, validation_summary_json,
                published_by, published_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                version_id,
                template_id,
                version_number,
                schema_version,
                definition_json,
                content_hash,
                display_snapshot_json,
                validation_summary_json,
                user,
                utc_now(),
            ),
        )
        return self.get(version_id) or {}


class PipelineSchemaDependencyRepository:
    """Persistence primitives for exact pipeline-to-schema dependencies."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def create(
        self, *, pipeline_version_id: str, task_key: str, schema_version_id: str
    ) -> None:
        self.conn.execute(
            """
            INSERT INTO pipeline_version_schema_dependencies(
                pipeline_version_id, task_key, schema_version_id
            ) VALUES (?, ?, ?)
            """,
            (pipeline_version_id, task_key, schema_version_id),
        )

    def list_for_pipeline(self, pipeline_version_id: str) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            """
            SELECT * FROM pipeline_version_schema_dependencies
            WHERE pipeline_version_id = ? ORDER BY task_key
            """,
            (pipeline_version_id,),
        ).fetchall()
        return [dict(row) for row in rows]


class WatchFolderBindingRepository:
    """Persistence primitives for watch-folder version bindings."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def set_lifecycle(self, binding_id: str, *, retired_at: str | None) -> None:
        """Advance configuration revision without changing historical references."""
        self.conn.execute(
            "UPDATE watch_folder_bindings SET retired_at = ?, revision = revision + 1 WHERE id = ?",
            (retired_at, binding_id),
        )

    def health(self, binding_id: str) -> dict[str, Any]:
        """Read the most recent coordinator observation."""
        return _row_to_dict(self.conn.execute(
            "SELECT * FROM watch_folder_health WHERE binding_id = ?", (binding_id,)
        ).fetchone()) or {}

    def record_health(self, binding_id: str, *, issue: str | None,
                      ingested: int = 0, ignored_count: int = 0) -> None:
        """Persist scan evidence independently of configuration revisions."""
        now = utc_now()
        self.conn.execute("""
            INSERT INTO watch_folder_health(binding_id,last_scan_at,last_success_at,last_ingested_at,issue,ignored_count)
            VALUES (?,?,?,?,?,?)
            ON CONFLICT(binding_id) DO UPDATE SET
                last_scan_at=excluded.last_scan_at,
                last_success_at=COALESCE(excluded.last_success_at,watch_folder_health.last_success_at),
                last_ingested_at=COALESCE(excluded.last_ingested_at,watch_folder_health.last_ingested_at),
                issue=excluded.issue, ignored_count=excluded.ignored_count
        """, (binding_id, now, None if issue else now, now if ingested else None, issue, ignored_count))

    def latest_version(self, template_id: str | None) -> dict[str, Any] | None:
        """Return the latest publication without resolving secrets."""
        return _row_to_dict(self.conn.execute(
            "SELECT id,version_number,published_at FROM pipeline_versions WHERE template_id=? ORDER BY version_number DESC LIMIT 1",
            (template_id,),
        ).fetchone())

    def activity(self, binding_id: str, *, offset: int = 0) -> dict[str, Any]:
        """Return bounded ingestion and configuration history."""
        batches = self.conn.execute(
            "SELECT id,status,created_at,pipeline_version_id FROM batches WHERE ingress_binding_id=? ORDER BY created_at DESC LIMIT 20 OFFSET ?",
            (binding_id, offset),
        ).fetchall()
        events = self.conn.execute(
            "SELECT * FROM audit_events WHERE json_extract(event_json,'$.binding_id')=? ORDER BY created_at DESC LIMIT 20 OFFSET ?",
            (binding_id, offset),
        ).fetchall()
        return {"batches": [dict(row) for row in batches], "events": [dict(row) for row in events]}

    def create(
        self,
        *,
        folder_path: str,
        normalized_path: str,
        pipeline_template_id: str | None,
        pipeline_version_id: str | None,
        enabled: bool,
        user: str | None,
        binding_id: str | None = None,
    ) -> dict[str, Any]:
        binding_id = binding_id or _new_id()
        now = utc_now()
        self.conn.execute(
            """
            INSERT INTO watch_folder_bindings(
                id, folder_path, normalized_path, pipeline_template_id,
                pipeline_version_id, enabled, created_by, created_at,
                updated_by, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                binding_id,
                folder_path,
                normalized_path,
                pipeline_template_id,
                pipeline_version_id,
                int(enabled),
                user,
                now,
                user,
                now,
            ),
        )
        return self.get(binding_id) or {}

    def get(self, binding_id: str) -> dict[str, Any] | None:
        return _row_to_dict(
            self.conn.execute(
                "SELECT * FROM watch_folder_bindings WHERE id = ?", (binding_id,)
            ).fetchone()
        )

    def list(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM watch_folder_bindings ORDER BY normalized_path"
        ).fetchall()
        return [dict(row) for row in rows]

    def list_enabled(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM watch_folder_bindings WHERE enabled = 1 ORDER BY normalized_path"
        ).fetchall()
        return [dict(row) for row in rows]

    def has_enabled_for_template(self, template_id: str) -> bool:
        row = self.conn.execute(
            """
            SELECT 1 FROM watch_folder_bindings
            WHERE pipeline_template_id = ? AND enabled = 1 LIMIT 1
            """,
            (template_id,),
        ).fetchone()
        return row is not None

    def is_referenced(self, binding_id: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM batches WHERE ingress_binding_id = ? LIMIT 1",
            (binding_id,),
        ).fetchone()
        return row is not None

    def update(
        self,
        binding_id: str,
        *,
        folder_path: str,
        normalized_path: str,
        pipeline_template_id: str | None,
        pipeline_version_id: str | None,
        enabled: bool,
        user: str | None,
    ) -> dict[str, Any]:
        self.conn.execute(
            """
            UPDATE watch_folder_bindings
            SET folder_path = ?, normalized_path = ?, pipeline_template_id = ?,
                pipeline_version_id = ?, enabled = ?, updated_by = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                folder_path,
                normalized_path,
                pipeline_template_id,
                pipeline_version_id,
                int(enabled),
                user,
                utc_now(),
                binding_id,
            ),
        )
        return self.get(binding_id) or {}

    def delete(self, binding_id: str) -> bool:
        cursor = self.conn.execute(
            "DELETE FROM watch_folder_bindings WHERE id = ?", (binding_id,)
        )
        return cursor.rowcount == 1
