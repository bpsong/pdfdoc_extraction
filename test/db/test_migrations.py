from pathlib import Path
from contextlib import closing

from modules.db.connection import connect
from modules.db.repositories import ProcessingJobRepository, ReviewRepository
from modules.db.schema_version import SCHEMA_VERSION
from modules.services.startup_service import verify_database_schema
from modules.services.startup_migration_service import initialize_database


class TempConfig:
    def __init__(self, config_path: Path, db_path: Path) -> None:
        self._config_path = config_path
        self._values = {"database.path": str(db_path)}

    def get(self, key, default=None):
        return self._values.get(key, default)


def test_initialize_database_creates_schema_and_is_idempotent(tmp_path):
    config = TempConfig(tmp_path / "config.yaml", tmp_path / "state" / "app.sqlite3")

    initialize_database(config)
    initialize_database(config)

    with connect(config) as conn:
        tables = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        migration_versions = {
            row["version"]
            for row in conn.execute(
                "SELECT version FROM schema_migrations"
            ).fetchall()
        }

    assert "batches" in tables
    assert "documents" in tables
    assert "task_runs" in tables
    assert "runtime_component_health" in tables
    assert "pending_upload_files" in tables
    assert migration_versions == {2, 3, 4, SCHEMA_VERSION}


def test_v9_upgrade_starts_with_empty_pending_upload_journal(tmp_path: Path) -> None:
    config = TempConfig(tmp_path / "config.yaml", tmp_path / "state.sqlite3")
    initialize_database(config)
    with connect(config) as conn:
        conn.execute("DROP TABLE pending_upload_files")
        conn.execute("UPDATE schema_migrations SET version=9 WHERE version=?", (SCHEMA_VERSION,))
    initialize_database(config)
    verify_database_schema(config)
    with connect(config) as conn:
        assert conn.execute("SELECT COUNT(*) FROM pending_upload_files").fetchone()[0] == 0
        conn.execute("INSERT INTO pending_upload_files VALUES ('pending.pdf')")
    initialize_database(config)
    with connect(config) as conn:
        assert conn.execute("SELECT file_path FROM pending_upload_files").fetchone()[0] == "pending.pdf"


def test_v11_queue_upgrade_preserves_initial_jobs_and_allows_review_jobs(tmp_path: Path) -> None:
    config = TempConfig(tmp_path / "config.yaml", tmp_path / "state.sqlite3")
    with closing(connect(config)) as conn, conn:
        schema = Path("modules/db/schema.sql").read_text(encoding="utf-8")
        schema = schema.replace(
            "    document_id TEXT NOT NULL,\n    review_item_id TEXT UNIQUE REFERENCES review_items(id),",
            "    document_id TEXT NOT NULL UNIQUE,",
        ).replace(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_processing_jobs_root_document\n"
            "    ON processing_jobs(document_id) WHERE review_item_id IS NULL;", "",
        ).replace("CREATE INDEX IF NOT EXISTS idx_processing_jobs_document ON processing_jobs(document_id);", "")
        conn.executescript(schema)
        conn.execute("INSERT INTO schema_migrations VALUES (4, 'old'), (11, 'old')")
        conn.execute("INSERT INTO batches(id, source, status, created_at, updated_at) VALUES ('b','web','processing','old','old')")
        conn.execute("""INSERT INTO documents(id, batch_id, status, file_path, created_at, updated_at)
                     VALUES ('d','b','review_required','synthetic.pdf','old','old')""")
        conn.execute("""INSERT INTO processing_jobs(id, batch_id, document_id, status, available_at,
                     attempt_count, created_at, updated_at) VALUES ('j','b','d','completed','old',2,'old','old')""")

    initialize_database(config)
    initialize_database(config)
    verify_database_schema(config)
    with closing(connect(config)) as conn:
        jobs = ProcessingJobRepository(conn)
        initial = jobs.enqueue(batch_id="b", document_id="d")
        assert (initial["id"], initial["status"], initial["attempt_count"]) == ("j", "completed", 2)
        reviews = ReviewRepository(conn)
        for index in range(2):
            review = reviews.create_review_item(
                batch_id="b", document_id="d", queue_name="q", reason=str(index), scope="document",
            )
            queued = jobs.enqueue(batch_id="b", document_id="d", review_item_id=review["id"])
            assert queued == jobs.enqueue(batch_id="b", document_id="d", review_item_id=review["id"])
        assert len(jobs.list_for_batch("b")) == 3
        assert not conn.execute("PRAGMA foreign_key_check").fetchall()
