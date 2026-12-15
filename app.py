"""FastAPI application for AI Event Planner - Agent Trio."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterator

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from agents import (
    MODEL,
    EventRequest,
    RefineRequest,
    iter_plan_events,
    iter_refine_events,
    resolve_api_key,
)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="AI Event Planner — Agent Trio",
    description="Mastermind, Workhorse, and Devil's Advocate collaborate with deterministic verification to plan events.",
    version="2.0.0",
)

if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def _sse_stream(events: Iterator[dict[str, Any]]) -> Iterator[str]:
    """Encode structured agent events as Server-Sent Events."""
    for event in events:
        yield f"data: {json.dumps(event)}\n\n"


def _collect_final_result(events: Iterator[dict[str, Any]]) -> dict[str, Any]:
    """Consume an event stream and return the terminal JSON response."""
    final_payload: dict[str, Any] = {}
    for event in events:
        if event.get("type") == "result":
            final_payload = {k: v for k, v in event.items() if k != "type"}
        elif event.get("type") == "error":
            return {"error": event.get("error", "Unknown error"), "log": event.get("log", [])}
    return final_payload


@app.get("/", response_class=HTMLResponse)
def home() -> HTMLResponse:
    """Serve the interactive Agent Trio studio frontend."""
    index_path = STATIC_DIR / "index.html"
    if not index_path.is_file():
        raise HTTPException(status_code=500, detail="Frontend bundle static/index.html not found.")
    return HTMLResponse(index_path.read_text(encoding="utf-8"))


@app.get("/health")
def health() -> dict[str, Any]:
    """Return service readiness and Gemini API configuration status."""
    return {
        "status": "ok",
        "model": MODEL,
        "gemini_configured": resolve_api_key() is not None,
    }


@app.post("/plan")
def create_plan(
    ev: EventRequest,
    x_gemini_api_key: str | None = Header(default=None),
) -> dict[str, Any]:
    """Run the Agent Trio synchronously and return the final verified plan."""
    api_key = resolve_api_key(x_gemini_api_key)
    return _collect_final_result(iter_plan_events(ev, api_key))


@app.post("/plan/stream")
def stream_plan(
    ev: EventRequest,
    x_gemini_api_key: str | None = Header(default=None),
) -> StreamingResponse:
    """Stream live Agent Trio collaboration steps over Server-Sent Events."""
    api_key = resolve_api_key(x_gemini_api_key)
    return StreamingResponse(
        _sse_stream(iter_plan_events(ev, api_key)),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/refine")
def refine_plan(
    req: RefineRequest,
    x_gemini_api_key: str | None = Header(default=None),
) -> dict[str, Any]:
    """Refine an existing plan with a What-If prompt and re-verify it."""
    api_key = resolve_api_key(x_gemini_api_key)
    return _collect_final_result(iter_refine_events(req, api_key))


@app.post("/refine/stream")
def stream_refine_plan(
    req: RefineRequest,
    x_gemini_api_key: str | None = Header(default=None),
) -> StreamingResponse:
    """Stream live plan refinement and Devil's Advocate re-verification."""
    api_key = resolve_api_key(x_gemini_api_key)
    return StreamingResponse(
        _sse_stream(iter_refine_events(req, api_key)),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
