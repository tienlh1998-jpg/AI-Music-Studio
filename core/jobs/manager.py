"""Bounded background job framework with cancellation, retry, and SQLite recovery."""

from __future__ import annotations

import threading
import uuid
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any, Callable

from core.database.db import StudioDatabase, dumps_json, loads_json, utc_now_iso
from core.logging.logger import get_logger

logger = get_logger("jobs")


class JobCancelledError(Exception):
    """Raised inside a job worker when cancellation is requested."""


class CancellationToken:
    """Thread-safe cancellation flag passed into background job callables."""

    def __init__(self) -> None:
        self._event = threading.Event()

    def cancel(self) -> None:
        self._event.set()

    @property
    def is_cancelled(self) -> bool:
        return self._event.is_set()

    def raise_if_cancelled(self) -> None:
        if self._event.is_set():
            raise JobCancelledError("Job was cancelled by user.")


@dataclass
class JobRecord:
    """Snapshot of a persisted background job."""

    id: str
    project_id: str | None
    job_type: str
    title: str
    status: str
    progress: float
    message: str
    payload: dict[str, Any]
    result: dict[str, Any] | None
    error: str | None
    created_at: str
    started_at: str | None
    finished_at: str | None
    attempt_count: int


JobHandler = Callable[
    [dict[str, Any], Callable[[float, str], None], CancellationToken],
    dict[str, Any],
]


