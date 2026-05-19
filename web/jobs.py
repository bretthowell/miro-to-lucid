"""In-process background job registry used by the local web API."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import itertools
import threading
import traceback
from typing import Any, Callable, Dict, Optional


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


@dataclass
class Job:
    id: str
    type: str
    label: str
    remote_effect: str
    run_id: Optional[str] = None
    status: str = "queued"
    created_at: str = field(default_factory=now_iso)
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    progress: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    error: Optional[dict] = None
    result: Optional[dict] = None

    def add_progress(self, line: str) -> None:
        self.progress.append(line)

    def add_warning(self, line: str) -> None:
        self.warnings.append(line)

    def to_dict(self) -> dict:
        links = {"self": f"/api/jobs/{self.id}", "state": "/api/state"}
        result_run_id = self.result.get("run_id") if isinstance(self.result, dict) else None
        if result_run_id:
            links["run"] = f"/api/runs/{result_run_id}"
        elif self.run_id:
            links["run"] = f"/api/runs/{self.run_id}"
        return {
            "id": self.id,
            "type": self.type,
            "status": self.status,
            "label": self.label,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "remote_effect": self.remote_effect,
            "run_id": self.run_id,
            "progress": list(self.progress),
            "warnings": list(self.warnings),
            "error": self.error,
            "result": self.result,
            "links": links,
        }


class JobError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        *,
        recoverable: bool = True,
        details: Optional[dict] = None,
        status: str = "failed",
    ):
        super().__init__(message)
        self.code = code
        self.message = message
        self.recoverable = recoverable
        self.details = details or {}
        self.status = status

    def to_error(self) -> dict:
        return {
            "code": self.code,
            "message": self.message,
            "recoverable": self.recoverable,
            "details": dict(self.details),
        }


class JobManager:
    def __init__(self, *, run_inline: bool = False):
        self._jobs: Dict[str, Job] = {}
        self._lock = threading.RLock()
        self._counter = itertools.count(1)
        self.run_inline = run_inline

    def submit(
        self,
        job_type: str,
        label: str,
        remote_effect: str,
        work: Callable[[Job], dict | None],
        *,
        run_id: Optional[str] = None,
    ) -> Job:
        job = Job(
            id=f"job_{datetime.now().strftime('%Y%m%dT%H%M%S')}_{next(self._counter):03d}",
            type=job_type,
            label=label,
            remote_effect=remote_effect,
            run_id=run_id,
        )
        with self._lock:
            self._jobs[job.id] = job
        if self.run_inline:
            self._run(job, work)
        else:
            thread = threading.Thread(target=self._run, args=(job, work), daemon=True)
            thread.start()
        return job

    def _run(self, job: Job, work: Callable[[Job], dict | None]) -> None:
        with self._lock:
            job.status = "running"
            job.started_at = now_iso()
        try:
            result = work(job) or {}
            with self._lock:
                job.result = result
                job.status = "complete"
        except JobError as exc:
            with self._lock:
                job.status = exc.status
                job.error = exc.to_error()
                job.progress.append(f"Failed: {exc.message}")
        except Exception as exc:  # pragma: no cover - keeps local server alive.
            with self._lock:
                job.status = "failed"
                job.error = {
                    "code": "job_failed",
                    "message": str(exc),
                    "recoverable": True,
                    "details": {"traceback": traceback.format_exc(limit=5)},
                }
                job.progress.append(f"Failed: {exc}")
        finally:
            with self._lock:
                job.finished_at = now_iso()

    def get(self, job_id: str) -> Optional[Job]:
        with self._lock:
            return self._jobs.get(job_id)

    def list(self) -> list[Job]:
        with self._lock:
            return sorted(self._jobs.values(), key=lambda job: job.created_at, reverse=True)

