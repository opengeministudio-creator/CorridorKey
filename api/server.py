from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from api.job_system import JobQueueManager

app = FastAPI(title="CorridorKey Queue API", version="0.1.0")
manager = JobQueueManager()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CreateJobRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    payload: dict = Field(default_factory=dict)
    duration_seconds: int = Field(default=5, ge=1, le=180)


class AddRemoteServerRequest(BaseModel):
    base_url: str = Field(min_length=3, max_length=400)
    enabled: bool = True
    max_parallel_jobs: int = Field(default=1, ge=1, le=100)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/jobs")
def create_job(request: CreateJobRequest) -> dict:
    job = manager.submit_job(
        name=request.name,
        payload=request.payload,
        duration_seconds=request.duration_seconds,
    )
    return {"job": job.to_dict()}


@app.get("/api/jobs")
def list_jobs() -> dict:
    jobs = [job.to_dict() for job in manager.list_jobs()]
    return {"jobs": jobs}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str) -> dict:
    job = manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"job": job.to_dict()}


@app.post("/api/jobs/{job_id}/cancel")
def cancel_job(job_id: str) -> dict:
    cancelled = manager.cancel_job(job_id)
    if not cancelled:
        raise HTTPException(status_code=400, detail="Unable to cancel job")
    return {"cancelled": True}


@app.get("/api/queue")
def queue_status() -> dict:
    return manager.get_queue_snapshot()


@app.get("/api/remote-servers")
def list_remote_servers() -> dict:
    servers = [server.to_dict() for server in manager.list_remote_servers()]
    return {"servers": servers}


@app.post("/api/remote-servers")
def add_remote_server(request: AddRemoteServerRequest) -> dict:
    server = manager.add_remote_server(
        base_url=request.base_url,
        enabled=request.enabled,
        max_parallel_jobs=request.max_parallel_jobs,
    )
    return {"server": server.to_dict()}


frontend_dist = Path(__file__).resolve().parent.parent / "web-ui" / "dist"
if frontend_dist.exists():
    assets_dir = frontend_dist / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    def serve_frontend(full_path: str) -> FileResponse:
        requested = frontend_dist / full_path
        if full_path and requested.exists() and requested.is_file():
            return FileResponse(requested)
        return FileResponse(frontend_dist / "index.html")
