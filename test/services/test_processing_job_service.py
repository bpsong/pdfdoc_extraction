"""Test durable queue recovery and lease ownership against SQLite."""

from datetime import datetime, timezone
import sqlite3
from pathlib import Path
from threading import Event, Thread, current_thread

import pytest

from modules.db.connection import managed_connect
from modules.db.repositories import DocumentRepository, JobClaim, ProcessingJobRepository
from modules.services.batch_service import BatchService
from modules.services.fan_in_service import FanInService
from modules.services.processing_job_service import ProcessingJobService
from modules.services.processing_lease import JobClaimLost, ProcessingLease, claim_write
from modules.services.startup_migration_service import initialize_database
from test.helpers_sqlite import TempConfig


@pytest.fixture
def config(tmp_path: Path) -> TempConfig:
    config = TempConfig(tmp_path / "queue.sqlite3")
    initialize_database(config)
    return config


def _batch(conn: sqlite3.Connection, root: Path, *ids: str) -> str:
    result = BatchService(conn).create_ingestion_batch_with_documents(
        source="web",
        files=[{"document_id": item, "file_path": root / f"{item}.pdf"} for item in ids],
    )
    return result["batch"]["id"]


def _claim(jobs: ProcessingJobRepository, *, expires_in: float = 30) -> JobClaim:
    job = jobs.claim_next(worker_id="worker", lease_expires_at=ProcessingLease.deadline(expires_in))
    assert job is not None
    return JobClaim(job["id"], job["worker_id"], job["attempt_count"])


def test_enqueue_clamps_attempts_and_keeps_the_existing_job(
    config: TempConfig, tmp_path: Path,
) -> None:
    with managed_connect(config) as conn:
        batch_id = _batch(conn, tmp_path, "invoice")
        service = ProcessingJobService(conn, max_attempts=0)
        [original] = service.enqueue_documents(batch_id=batch_id, document_ids=["invoice"])
        assert original["max_attempts"] == 1
        claim = _claim(service.jobs)

        [retried] = ProcessingJobService(conn, max_attempts=5).enqueue_documents(
            batch_id=batch_id, document_ids=["invoice"],
        )

        assert (retried["id"], retried["status"], retried["max_attempts"]) == (
            claim.job_id, "running", 1,
        )
        assert len(service.jobs.list_for_batch(batch_id)) == 1


def test_recovery_reconciles_each_affected_batch_once_and_requeues_retry(
    config: TempConfig, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    reconciled: list[str] = []
    recompute = FanInService.recompute_batch

    def record_reconciliation(service: FanInService, batch_id: str) -> dict:
        reconciled.append(batch_id)
        return recompute(service, batch_id)

    monkeypatch.setattr(FanInService, "recompute_batch", record_reconciliation)
    with managed_connect(config) as conn:
        failed_ids = ["first", "second", "third"]
        mixed_batch = _batch(conn, tmp_path, "first", "second", "retry", "active")
        other_batch = _batch(conn, tmp_path, "third")
        final_attempt = ProcessingJobService(conn, max_attempts=1)
        final_attempt.enqueue_documents(batch_id=mixed_batch, document_ids=failed_ids[:2])
        final_attempt.enqueue_documents(batch_id=other_batch, document_ids=failed_ids[2:])
        for _ in failed_ids:
            _claim(final_attempt.jobs, expires_in=-60)

        service = ProcessingJobService(conn, max_attempts=2)
        service.enqueue_documents(batch_id=mixed_batch, document_ids=["retry"])
        retry = _claim(service.jobs, expires_in=-60)
        service.enqueue_documents(batch_id=mixed_batch, document_ids=["active"])
        active = _claim(service.jobs)

        service.recover_expired()
        service.recover_expired()

        assert sorted(reconciled) == sorted([mixed_batch, other_batch])
        for document_id in failed_ids:
            job = service.jobs.get_for_document(document_id)
            document = DocumentRepository(conn).get(document_id)
            assert job is not None and document is not None
            assert job["status"] == document["status"] == "failed"
            assert job["last_error"] == "lease_expired_attempts_exhausted"
        requeued = service.jobs.get(retry.job_id)
        assert requeued is not None
        assert (requeued["status"], requeued["attempt_count"], requeued["worker_id"],
                requeued["lease_expires_at"]) == ("queued", 1, None, None)
        assert service.jobs.owns_claim(active)


def test_negative_retry_delay_is_clamped_to_now() -> None:
    before = datetime.now(timezone.utc)
    retry_at = datetime.fromisoformat(ProcessingJobService.retry_at(-3600))
    assert before <= retry_at <= datetime.now(timezone.utc)


def test_claim_write_checks_ownership_in_transaction(
    config: TempConfig, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    with managed_connect(config) as conn:
        batch_id = _batch(conn, tmp_path, "invoice")
        jobs = ProcessingJobRepository(conn)
        jobs.enqueue(batch_id=batch_id, document_id="invoice")
        lease = ProcessingLease(config, _claim(jobs), 30)
        lease.check()

        with claim_write(conn, lease):
            assert conn.in_transaction
        conn.execute(
            "UPDATE processing_jobs SET lease_expires_at = ? WHERE id = ?",
            (ProcessingLease.deadline(-60), lease.claim.job_id),
        )
        conn.commit()
        check = lease.check

        def check_inside_transaction(connection: sqlite3.Connection) -> None:
            assert connection is conn and connection.in_transaction
            check(connection)

        with monkeypatch.context() as patch:
            patch.setattr(lease, "check", check_inside_transaction)
            with pytest.raises(JobClaimLost), claim_write(conn, lease):
                pytest.fail("A lost claim must prevent the write")
        assert not conn.in_transaction
        with pytest.raises(JobClaimLost):
            lease.check()


def test_maintained_lease_renews_and_joins_its_thread(
    config: TempConfig, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    with managed_connect(config) as conn:
        batch_id = _batch(conn, tmp_path, "invoice")
        jobs = ProcessingJobRepository(conn)
        jobs.enqueue(batch_id=batch_id, document_id="invoice")
        lease = ProcessingLease(config, _claim(jobs), 6)

    renewed = Event()
    threads: list[Thread] = []
    original = ProcessingJobRepository.renew

    def observe_renewal(jobs: ProcessingJobRepository, claim: JobClaim, deadline: str) -> bool:
        result = original(jobs, claim, deadline)
        if result:
            threads.append(current_thread())
            renewed.set()
        return result

    monkeypatch.setattr(ProcessingJobRepository, "renew", observe_renewal)
    with lease.maintain():
        assert renewed.wait(timeout=10)
        renewal_thread = threads[0]
        assert renewal_thread.is_alive()
        lease.check()

    assert not renewal_thread.is_alive()
