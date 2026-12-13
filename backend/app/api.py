"""FastAPI app. Run with:  uvicorn app.api:app --reload  (from backend/)

Run endpoints stream newline-delimited JSON so the UI can show live progress:
  {"event": "started", "thread_id": ...}
  {"event": "progress", "node": "fetch_postings", "message": "..."}   (one per node)
  {"event": "awaiting_input", "interrupt": {...}}  or  {"event": "complete", "brief": {...}, "markdown": "..."}
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Iterator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .config import REPO_ROOT, get_settings
from .service import ScoutService

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

settings = get_settings()
service = ScoutService(settings)
app = FastAPI(title="Talent Market Scout", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.frontend_origin.split(",") if o.strip()],
    allow_methods=["*"], allow_headers=["*"],
)


class StartRun(BaseModel):
    request: str = Field(..., min_length=1, max_length=500, examples=["Data Analyst, Bangalore"])
    user_id: str = Field("default", max_length=80)
    require_plan_approval: bool = False


class ResumeRun(BaseModel):
    value: Any = Field(..., description="Answers (list/str) for a clarification, or {action, plan} for a plan review.")


def _ndjson(events: Iterator[dict]) -> StreamingResponse:
    def gen():
        for e in events:
            yield json.dumps(e, default=str) + "\n"
    return StreamingResponse(gen(), media_type="application/x-ndjson")


@app.get("/api/health")
def health():
    return {"ok": True, "config_problems": service.config_problems(), "model": settings.groq_model,
            "demo": getattr(service, "demo", False)}


@app.post("/api/runs")
def start_run(body: StartRun):
    if problems := service.config_problems():
        raise HTTPException(503, detail=" ".join(problems))
    return _ndjson(service.start(body.request.strip(), body.user_id, body.require_plan_approval))


@app.post("/api/runs/{thread_id}/resume")
def resume_run(thread_id: str, body: ResumeRun):
    snap = service.snapshot(thread_id)
    if snap["event"] != "awaiting_input":
        raise HTTPException(409, detail="This run is not waiting for input.")
    return _ndjson(service.resume(thread_id, body.value))


@app.get("/api/runs/{thread_id}")
def get_run(thread_id: str):
    return service.snapshot(thread_id)


@app.get("/api/preferences/{user_id}")
def get_preferences(user_id: str):
    return service.preferences(user_id)


@app.get("/api/graph")
def graph_mermaid():
    return {"mermaid": service.graph.get_graph().draw_mermaid()}


# Serve the built frontend (frontend/dist) from the same origin when it exists, so a single
# service can be deployed.
_dist = REPO_ROOT / "frontend" / "dist"
if _dist.exists():
    app.mount("/assets", StaticFiles(directory=_dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        f = _dist / path
        return FileResponse(f if path and f.is_file() and Path(f).resolve().is_relative_to(_dist.resolve()) else _dist / "index.html")
