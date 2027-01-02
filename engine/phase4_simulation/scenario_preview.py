"""Scenario preview backed by the real simulation engine.

Used by the local FastAPI ``/api/scenario/preview`` endpoint (one real run per
request) and by ``tools.export_dashboard`` to precompute the grid that the
hosted dashboard interpolates. There is no separate shortcut formula any more.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from phase3_architect.executive_agents.risk_agent import RiskAgent
from phase4_simulation.mesa_simulation.run_sim import run_simulation
from phase6_governance.gate import gate_checks
from phase6_governance.monitoring.saturation_index import aggregate_saturation


def preview_scenario(
    agents_path: str | Path,
    scenario_path: str | Path,
    *,
    reach: float,
    clarity: float,
    dosage: float,
    config: dict[str, Any],
    replications: int | None = None,
) -> dict[str, Any]:
    for name, value in (("reach", reach), ("clarity", clarity), ("dosage", dosage)):
        if not 0 <= value <= 1:
            raise ValueError(f"{name} must be between 0 and 1")
    simulation = config["simulation"]
    governance = config["governance"]
    override = {"reach": reach, "clarity": clarity, "dosage": dosage}
    result = run_simulation(
        agents_path,
        scenario_path,
        "unused",
        steps=int(simulation["steps"]),
        replications=int(replications or simulation["replications"]),
        seed=int(config["project"]["random_seed"]),
        minimum_group_size=int(simulation["minimum_group_size"]),
        recommended_exposures=int(simulation["maximum_recommended_exposures"]),
        intervention_override=override,
        write_outputs=False,
    )
    saturation = aggregate_saturation(
        [summary["saturation"] for summary in result["replication_summaries"]],
        method=governance["saturation_aggregation"],
        threshold=float(governance["maximum_saturation_score"]),
    )
    risk = RiskAgent().review({"intervention": override, "guardrails": ["supplied"]})
    mean_exposures = float(saturation["components"]["mean_exposures"])
    checks = gate_checks(
        saturation_score=saturation["score"],
        group_gap=result["maximum_group_outcome_gap"],
        mean_exposures=mean_exposures,
        smallest_cohort=None,
        config=config,
        include_cohort=False,
    )
    if risk["decision"] == "revise":
        status = "blocked_by_risk_review"
    elif all(check["passed"] for check in checks):
        status = "pending_human_approval"
    else:
        status = "blocked_pending_revision"
    return {
        "preview_only": True,
        "method": "engine_run",
        "inputs": override,
        "agents": result["agents"],
        "steps": result["steps"],
        "replications": result["replications"],
        "seed": result["seed"],
        "adoption_rate": round(100 * result["mean_adoption_rate"], 2),
        "informed_rate": round(100 * result["mean_informed_rate"], 2),
        "final_trust": round(100 * result["mean_final_trust"], 2),
        "saturation_score": saturation["score"],
        "saturation_range": [saturation["min_score"], saturation["max_score"]],
        "maximum_group_outcome_gap": round(100 * result["maximum_group_outcome_gap"], 2),
        "mean_exposures": round(mean_exposures, 2),
        "failed_checks": [check["id"] for check in checks if not check["passed"]],
        "risk_review": {"decision": risk["decision"], "risks": risk["risks"]},
        "governance_status": status,
        "real_deployment_authorised": False,
    }
