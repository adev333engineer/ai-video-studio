"""Asynchronous background task queue for non-blocking rendering, AI analysis, and batch jobs."""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable
from uuid import uuid4


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ExportJob:
    id: str
    job_type: str
    label: str
    status: str = "queued"  # queued | running | completed | failed
    progress: float = 0.0
    message: str = "Queued"
    created_at: str = field(default_factory=_now)
    started_at: str | None = None
    finished_at: str | None = None
    result: dict[str, Any] | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class JobManager:
    """Thread-pool background job runner with live progress notifications."""

    def __init__(
        self,
        max_workers: int = 2,
        on_update: Callable[[ExportJob], None] | None = None,
    ) -> None:
        self._pool = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="studio-job")
        self._jobs: dict[str, ExportJob] = {}
        self._lock = threading.Lock()
        self._listeners: list[Callable[[ExportJob], None]] = []
        if on_update:
            self._listeners.append(on_update)

    def add_listener(self, fn: Callable[[ExportJob], None]) -> None:
        if fn not in self._listeners:
            self._listeners.append(fn)

    def _emit(self, job: ExportJob) -> None:
        for fn in self._listeners:
            try:
                fn(job)
            except Exception:
                pass

    def submit(
        self,
        job_type: str,
        label: str,
        fn: Callable[[Callable[[float, str], None]], dict[str, Any]],
    ) -> ExportJob:
        job = ExportJob(id=f"job_{uuid4().hex[:10]}", job_type=job_type, label=label)
        with self._lock:
            self._jobs[job.id] = job
        self._emit(job)

        def _runner() -> None:
            job.status = "running"
            job.started_at = _now()
            job.message = "Running..."
            self._emit(job)

            def _progress(pct: float, msg: str) -> None:
                job.progress = max(0.0, min(100.0, pct))
                job.message = msg
                self._emit(job)

            try:
                res = fn(_progress)
                job.result = res
                job.progress = 100.0
                if isinstance(res, dict) and res.get("ok") is False:
                    job.status = "failed"
                    job.error = res.get("error", "Task reported failure")
                    job.message = job.error
                else:
                    job.status = "completed"
                    job.message = "Completed"
            except Exception as exc:
                job.status = "failed"
                job.error = str(exc)
                job.message = f"Error: {exc}"
            finally:
                job.finished_at = _now()
                self._emit(job)

        self._pool.submit(_runner)
        return job

    def get(self, job_id: str) -> ExportJob | None:
        with self._lock:
            return self._jobs.get(job_id)

    def list_jobs(self, limit: int = 40) -> list[dict[str, Any]]:
        with self._lock:
            ordered = sorted(self._jobs.values(), key=lambda j: j.created_at, reverse=True)
            return [j.to_dict() for j in ordered[:limit]]
