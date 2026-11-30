"""Unit tests for the bounded background job framework, cancellation, retry, and recovery."""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Any

import pytest

from core.database.db import StudioDatabase, utc_now_iso
from core.jobs.manager import CancellationToken, JobManager


@pytest.mark.unit
def test_job_completion_and_progress(tmp_path: Path) -> None:
    db = StudioDatabase(tmp_path / "jobs.db")
    jm = JobManager(db, max_workers=2)

    def _handler(payload: dict[str, Any], progress: Any, token: CancellationToken) -> dict[str, Any]:
        progress(0.5, "Halfway")
        token.raise_if_cancelled()
        return {"doubled": payload["value"] * 2}

    jm.register_handler("double", _handler)
    rec = jm.submit("double", "Double 21", {"value": 21})
    done = jm.wait_for(rec.id, timeout=5)
    assert done.status == "completed"
    assert done.progress == 1.0
    assert done.result == {"doubled": 42}
    assert done.attempt_count == 1

    jm.shutdown()
    db.close()


@pytest.mark.unit
def test_job_cancellation(tmp_path: Path) -> None:
    db = StudioDatabase(tmp_path / "jobs_cancel.db")
    jm = JobManager(db, max_workers=1)
    started = threading.Event()

    def _slow(payload: dict[str, Any], progress: Any, token: CancellationToken) -> dict[str, Any]:
        started.set()
        for i in range(50):
            token.raise_if_cancelled()
            time.sleep(0.02)
            progress(i / 50.0, "Working")
        return {"done": True}

    jm.register_handler("slow", _slow)
    rec = jm.submit("slow", "Cancellable Job")
    assert started.wait(timeout=3)
    assert jm.cancel(rec.id) is True
    final = jm.wait_for(rec.id, timeout=5)
    assert final.status == "cancelled"

    jm.shutdown()
    db.close()


@pytest.mark.unit
def test_job_retry_and_crash_recovery(tmp_path: Path) -> None:
    db = StudioDatabase(tmp_path / "jobs_retry.db")

    # Simulate a job left in 'running' state after a crash
    db.execute(
        """
        INSERT INTO jobs (
            id, project_id, job_type, title, status, progress, message,
            payload_json, created_at, attempt_count
        ) VALUES ('crash-1', NULL, 'flaky', 'Crashed Job', 'running', 0.4, 'Running', '{}', ?, 1)
        """,
        (utc_now_iso(),),
    )

    jm = JobManager(db, max_workers=1)
    recovered = jm.get_job("crash-1")
    assert recovered.status == "interrupted"

    attempts = {"count": 0}

    def _flaky(payload: dict[str, Any], progress: Any, token: CancellationToken) -> dict[str, Any]:
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise RuntimeError("Transient error")
        return {"ok": True}

    jm.register_handler("flaky", _flaky)
    # First retry fails
    jm.retry("crash-1")
    after_first = jm.wait_for("crash-1", timeout=5)
    assert after_first.status == "failed"
    assert "Transient error" in (after_first.error or "")

    # Second retry succeeds
    jm.retry("crash-1")
    after_second = jm.wait_for("crash-1", timeout=5)
    assert after_second.status == "completed"
    assert after_second.result == {"ok": True}

    jm.shutdown()
    db.close()
