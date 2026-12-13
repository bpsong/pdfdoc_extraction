"""Structural SQLite upgrades; configuration cutover is owned by startup services."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from modules.db.connection import immediate_transaction


def _table_columns(conn: sqlite3.Connection, table_name: str) -> set[str]:
    """Return column names for an existing table."""
    return {
        str(row[1])
        for row in conn.execute(f'PRAGMA table_info("{table_name}")').fetchall()
    }


def _add_column_if_missing(
    conn: sqlite3.Connection,
    table_name: str,
    column_name: str,
    column_sql: str,
) -> None:
    """Add one nullable preparatory column when its table already exists."""
    columns = _table_columns(conn, table_name)
    if columns and column_name not in columns:
        conn.execute(
            f'ALTER TABLE "{table_name}" ADD COLUMN "{column_name}" {column_sql}'
        )


def _execute_schema_script(conn: sqlite3.Connection, script: str) -> None:
    """Execute a SQLite script statement-by-statement in the caller's transaction."""
    statement = ""
    for line in script.splitlines(keepends=True):
        statement += line
        if sqlite3.complete_statement(statement):
            if statement.strip():
                conn.execute(statement)
            statement = ""
    if statement.strip():
        raise RuntimeError("Database schema contains an incomplete SQL statement.")


def upgrade_v2_to_v3_structure(conn: sqlite3.Connection) -> None:
    """Prepare structural schema upgrades without performing the v3 data cutover.

    Phase 8 owns legacy data import, assignment backfill, and recording schema
    version 3. This preparatory step is safe for the current runtime because all
    assignment columns remain nullable until that cutover.
    """
    additions = {
        "batches": {
            "pipeline_template_id": "TEXT",
            "pipeline_version_id": "TEXT",
            "pipeline_assignment_source": "TEXT",
            "ingress_binding_id": "TEXT",
        },
        "documents": {
            "pipeline_template_id": "TEXT",
            "pipeline_version_id": "TEXT",
        },
        "task_runs": {
            "pipeline_version_id": "TEXT",
        },
        "review_items": {
            "review_schema_version_id": "TEXT",
            "review_kind": "TEXT NOT NULL DEFAULT 'extraction' CHECK(review_kind IN ('extraction','manual_split'))",
        },
    }
    schema_path = Path(__file__).with_name("schema.sql")
    schema_sql = schema_path.read_text(encoding="utf-8")
    with immediate_transaction(conn):
        for table_name, columns in additions.items():
            for column_name, column_sql in columns.items():
                _add_column_if_missing(
                    conn,
                    table_name,
                    column_name,
                    column_sql,
                )
        job_columns = _table_columns(conn, "processing_jobs")
        rebuild_jobs = bool(job_columns and "review_item_id" not in job_columns)
        if rebuild_jobs:
            conn.execute("ALTER TABLE processing_jobs RENAME TO processing_jobs_before_review")
            conn.execute("DROP INDEX IF EXISTS idx_processing_jobs_claimable")
            conn.execute("DROP INDEX IF EXISTS idx_processing_jobs_lease")
        _execute_schema_script(conn, schema_sql)
        if rebuild_jobs:
            conn.execute("""
                INSERT INTO processing_jobs (
                    id, batch_id, document_id, status, available_at, attempt_count,
                    max_attempts, worker_id, lease_expires_at, last_error, created_at,
                    started_at, completed_at, updated_at
                )
                SELECT id, batch_id, document_id, status, available_at, attempt_count,
                    max_attempts, worker_id, lease_expires_at, last_error, created_at,
                    started_at, completed_at, updated_at
                FROM processing_jobs_before_review
            """)
            conn.execute("DROP TABLE processing_jobs_before_review")
        violations = conn.execute("PRAGMA foreign_key_check").fetchall()
        if violations:
            raise RuntimeError(
                "Cannot prepare schema version 3 because foreign-key violations exist."
            )


def prepare_versioned_config_schema(conn: sqlite3.Connection) -> None:
    """Backward-compatible name for the explicit version 2-to-3 preparation."""
    upgrade_v2_to_v3_structure(conn)


def upgrade_watch_folder_management(conn: sqlite3.Connection) -> None:
    """Rebuild binding constraints while preserving identities and references."""
    if "revision" in _table_columns(conn, "watch_folder_bindings"):
        return
    conn.execute("PRAGMA foreign_keys = OFF")
    try:
        with immediate_transaction(conn):
            conn.execute("""
                CREATE TABLE watch_folder_bindings_next (
                    id TEXT PRIMARY KEY, folder_path TEXT NOT NULL,
                    normalized_path TEXT NOT NULL COLLATE NOCASE,
                    pipeline_template_id TEXT, pipeline_version_id TEXT,
                    enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0,1)),
                    created_by TEXT, created_at TEXT NOT NULL,
                    updated_by TEXT, updated_at TEXT NOT NULL,
                    retired_at TEXT, revision INTEGER NOT NULL DEFAULT 1,
                    CHECK ((pipeline_template_id IS NULL) = (pipeline_version_id IS NULL)),
                    CHECK (enabled = 0 OR (pipeline_version_id IS NOT NULL AND retired_at IS NULL)),
                    FOREIGN KEY(pipeline_version_id, pipeline_template_id)
                        REFERENCES pipeline_versions(id, template_id)
                )
            """)
            conn.execute("""
                INSERT INTO watch_folder_bindings_next
                    (id,folder_path,normalized_path,pipeline_template_id,pipeline_version_id,
                     enabled,created_by,created_at,updated_by,updated_at)
                SELECT id,folder_path,normalized_path,pipeline_template_id,pipeline_version_id,
                       enabled,created_by,created_at,updated_by,updated_at
                FROM watch_folder_bindings
            """)
            conn.execute("DROP TABLE watch_folder_bindings")
            conn.execute("ALTER TABLE watch_folder_bindings_next RENAME TO watch_folder_bindings")
            conn.execute("CREATE UNIQUE INDEX idx_watch_folder_live_path ON watch_folder_bindings(normalized_path) WHERE retired_at IS NULL")
            conn.execute("CREATE INDEX idx_watch_folder_bindings_enabled ON watch_folder_bindings(enabled, normalized_path)")
            if conn.execute("PRAGMA foreign_key_check").fetchall():
                raise RuntimeError("Watch-folder migration would break historical references.")
    finally:
        conn.execute("PRAGMA foreign_keys = ON")


def upgrade_processing_cleanup_audit(conn: sqlite3.Connection) -> None:
    """Retain immutable audit identities independently of processing retention."""
    if not conn.execute("PRAGMA foreign_key_list(audit_events)").fetchall():
        return
    with immediate_transaction(conn):
        conn.execute("""
            CREATE TABLE audit_events_next (
                id TEXT PRIMARY KEY, batch_id TEXT, document_id TEXT,
                review_item_id TEXT, user TEXT, event_type TEXT NOT NULL,
                event_json TEXT NOT NULL, created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            INSERT INTO audit_events_next
                (rowid, id, batch_id, document_id, review_item_id, user,
                 event_type, event_json, created_at)
            SELECT rowid, id, batch_id, document_id, review_item_id, user,
                   event_type, event_json, created_at FROM audit_events
        """)
        conn.execute("DROP TABLE audit_events")
        conn.execute("ALTER TABLE audit_events_next RENAME TO audit_events")
        if conn.execute("PRAGMA foreign_key_check").fetchall():
            raise RuntimeError("Processing cleanup migration broke foreign keys.")
