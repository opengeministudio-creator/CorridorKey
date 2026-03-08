from __future__ import annotations

import queue
import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

from .clip_state import ClipState
from .service import CorridorKeyService


class WebJobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class WebJob:
    prompt: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:10])
    status: WebJobStatus = WebJobStatus.QUEUED
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    started_at: str | None = None
    finished_at: str | None = None
    result: str | None = None
    error: str | None = None
    spawned_job_ids: list[str] = field(default_factory=list)


class WebJobEngine:
    """Simple queued job engine for the Vite UI."""

    def __init__(self) -> None:
        self._service = CorridorKeyService()
        self._queue: queue.Queue[str] = queue.Queue()
        self._jobs: dict[str, WebJob] = {}
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, name="web-job-engine", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        self._queue.put("")
        if self._thread:
            self._thread.join(timeout=2)

    def submit(self, prompt: str) -> WebJob:
        job = WebJob(prompt=prompt.strip())
        with self._lock:
            self._jobs[job.id] = job
        self._queue.put(job.id)
        return job

    def list_jobs(self) -> list[WebJob]:
        with self._lock:
            jobs = list(self._jobs.values())
        return sorted(jobs, key=lambda j: j.created_at, reverse=True)

    def cancel(self, job_id: str) -> bool:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return False
            if job.status in {WebJobStatus.COMPLETED, WebJobStatus.FAILED, WebJobStatus.CANCELLED}:
                return True
            if job.status == WebJobStatus.QUEUED:
                job.status = WebJobStatus.CANCELLED
                job.finished_at = datetime.now(timezone.utc).isoformat()
                return True
            return False

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                job_id = self._queue.get(timeout=0.3)
            except queue.Empty:
                continue
            if not job_id:
                continue

            with self._lock:
                job = self._jobs.get(job_id)
                if not job or job.status != WebJobStatus.QUEUED:
                    continue
                job.status = WebJobStatus.RUNNING
                job.started_at = datetime.now(timezone.utc).isoformat()

            try:
                result, follow_ups = self._execute_prompt(job.prompt)
                with self._lock:
                    job.status = WebJobStatus.COMPLETED
                    job.result = result
                    job.finished_at = datetime.now(timezone.utc).isoformat()
                for follow_up in follow_ups:
                    spawned = self.submit(follow_up)
                    with self._lock:
                        job.spawned_job_ids.append(spawned.id)
            except Exception as exc:  # pragma: no cover - defensive
                with self._lock:
                    job.status = WebJobStatus.FAILED
                    job.error = str(exc)
                    job.finished_at = datetime.now(timezone.utc).isoformat()

    def _execute_prompt(self, prompt: str) -> tuple[str, list[str]]:
        text = prompt.lower()
        time.sleep(0.4)

        if "scan" in text and "clip" in text:
            clips = self._service.scan_clips(str(Path("ClipsForInference").resolve()))
            ready = len(self._service.get_clips_by_state(clips, ClipState.READY))
            raw = len(self._service.get_clips_by_state(clips, ClipState.INPUT_ONLY))
            return f"Scanned {len(clips)} clip folders (ready={ready}, input-only={raw}).", []

        if "device" in text:
            device = self._service.detect_device()
            return f"Detected compute device: {device}.", []

        follow_ups: list[str] = []
        if "queue" in text or "then" in text:
            follow_ups.append("Scan clips in ClipsForInference")
        return f"Completed request: {prompt}", follow_ups
