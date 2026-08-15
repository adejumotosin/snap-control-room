from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path
from typing import Any

from phase1_radar.ingestion.ingest import ingest_documents
from phase1_radar.ingestion.search import search_local_index
from phase2_twin.ipf.ipf_generator import generate_population
from phase2_twin.psychographic.moral_profiler import enrich_agents
from phase3_architect.orchestrator import run_architect
from phase4_simulation.mesa_simulation.run_sim import run_simulation
from phase5_deploy.persona_forge.persona_builder import build_personas_from_file
from phase6_governance.audit.audit_logger import append_audit_event, create_audit_event
from phase6_governance.monitoring.saturation_index import saturation_from_file
from tools.utils import write_json


ROOT = Path(__file__).resolve().parent


def _path(value: str | Path) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def clean_outputs(output_dir: str | Path = "outputs") -> Path:
    target = _path(output_dir).resolve()
    if target == ROOT or ROOT not in target.parents:
        raise ValueError("Refusing to clean a directory outside the SNAP project")
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True, exist_ok=True)
    (target / ".gitkeep").touch()
    return target


def run_demo(*, clean: bool = False, output_dir: str | Path = "outputs") -> dict[str, Any]:
    output = _path(output_dir)
    if clean:
        clean_outputs(output)
    output.mkdir(parents=True, exist_ok=True)

    evidence = ROOT / "data/raw/demo_documents.jsonl"
    seed_cells = ROOT / "data/seed/population_seed.csv"
    marginals = ROOT / "data/seed/marginals.yaml"
    scenario = ROOT / "data/scenarios/employment_program.yaml"

    radar_dir = output / "radar"
    raw_agents = output / "twin/agents_raw.jsonl"
    agents = output / "twin/agents.jsonl"
    strategy = output / "architect/strategy.json"
    simulation_dir = output / "simulation"
    personas = output / "deploy/personas.json"
    saturation = output / "governance/saturation.json"
    audit_log = output / "governance/audit.jsonl"

    radar_result = ingest_documents([evidence], radar_dir)
    evidence_context = search_local_index(
        radar_dir / "evidence_index.jsonl",
        "employment eligibility access trust clear information",
        top_k=3,
    )
    write_json(evidence_context, radar_dir / "retrieval.json")
    twin_result = generate_population(seed_cells, marginals, raw_agents)
    enriched_count = enrich_agents(raw_agents, agents)
    architect_result = run_architect(scenario, strategy, evidence=evidence_context)
    if not architect_result["simulation_authorised"]:
        raise RuntimeError("The default scenario failed the risk gate")
    simulation_result = run_simulation(agents, scenario, simulation_dir)
    persona_result = build_personas_from_file(agents, personas)
    first_states = simulation_dir / "replication_001/agent_states.jsonl"
    saturation_result = saturation_from_file(first_states, saturation)
    group_gap = simulation_result["maximum_group_outcome_gap"]
    thresholds_passed = saturation_result["score"] < 70 and group_gap <= 0.25
    governance_gate = {
        "thresholds_passed": thresholds_passed,
        "maximum_group_outcome_gap": group_gap,
        "real_deployment_authorised": False,
        "status": "pending_human_approval" if thresholds_passed else "blocked_pending_revision",
    }

    summary = {
        "status": "completed",
        "radar": radar_result,
        "twin": twin_result,
        "agents_enriched": enriched_count,
        "simulation_authorised": architect_result["simulation_authorised"],
        "simulation": {
            key: simulation_result[key]
            for key in ("agents", "steps", "replications", "mean_adoption_rate", "mean_final_trust", "maximum_group_outcome_gap")
        },
        "personas_created": len(persona_result["personas"]),
        "saturation": saturation_result,
        "governance_gate": governance_gate,
        "outputs": {
            "evidence_index": str(radar_dir / "evidence_index.jsonl"),
            "agents": str(agents),
            "strategy": str(strategy),
            "simulation": str(simulation_dir / "aggregate_summary.json"),
            "personas": str(personas),
            "saturation": str(saturation),
            "audit": str(audit_log),
        },
    }
    summary_path = output / "demo_summary.json"
    write_json(summary, summary_path)
    audit_event = create_audit_event(
        "demo_pipeline_completed",
        [evidence, seed_cells, marginals, scenario],
        [summary_path, strategy, personas, saturation],
        owner="demo_operator",
        approval_status="not_requested",
        metadata={"synthetic_data_only": True, **governance_gate},
    )
    append_audit_event(audit_event, audit_log)
    return summary


def validate_repository() -> dict[str, Any]:
    required = [
        "README.md",
        "docker-compose.yml",
        "tools/config.yaml",
        "phase1_radar/ingestion/ingest.py",
        "phase2_twin/ipf/ipf_generator.R",
        "phase2_twin/ipf/ipf_generator.py",
        "phase2_twin/agents_schema.yaml",
        "phase3_architect/orchestrator.py",
        "phase4_simulation/mesa_simulation/run_sim.py",
        "phase5_deploy/persona_forge/persona_builder.py",
        "phase6_governance/monitoring/saturation_index.py",
        "phase6_governance/audit/audit_schema.yaml",
    ]
    missing = [path for path in required if not (ROOT / path).is_file()]
    return {"valid": not missing, "required_files": len(required), "missing": missing}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="snap", description="SNAP synthetic population toolkit")
    subparsers = parser.add_subparsers(dest="command", required=True)

    demo = subparsers.add_parser("demo", help="Run all six phases using synthetic data")
    demo.add_argument("--clean", action="store_true", help="Clear the selected outputs directory first")
    demo.add_argument("--output", default="outputs")

    clean = subparsers.add_parser("clean", help="Remove generated files from the outputs directory")
    clean.add_argument("--output", default="outputs")

    subparsers.add_parser("validate", help="Check that required project files are present")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "demo":
        result = run_demo(clean=args.clean, output_dir=args.output)
    elif args.command == "clean":
        result = {"cleaned": str(clean_outputs(args.output))}
    else:
        result = validate_repository()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
