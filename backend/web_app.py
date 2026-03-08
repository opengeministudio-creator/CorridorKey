from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .web_job_engine import WebJobEngine

app = FastAPI(title="CorridorKey Web API", version="0.1.0")
engine = WebJobEngine()


class SubmitJobRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=1000)


@app.on_event("startup")
def startup() -> None:
    engine.start()


@app.on_event("shutdown")
def shutdown() -> None:
    engine.stop()


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/jobs")
def list_jobs() -> dict[str, list[dict]]:
    return {"jobs": [job.__dict__ for job in engine.list_jobs()]}


@app.post("/api/jobs")
def submit_job(body: SubmitJobRequest) -> dict:
    job = engine.submit(body.prompt)
    return {"job": job.__dict__}


@app.post("/api/jobs/{job_id}/cancel")
def cancel_job(job_id: str) -> dict[str, bool]:
    cancelled = engine.cancel(job_id)
    if not cancelled:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"cancelled": True}
