from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from snap import run_demo
from tools.utils import read_jsonl


ENGINE_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = ENGINE_ROOT / "outputs"


def _origins() -> list[str]:
    configured = os.getenv("SNAP_ALLOWED_ORIGINS", "")
    if configured.strip():
        return [origin.strip() for origin in configured.split(",") if origin.strip()]
    return [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


app = FastAPI(
    title="SNAP Engine API",
    description="Local API for a governed synthetic-population simulation workspace.",
    version="0.2.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class DemoRunRequest(BaseModel):
    clean: bool = Field(default=True, description="Clear generated SNAP outputs before the run.")


class ScenarioPreviewRequest(BaseModel):
    reach: float = Field(ge=0, le=1)
    clarity: float = Field(ge=0, le=1)
    dosage: float = Field(ge=0, le=1)


def _read_json(relative_path: str) -> dict[str, Any] | list[Any]:
    path = (OUTPUT_ROOT / relative_path).resolve()
    if OUTPUT_ROOT.resolve() not in path.parents:
        raise HTTPException(status_code=400, detail="Invalid output path")
    if not path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Output not found. Run `python snap.py demo --clean` first.",
        )
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=500, detail=f"Invalid generated JSON: {path.name}") from exc
    if not isinstance(value, (dict, list)):
        raise HTTPException(status_code=500, detail="Generated output has an unsupported shape")
    return value


PHASE_OUTPUTS: dict[str, str] = {
    "overview": "demo_summary.json",
    "radar": "radar/retrieval.json",
    "twin": "twin/agents_raw.manifest.json",
    "architect": "architect/strategy.json",
    "simulation": "simulation/aggregate_summary.json",
    "personas": "deploy/personas.json",
    "governance": "governance/saturation.json",
}


@app.get("/")
def root() -> dict[str, str]:
    return {"name": "SNAP Engine API", "status": "ready", "docs": "/docs"}


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "healthy",
        "engine_root": str(ENGINE_ROOT),
        "demo_outputs_ready": (OUTPUT_ROOT / "demo_summary.json").is_file(),
        "mode": "local",
    }


@app.get("/api/phase/{phase}")
def phase_output(
    phase: Literal[
        "overview", "radar", "twin", "architect", "simulation", "personas", "governance"
    ]
) -> dict[str, Any] | list[Any]:
    return _read_json(PHASE_OUTPUTS[phase])


@app.get("/api/twin/sample")
def twin_sample(limit: int = 12) -> dict[str, Any]:
    safe_limit = max(1, min(50, limit))
    path = OUTPUT_ROOT / "twin/agents.jsonl"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Synthetic population output not found")
    agents = []
    for index, agent in enumerate(read_jsonl(path)):
        if index >= safe_limit:
            break
        agents.append(agent)
    return {"synthetic": True, "count": len(agents), "agents": agents}


@app.post("/api/scenario/preview")
def scenario_preview(payload: ScenarioPreviewRequest) -> dict[str, Any]:
    exposure_pressure = min(1.0, payload.reach * 1.25 + payload.dosage * 0.65)
    saturation = round(100 * (0.54 * exposure_pressure + 0.30 * payload.dosage + 0.16), 2)
    adoption = round(min(99.9, 28 + payload.clarity * 45 + payload.reach * 31 - payload.dosage * 7), 2)
    trust = round(min(100, 34 + payload.clarity * 31 - max(0, payload.dosage - 0.45) * 28), 2)
    blocked = saturation >= 70
    return {
        "preview_only": True,
        "adoption_rate": adoption,
        "final_trust": trust,
        "saturation_score": saturation,
        "governance_status": "blocked_pending_revision" if blocked else "pending_human_approval",
        "real_deployment_authorised": False,
    }


@app.post("/api/demo/run")
async def execute_demo(payload: DemoRunRequest) -> dict[str, Any]:
    return await run_in_threadpool(run_demo, clean=payload.clean, output_dir=OUTPUT_ROOT)


def run() -> None:
    import uvicorn

    uvicorn.run("api.main:app", host="127.0.0.1", port=8000, reload=True)


if __name__ == "__main__":
    run()
