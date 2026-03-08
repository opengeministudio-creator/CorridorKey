from __future__ import annotations

import threading
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Job:
    name: str
    payload: dict
    duration_seconds: int = 5
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    status: JobStatus = JobStatus.QUEUED
    progress: int = 0
    result: dict | None = None
    error: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: datetime | None = None
    finished_at: datetime | None = None
    _cancel_requested: bool = False

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "payload": self.payload,
            "duration_seconds": self.duration_seconds,
            "status": self.status.value,
            "progress": self.progress,
            "result": self.result,
            "error": self.error,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
        }


@dataclass
class RemoteServer:
    id: str
    base_url: str
    enabled: bool = True
    max_parallel_jobs: int = 1
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "base_url": self.base_url,
            "enabled": self.enabled,
            "max_parallel_jobs": self.max_parallel_jobs,
            "created_at": self.created_at.isoformat(),
        }


class JobQueueManager:
    """Single-worker queue manager with future remote-server support."""

    def __init__(self):
        self._queue: deque[Job] = deque()
        self._jobs: dict[str, Job] = {}
        self._remote_servers: dict[str, RemoteServer] = {}
        self._lock = threading.Lock()
        self._current_job_id: str | None = None

        self._stop_event = threading.Event()
        self._worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker_thread.start()

    def shutdown(self) -> None:
        self._stop_event.set()
        self._worker_thread.join(timeout=2)

    def submit_job(self, name: str, payload: dict, duration_seconds: int = 5) -> Job:
        duration_seconds = max(1, min(180, int(duration_seconds)))
        job = Job(name=name, payload=payload, duration_seconds=duration_seconds)
        with self._lock:
            self._jobs[job.id] = job
            self._queue.append(job)
        return job

    def get_job(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    def list_jobs(self) -> list[Job]:
        with self._lock:
            return sorted(self._jobs.values(), key=lambda j: j.created_at, reverse=True)

    def cancel_job(self, job_id: str) -> bool:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return False
            if job.status == JobStatus.QUEUED:
                self._queue = deque(j for j in self._queue if j.id != job_id)
                job.status = JobStatus.CANCELLED
                job.finished_at = datetime.now(timezone.utc)
                return True
            if job.status == JobStatus.RUNNING:
                job._cancel_requested = True
                return True
            return False

    def add_remote_server(self, base_url: str, enabled: bool = True, max_parallel_jobs: int = 1) -> RemoteServer:
        server = RemoteServer(
            id=uuid.uuid4().hex[:10],
            base_url=base_url,
            enabled=enabled,
            max_parallel_jobs=max(1, int(max_parallel_jobs)),
        )
        with self._lock:
            self._remote_servers[server.id] = server
        return server

    def list_remote_servers(self) -> list[RemoteServer]:
        with self._lock:
            return sorted(self._remote_servers.values(), key=lambda s: s.created_at)

    def get_queue_snapshot(self) -> dict:
        with self._lock:
            queued_ids = [job.id for job in self._queue]
            current_job = self._jobs.get(self._current_job_id) if self._current_job_id else None
            return {
                "current_job": current_job.to_dict() if current_job else None,
                "queued_job_ids": queued_ids,
                "queued_count": len(queued_ids),
                "remote_server_count": len(self._remote_servers),
            }

    def _worker_loop(self) -> None:
        while not self._stop_event.is_set():
            with self._lock:
                job = self._queue.popleft() if self._queue else None
                if job:
                    self._current_job_id = job.id
            if not job:
                time.sleep(0.1)
                continue
            self._run_job(job)
            with self._lock:
                if self._current_job_id == job.id:
                    self._current_job_id = None

    def _run_job(self, job: Job) -> None:
        job.status = JobStatus.RUNNING
        job.started_at = datetime.now(timezone.utc)
        try:
            steps = max(job.duration_seconds, 1)
            for idx in range(steps):
                if job._cancel_requested:
                    job.status = JobStatus.CANCELLED
                    job.finished_at = datetime.now(timezone.utc)
                    return
                time.sleep(1)
                job.progress = int(((idx + 1) / steps) * 100)
            job.status = JobStatus.COMPLETED
            job.result = {
                "message": f"Job '{job.name}' completed successfully",
                "processed_by": "local-worker",
            }
        except Exception as exc:  # pragma: no cover
            job.status = JobStatus.FAILED
            job.error = str(exc)
        finally:
            if not job.finished_at:
                job.finished_at = datetime.now(timezone.utc)