class JobManager:
    """Executes bounded background jobs, persists state, and supports cancel/retry."""

    def __init__(self, db: StudioDatabase, max_workers: int = 2) -> None:
        self.db = db
        self.max_workers = max(1, min(max_workers, 8))
        self._executor = ThreadPoolExecutor(
            max_workers=self.max_workers,
            thread_name_prefix="ams-job",
        )
        self._handlers: dict[str, JobHandler] = {}
        self._tokens: dict[str, CancellationToken] = {}
        self._futures: dict[str, Future[Any]] = {}
        self._listeners: list[Callable[[JobRecord], None]] = []
        self._lock = threading.RLock()

        recovered = self.db.recover_interrupted_jobs()
        if recovered:
            logger.warning("Recovered %d interrupted job(s) from previous session.", recovered)

    def register_handler(self, job_type: str, handler: JobHandler) -> None:
        with self._lock:
            self._handlers[job_type] = handler

    def add_listener(self, callback: Callable[[JobRecord], None]) -> None:
        with self._lock:
            if callback not in self._listeners:
                self._listeners.append(callback)

    def remove_listener(self, callback: Callable[[JobRecord], None]) -> None:
        with self._lock:
            if callback in self._listeners:
                self._listeners.remove(callback)

    def submit(
        self,
        job_type: str,
        title: str,
        payload: dict[str, Any] | None = None,
        project_id: str | None = None,
    ) -> JobRecord:
        with self._lock:
            if job_type not in self._handlers:
                raise ValueError(f"No handler registered for job type '{job_type}'.")

        job_id = str(uuid.uuid4())
        now = utc_now_iso()
        self.db.execute(
            """
            INSERT INTO jobs (
                id, project_id, job_type, title, status, progress, message,
                payload_json, result_json, error, created_at, started_at, finished_at, attempt_count
            ) VALUES (?, ?, ?, ?, 'queued', 0.0, 'Queued', ?, NULL, NULL, ?, NULL, NULL, 0)
            """,
            (job_id, project_id, job_type, title, dumps_json(payload or {}), now),
        )
        record = self.get_job(job_id)
        self._notify(record)
        self._dispatch(job_id)
        return record

    def retry(self, job_id: str) -> JobRecord:
        record = self.get_job(job_id)
        if record.status not in {"failed", "cancelled", "interrupted"}:
            raise ValueError(f"Cannot retry job '{job_id}' in status '{record.status}'.")
        with self._lock:
            if record.job_type not in self._handlers:
                raise ValueError(f"No handler registered for job type '{record.job_type}'.")

        self.db.execute(
            """
            UPDATE jobs
            SET status = 'queued', progress = 0.0, message = 'Queued for retry',
                error = NULL, finished_at = NULL
            WHERE id = ?
            """,
            (job_id,),
        )
        updated = self.get_job(job_id)
        self._notify(updated)
        self._dispatch(job_id)
        return updated

    def cancel(self, job_id: str) -> bool:
        with self._lock:
            token = self._tokens.get(job_id)
            if token is not None:
                token.cancel()
                logger.info("Cancellation requested for job %s", job_id)
                return True
        record = self.get_job(job_id)
        if record.status == "queued":
            self.db.execute(
                """
                UPDATE jobs
                SET status = 'cancelled', message = 'Cancelled before start', finished_at = ?
                WHERE id = ?
                """,
                (utc_now_iso(), job_id),
            )
            self._notify(self.get_job(job_id))
            return True
        return False

    def wait_for(self, job_id: str, timeout: float | None = None) -> JobRecord:
        with self._lock:
            future = self._futures.get(job_id)
        if future is not None:
            future.result(timeout=timeout)
        return self.get_job(job_id)

    def get_job(self, job_id: str) -> JobRecord:
        row = self.db.fetchone("SELECT * FROM jobs WHERE id = ?", (job_id,))
        if not row:
            raise KeyError(f"Job not found: {job_id}")
        return self._row_to_record(row)

    def list_jobs(self, limit: int = 50) -> list[JobRecord]:
        rows = self.db.fetchall(
            "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?",
            (limit,),
        )
        return [self._row_to_record(r) for r in rows]

    def shutdown(self, wait: bool = True) -> None:
        with self._lock:
            for token in self._tokens.values():
                token.cancel()
        self._executor.shutdown(wait=wait, cancel_futures=True)

    def _dispatch(self, job_id: str) -> None:
        token = CancellationToken()
        with self._lock:
            self._tokens[job_id] = token
            future = self._executor.submit(self._run_job, job_id, token)
            self._futures[job_id] = future

    def _run_job(self, job_id: str, token: CancellationToken) -> None:
        try:
            record = self.get_job(job_id)
            if token.is_cancelled:
                raise JobCancelledError("Cancelled before execution.")

            handler = self._handlers[record.job_type]
            self.db.execute(
                """
                UPDATE jobs
                SET status = 'running',
                    progress = 0.0,
                    message = 'Running...',
                    started_at = ?,
                    attempt_count = attempt_count + 1
                WHERE id = ?
                """,
                (utc_now_iso(), job_id),
            )
            self._notify(self.get_job(job_id))

            def report_progress(progress: float, message: str = "") -> None:
                clamped = max(0.0, min(1.0, float(progress)))
                self.db.execute(
                    "UPDATE jobs SET progress = ?, message = ? WHERE id = ?",
                    (clamped, message, job_id),
                )
                self._notify(self.get_job(job_id))

            result = handler(record.payload, report_progress, token)
            token.raise_if_cancelled()

            self.db.execute(
                """
                UPDATE jobs
                SET status = 'completed',
                    progress = 1.0,
                    message = 'Completed',
                    result_json = ?,
                    finished_at = ?
                WHERE id = ?
                """,
                (dumps_json(result or {}), utc_now_iso(), job_id),
            )
            logger.info("Job %s (%s) completed.", job_id, record.job_type)
        except JobCancelledError as exc:
            self.db.execute(
                """
                UPDATE jobs
                SET status = 'cancelled',
                    message = ?,
                    finished_at = ?
                WHERE id = ?
                """,
                (str(exc), utc_now_iso(), job_id),
            )
            logger.info("Job %s cancelled.", job_id)
        except Exception as exc:
            self.db.execute(
                """
                UPDATE jobs
                SET status = 'failed',
                    message = 'Failed',
                    error = ?,
                    finished_at = ?
                WHERE id = ?
                """,
                (str(exc), utc_now_iso(), job_id),
            )
            logger.exception("Job %s failed: %s", job_id, exc)
        finally:
            with self._lock:
                self._tokens.pop(job_id, None)
            try:
                self._notify(self.get_job(job_id))
            except Exception:
                pass

    def _notify(self, record: JobRecord) -> None:
        with self._lock:
            listeners = list(self._listeners)
        for listener in listeners:
            try:
                listener(record)
            except Exception:
                pass

    @staticmethod
    def _row_to_record(row: dict[str, Any]) -> JobRecord:
        return JobRecord(
            id=row["id"],
            project_id=row["project_id"],
            job_type=row["job_type"],
            title=row["title"],
            status=row["status"],
            progress=float(row["progress"]),
            message=row["message"],
            payload=loads_json(row["payload_json"], {}),
            result=loads_json(row["result_json"], None) if row["result_json"] else None,
            error=row["error"],
            created_at=row["created_at"],
            started_at=row["started_at"],
            finished_at=row["finished_at"],
            attempt_count=int(row["attempt_count"]),
        )
