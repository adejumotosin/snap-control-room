"""Build the dashboard's data files from real engine outputs.

The dashboard used to ship hand-typed numbers that had drifted from what the
engine produced. This module is now the only way data reaches the UI:

* ``app/generated/dashboard.json``      - every figure the dashboard shows
* ``app/generated/scenario-grid.json``  - real engine runs on a reach x clarity
                                          x dosage grid, for the hosted preview

Everything except the top-level ``run`` block (timestamps, duration, audit
trail) is deterministic, so ``tests/test_dashboard_export.py`` and CI can
regenerate it and fail when the committed files no longer match the engine.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from phase1_radar.ingestion.search import search_local_index
from phase3_architect.executive_agents.risk_agent import RISK_RULES
from phase4_simulation.mesa_simulation.messages import resolve_messages, rotation_for
from phase4_simulation.scenario_preview import preview_scenario
from phase6_governance.audit.audit_logger import verify_audit_log
from tools.config import load_config
from tools.utils import load_yaml, read_jsonl

ENGINE_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TARGET = ENGINE_ROOT.parent / "app" / "generated"
SCHEMA_VERSION = 1
GRID_AXIS = [round(index / 10, 1) for index in range(11)]
VOLATILE_KEYS = ("run",)

FIELD_LABELS = {
    "age_group": "Age group",
    "location": "Location",
    "income_group": "Income group",
    "employment": "Employment",
}


def _label(value: str) -> str:
    """'self_employed' -> 'Self-employed', '18-24' -> '18–24', 'care' -> 'Care'."""
    text = str(value).replace("_", "-")
    if text[:1].isdigit():
        return text.replace("-", "–")
    return text[:1].upper() + text[1:]


def _persona_name(segment: dict[str, str], fields: list[str]) -> str:
    return " / ".join(_label(segment[field]) for field in fields)


def _read_json(path: Path) -> Any:
    if not path.is_file():
        raise FileNotFoundError(f"{path} is missing. Run `python snap.py demo --clean` first.")
    return json.loads(path.read_text(encoding="utf-8"))


def _version() -> str:
    return (ENGINE_ROOT.parent / "VERSION").read_text(encoding="utf-8").strip()


def _percent(value: float, digits: int = 2) -> float:
    return round(100 * float(value), digits)


def _radar(outputs: Path) -> dict[str, Any]:
    manifest = _read_json(outputs / "radar/ingestion_manifest.json")
    retrieval = _read_json(outputs / "radar/retrieval.json")
    index = outputs / "radar/evidence_index.jsonl"
    all_ranked = search_local_index(index, retrieval["query"], top_k=max(1, manifest["chunks_stored"]))
    retrieved_ids = {item["id"] for item in retrieval["results"]}
    return {
        "query": retrieval["query"],
        "topK": retrieval["top_k"],
        "documentsReceived": manifest["documents_received"],
        "documentsUnique": manifest.get("documents_unique", manifest["documents_received"]),
        "chunksStored": manifest["chunks_stored"],
        "embeddingBackend": manifest["embedding_backend"],
        "embeddingDimension": manifest["embedding_dimension"],
        "storageBackend": manifest["storage_backend"],
        "graphChunksStored": manifest["graph_chunks_stored"],
        "records": [
            {
                "id": item["document_id"],
                "chunkId": item["id"],
                "title": item["title"],
                "excerpt": item["text"],
                "source": item["source"],
                "score": item["score"],
                "tags": item.get("tags", []),
                "usedInStrategy": item["id"] in retrieved_ids,
            }
            for item in all_ranked
        ],
    }


def _twin(outputs: Path) -> dict[str, Any]:
    manifest = _read_json(outputs / "twin/agents_raw.manifest.json")
    agents = list(read_jsonl(outputs / "twin/agents.jsonl"))
    marginals = load_yaml(ENGINE_ROOT / "data/seed/marginals.yaml")["marginals"]
    distributions = []
    for field, targets in marginals.items():
        counts = Counter(str(agent.get(field)) for agent in agents)
        total_target = sum(float(value) for value in targets.values())
        distributions.append(
            {
                "field": field,
                "label": FIELD_LABELS.get(field, _label(field)),
                "values": [
                    {
                        "name": _label(category),
                        "target": _percent(float(share) / total_target, 1),
                        "actual": _percent(counts.get(str(category), 0) / len(agents), 1),
                    }
                    for category, share in targets.items()
                ],
            }
        )
    dimensions = sorted({key for agent in agents for key in agent.get("moral_profile", {})})
    value_profile = [
        {
            "name": _label(dimension),
            "value": _percent(sum(agent["moral_profile"][dimension] for agent in agents) / len(agents), 1),
        }
        for dimension in dimensions
    ]
    return {
        "converged": manifest["converged"],
        "iterations": manifest["iterations"],
        "maximumMarginalError": manifest["maximum_marginal_error"],
        "tolerance": manifest["tolerance"],
        "seedCells": manifest["seed_cells"],
        "marginalFields": len(manifest.get("marginal_fields", marginals)),
        "populationSize": manifest["population_size"],
        "distributions": distributions,
        "valueProfile": sorted(value_profile, key=lambda item: -item["value"]),
    }


def _architect(outputs: Path) -> dict[str, Any]:
    strategy = _read_json(outputs / "architect/strategy.json")
    proposal = strategy["proposal"]
    intervention = proposal["intervention"]
    return {
        "objective": proposal["objective"],
        "hypothesis": proposal["hypothesis"],
        "intervention": {
            "name": intervention["name"],
            "reach": intervention["reach"],
            "clarity": intervention["clarity"],
            "dosage": intervention["dosage"],
        },
        "messages": [
            {"id": variant.id, "name": variant.name, "summary": variant.summary, "share": variant.share}
            for variant in resolve_messages(intervention)
        ],
        "messageRotation": rotation_for(intervention),
        "guardrails": [_label(item) for item in proposal["guardrails"]],
        "recommendations": proposal.get("review_recommendations", []),
        "simulationAuthorised": strategy["simulation_authorised"],
        "humanApprovalRequired": strategy["human_approval_required"],
        "reviews": [
            {
                "reviewer": f"{_label(review['reviewer'])} agent",
                "decision": _label(review["decision"].replace("_", " ")),
                "passed": review["decision"] != "revise",
                "risks": review.get("risks", []),
                "recommendations": review.get("recommendations", []),
            }
            for review in strategy["reviews"]
        ],
        "evidence": [
            {"id": item["document_id"], "title": item["title"], "score": item["score"]}
            for item in strategy["evidence_context"]
        ],
    }


def _simulation(outputs: Path) -> dict[str, Any]:
    aggregate = _read_json(outputs / "simulation/aggregate_summary.json")
    return {
        "agents": aggregate["agents"],
        "steps": aggregate["steps"],
        "replications": aggregate["replications"],
        "seed": aggregate["seed"],
        "intervention": aggregate["intervention"],
        "meanAdoption": _percent(aggregate["mean_adoption_rate"]),
        "minAdoption": _percent(aggregate["min_adoption_rate"]),
        "maxAdoption": _percent(aggregate["max_adoption_rate"]),
        "meanInformed": _percent(aggregate["mean_informed_rate"]),
        "meanTrust": _percent(aggregate["mean_final_trust"]),
        "groupGap": _percent(aggregate["maximum_group_outcome_gap"]),
        "messageRotation": aggregate.get("message_rotation", "round_robin"),
        "messageMix": [
            {
                "id": message["id"],
                "name": message["name"],
                "share": _percent(aggregate.get("message_mix", {}).get(message["id"], 0.0), 1),
            }
            for message in aggregate.get("messages", [{"id": "default", "name": "Single message"}])
        ],
        "timeline": [
            {
                "step": row["step"],
                "adoption": _percent(row["adoption_rate"], 1),
                "informed": _percent(row["informed_rate"], 1),
                "trust": _percent(row["mean_trust"], 1),
                "fatigue": _percent(row["mean_fatigue"], 1),
                "exposures": round(row["mean_exposures"], 2),
            }
            for row in aggregate["timeline"]
        ],
        "runs": [
            {
                "replication": summary["replication"],
                "seed": summary["seed"],
                "adoption": _percent(summary["overall"]["adoption_rate"]),
                "trust": _percent(summary["overall"]["mean_trust"]),
                "saturation": summary["saturation"]["score"],
            }
            for summary in aggregate["replication_summaries"]
        ],
    }


def _age_mix(age_mix: dict[str, int]) -> str:
    total = sum(age_mix.values())
    top, count = max(age_mix.items(), key=lambda item: (item[1], item[0]))
    return f"{_label(top)} largest ({round(100 * count / total)}%)"


def _personas(outputs: Path) -> dict[str, Any]:
    data = _read_json(outputs / "deploy/personas.json")
    personas = sorted(data["personas"], key=lambda item: -item["cohort_size"])
    return {
        "minimumCohort": data["minimum_cohort_size"],
        "suppressedAgents": data["suppressed_agents"],
        "cohortFields": [FIELD_LABELS.get(field, field) for field in data["cohort_fields"]],
        "items": [
            {
                "id": f"P-{index:02d}",
                "personaId": persona["persona_id"],
                "name": _persona_name(persona["segment"], data["cohort_fields"]),
                "cohortSize": persona["cohort_size"],
                "primaryNeed": _label(persona["primary_information_need"]),
                "dominantValue": _label(
                    max(persona["average_value_profile"], key=persona["average_value_profile"].get)
                ),
                "ageMix": _age_mix(persona["age_mix"]),
            }
            for index, persona in enumerate(personas, start=1)
        ],
    }


def _governance(outputs: Path, config: dict[str, Any]) -> dict[str, Any]:
    saturation = _read_json(outputs / "governance/saturation.json")
    gate = _read_json(outputs / "governance/gate.json")
    components = saturation["components"]
    return {
        "status": gate["status"],
        "thresholdsPassed": gate["thresholds_passed"],
        "realDeploymentAuthorised": gate["real_deployment_authorised"],
        "failedChecks": gate.get("failed_checks", []),
        "recommendedAction": gate.get("recommended_action", saturation["recommended_action"]),
        "humanApprovalStatus": gate["human_approval_status"],
        "checks": gate["checks"],
        "saturation": {
            "score": saturation["score"],
            "level": saturation["level"],
            "aggregation": saturation["aggregation"],
            "threshold": saturation["threshold"],
            "replicationScores": saturation["replication_scores"],
            "minScore": saturation["min_score"],
            "maxScore": saturation["max_score"],
            "recommendedAction": saturation["recommended_action"],
            "recommendedExposures": int(config["simulation"]["maximum_recommended_exposures"]),
            "availableMessages": len(
                _read_json(outputs / "simulation/aggregate_summary.json").get("messages", [None])
            ),
            "components": {
                "meanExposures": components["mean_exposures"],
                "frequencyPressure": _percent(components["frequency_pressure"], 1),
                "meanFatigue": _percent(components["mean_fatigue"], 1),
                "messageConcentration": _percent(components["message_concentration"], 1),
            },
        },
    }


def _run_block(outputs: Path) -> dict[str, Any]:
    audit_path = outputs / "governance/audit.jsonl"
    events = list(read_jsonl(audit_path)) if audit_path.is_file() else []
    verification = verify_audit_log(audit_path)
    latest = events[-1] if events else {}
    return {
        "generatedAt": latest.get("timestamp_utc"),
        "durationSeconds": latest.get("metadata", {}).get("duration_seconds"),
        "runId": latest.get("audit_id"),
        "audit": {
            "valid": verification["valid"],
            "events": verification["events"],
            "headHash": verification.get("head_hash"),
            "latest": [
                {
                    "timestamp": event["timestamp_utc"],
                    "eventType": event["event_type"],
                    "status": event.get("metadata", {}).get("status", event["approval_status"]),
                    "inputs": len(event.get("inputs", [])),
                    "outputs": len(event.get("outputs", [])),
                    "hash": str(event.get("event_hash", ""))[:12],
                }
                for event in reversed(events[-5:])
            ],
        },
    }


def build_dashboard(outputs: Path, config: dict[str, Any]) -> dict[str, Any]:
    return {
        "schemaVersion": SCHEMA_VERSION,
        "version": _version(),
        "run": _run_block(outputs),
        "radar": _radar(outputs),
        "twin": _twin(outputs),
        "architect": _architect(outputs),
        "simulation": _simulation(outputs),
        "personas": _personas(outputs),
        "governance": _governance(outputs, config),
    }


def grid_points() -> list[tuple[float, float, float]]:
    """(reach, clarity, dosage) in the same order as the flattened grid arrays."""
    return [(reach, clarity, dosage) for reach in GRID_AXIS for clarity in GRID_AXIS for dosage in GRID_AXIS]


def grid_point(outputs: Path, config: dict[str, Any], reach: float, clarity: float, dosage: float) -> dict[str, float]:
    preview = preview_scenario(
        outputs / "twin/agents.jsonl",
        ENGINE_ROOT / "data/scenarios/employment_program.yaml",
        reach=reach,
        clarity=clarity,
        dosage=dosage,
        config=config,
    )
    return {
        "adoption": preview["adoption_rate"],
        "informed": preview["informed_rate"],
        "trust": preview["final_trust"],
        "saturation": preview["saturation_score"],
        "groupGap": preview["maximum_group_outcome_gap"],
        "exposures": preview["mean_exposures"],
    }


def build_scenario_grid(outputs: Path, config: dict[str, Any]) -> dict[str, Any]:
    fields: dict[str, list[float]] = {
        "adoption": [],
        "informed": [],
        "trust": [],
        "saturation": [],
        "groupGap": [],
        "exposures": [],
    }
    for reach, clarity, dosage in grid_points():
        point = grid_point(outputs, config, reach, clarity, dosage)
        for key, values in fields.items():
            values.append(point[key])
    governance = config["governance"]
    return {
        "schemaVersion": SCHEMA_VERSION,
        "version": _version(),
        "method": "trilinear interpolation of real engine runs",
        "axis": GRID_AXIS,
        "order": ["reach", "clarity", "dosage"],
        "engine": {
            "agents": sum(1 for _ in read_jsonl(outputs / "twin/agents.jsonl")),
            "steps": int(config["simulation"]["steps"]),
            "replications": int(config["simulation"]["replications"]),
            "seed": int(config["project"]["random_seed"]),
            "runs": len(GRID_AXIS) ** 3,
        },
        "thresholds": {
            "maximumSaturation": float(governance["maximum_saturation_score"]),
            "maximumGroupGap": _percent(governance["maximum_group_outcome_gap"]),
            "maximumMeanExposures": float(config["simulation"]["maximum_recommended_exposures"]),
        },
        "riskRules": {
            "maximumReach": RISK_RULES["maximum_reach"],
            "maximumDosage": RISK_RULES["maximum_dosage"],
            "minimumClarity": RISK_RULES["minimum_clarity"],
        },
        "fields": fields,
    }


def write_pretty(value: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def write_compact(value: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")


def strip_volatile(value: dict[str, Any]) -> dict[str, Any]:
    return {key: item for key, item in value.items() if key not in VOLATILE_KEYS}


def export_dashboard(
    outputs: str | Path,
    *,
    target_dir: str | Path | None = None,
    config_path: str | Path | None = None,
    include_grid: bool = True,
) -> dict[str, Any]:
    outputs_path = Path(outputs)
    target = Path(target_dir) if target_dir else DEFAULT_TARGET
    config = load_config(config_path)
    dashboard = build_dashboard(outputs_path, config)
    write_pretty(dashboard, target / "dashboard.json")
    written = [str(target / "dashboard.json")]
    if include_grid:
        write_compact(build_scenario_grid(outputs_path, config), target / "scenario-grid.json")
        written.append(str(target / "scenario-grid.json"))
    return {"written": written, "status": dashboard["governance"]["status"]}


def check_dashboard(
    outputs: str | Path,
    *,
    target_dir: str | Path | None = None,
    config_path: str | Path | None = None,
    include_grid: bool = True,
    grid_samples: list[tuple[float, float, float]] | None = None,
) -> dict[str, Any]:
    """Compare committed dashboard files with what ``outputs`` produces.

    With ``grid_samples`` only those grid points are re-run (fast, for unit
    tests); otherwise the full grid is rebuilt (CI).
    """
    outputs_path = Path(outputs)
    target = Path(target_dir) if target_dir else DEFAULT_TARGET
    config = load_config(config_path)
    problems: list[str] = []

    committed = _read_json(target / "dashboard.json")
    fresh = build_dashboard(outputs_path, config)
    if strip_volatile(committed) != strip_volatile(fresh):
        sections = sorted(
            key
            for key in set(committed) | set(fresh)
            if key not in VOLATILE_KEYS and committed.get(key) != fresh.get(key)
        )
        problems.append(f"dashboard.json differs from engine outputs in: {', '.join(sections)}")

    if include_grid:
        committed_grid = _read_json(target / "scenario-grid.json")
        if grid_samples is None:
            if committed_grid != build_scenario_grid(outputs_path, config):
                problems.append("scenario-grid.json differs from a fresh engine grid")
        else:
            points = grid_points()
            for sample in grid_samples:
                index = points.index(sample)
                expected = grid_point(outputs_path, config, *sample)
                actual = {key: committed_grid["fields"][key][index] for key in expected}
                if actual != expected:
                    problems.append(f"scenario-grid.json point {sample} is stale: {actual} != {expected}")
    return {"in_sync": not problems, "problems": problems}
