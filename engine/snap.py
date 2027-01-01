from __future__ import annotations

import argparse
import json
import shutil
import time
from pathlib import Path
from typing import Any

from phase1_radar.ingestion.ingest import ingest_documents
from phase1_radar.ingestion.search import search_local_index
from phase2_twin.ipf.ipf_generator import generate_population
from phase2_twin.psychographic.moral_profiler import enrich_agents
from phase3_architect.orchestrator import run_architect
from phase4_simulation.mesa_simulation.run_sim import run_simulation
from phase5_deploy.persona_forge.persona_builder import build_personas_from_file
from phase6_governance.audit.audit_logger import (
    append_audit_event,
    create_audit_event,
    verify_audit_log,
)
from phase6_governance.monitoring.saturation_index import aggregate_saturation
from tools.config import load_config
from tools.utils import write_json

ROOT = Path(__file__).resolve().parent
EVIDENCE_QUERY = "employment eligibility access trust clear information"
EVIDENCE_TOP_K = 3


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


def _relative(path: Path, base: Path) -> str:
    try:
        return path.resolve().relative_to(base.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def evaluate_governance_gate(
    *,
    saturation: dict[str, Any],
    group_gap: float,
    smallest_cohort: int | None,
    config: dict[str, Any],
) -> dict[str, Any]:
    governance = config["governance"]
    minimum_cohort = int(config["privacy"]["minimum_persona_cohort"])
    checks = [
        {
            "id": "saturation_score",
            "label": "Saturation score",
            "value": saturation["score"],
            "limit": float(governance["maximum_saturation_score"]),
            "rule": "below",
            "passed": saturation["score"] < float(governance["maximum_saturation_score"]),
        },
        {
            "id": "maximum_group_outcome_gap",
            "label": "Group outcome gap",
            "value": group_gap,
            "limit": float(governance["maximum_group_outcome_gap"]),
            "rule": "at_most",
            "passed": group_gap <= float(governance["maximum_group_outcome_gap"]),
        },
        {
            "id": "minimum_cohort",
            "label": "Smallest reported cohort",
            "value": smallest_cohort,
            "limit": minimum_cohort,
            "rule": "at_least",
            "passed": smallest_cohort is None or smallest_cohort >= minimum_cohort,
        },
    ]
    thresholds_passed = all(check["passed"] for check in checks)
    return {
        "checks": checks,
        "thresholds_passed": thresholds_passed,
        "maximum_group_outcome_gap": group_gap,
        "saturation_aggregation": saturation["aggregation"],
        "human_approval_required": bool(governance["require_human_approval"]),
        "human_approval_status": "not_requested",
        "real_deployment_authorised": False,
        "status": "pending_human_approval" if thresholds_passed else "blocked_pending_revision",
    }


def run_demo(
    *,
    clean: bool = False,
    output_dir: str | Path = "outputs",
    config_path: str | Path | None = None,
) -> dict[str, Any]:
    started = time.perf_counter()
    config = load_config(config_path)
    seed = int(config["project"]["random_seed"])
    embedding = config["embedding"]
    simulation_config = config["simulation"]
    privacy = config["privacy"]

    output = _path(output_dir)
    if clean:
        clean_outputs(output)
    output.mkdir(parents=True, exist_ok=True)

    evidence = ROOT / "data/raw/demo_documents.jsonl"
    seed_cells = ROOT / "data/seed/population_seed.csv"
    marginals = ROOT / "data/seed/marginals.yaml"
    scenario = ROOT / "data/scenarios/employment_program.yaml"
    config_file = Path(config_path) if config_path else ROOT / "tools/config.yaml"

    radar_dir = output / "radar"
    raw_agents = output / "twin/agents_raw.jsonl"
    agents = output / "twin/agents.jsonl"
    strategy = output / "architect/strategy.json"
    simulation_dir = output / "simulation"
    personas = output / "deploy/personas.json"
    saturation_path = output / "governance/saturation.json"
    audit_log = output / "governance/audit.jsonl"

    radar_result = ingest_documents(
        [evidence],
        radar_dir,
        embedding_backend=embedding["backend"],
        dimension=int(embedding["dimension"]),
        model_name=embedding["model_name"],
        storage_backend=config["storage"]["backend"],
        collection_name=config["storage"]["milvus_collection"],
        mask_pii=bool(privacy["mask_pii"]),
    )
    evidence_context = search_local_index(
        radar_dir / "evidence_index.jsonl", EVIDENCE_QUERY, top_k=EVIDENCE_TOP_K
    )
    write_json({"query": EVIDENCE_QUERY, "top_k": EVIDENCE_TOP_K, "results": evidence_context}, radar_dir / "retrieval.json")
    twin_result = generate_population(
        seed_cells,
        marginals,
        raw_agents,
        random_seed=seed,
        prohibited_fields=privacy["prohibited_fields"],
    )
    enriched_count = enrich_agents(raw_agents, agents, seed=seed)
    architect_result = run_architect(scenario, strategy, evidence=evidence_context)
    if not architect_result["simulation_authorised"]:
        raise RuntimeError("The default scenario failed the risk gate")
    simulation_result = run_simulation(
        agents,
        scenario,
        simulation_dir,
        steps=int(simulation_config["steps"]),
        replications=int(simulation_config["replications"]),
        seed=seed,
        minimum_group_size=int(simulation_config["minimum_group_size"]),
        recommended_exposures=int(simulation_config["maximum_recommended_exposures"]),
    )
    persona_result = build_personas_from_file(
        agents, personas, minimum_cohort_size=int(privacy["minimum_persona_cohort"])
    )
    saturation_result = aggregate_saturation(
        [summary["saturation"] for summary in simulation_result["replication_summaries"]],
        method=config["governance"]["saturation_aggregation"],
        threshold=float(config["governance"]["maximum_saturation_score"]),
    )
    write_json(saturation_result, saturation_path)
    cohort_sizes = [persona["cohort_size"] for persona in persona_result["personas"]]
    governance_gate = evaluate_governance_gate(
        saturation=saturation_result,
        group_gap=simulation_result["maximum_group_outcome_gap"],
        smallest_cohort=min(cohort_sizes) if cohort_sizes else None,
        config=config,
    )
    write_json(governance_gate, output / "governance/gate.json")

    summary = {
        "status": "completed",
        "radar": radar_result,
        "twin": twin_result,
        "agents_enriched": enriched_count,
        "simulation_authorised": architect_result["simulation_authorised"],
        "simulation": {
            key: simulation_result[key]
            for key in (
                "agents",
                "steps",
                "replications",
                "seed",
                "mean_adoption_rate",
                "mean_informed_rate",
                "mean_final_trust",
                "maximum_group_outcome_gap",
            )
        },
        "personas_created": len(persona_result["personas"]),
        "saturation": saturation_result,
        "governance_gate": governance_gate,
        # Paths are relative to the output directory so committed outputs do
        # not leak the machine they were generated on.
        "outputs": {
            name: _relative(path, output)
            for name, path in {
                "evidence_index": radar_dir / "evidence_index.jsonl",
                "agents": agents,
                "strategy": strategy,
                "simulation": simulation_dir / "aggregate_summary.json",
                "personas": personas,
                "saturation": saturation_path,
                "governance_gate": output / "governance/gate.json",
                "audit": audit_log,
            }.items()
        },
    }
    summary_path = output / "demo_summary.json"
    write_json(summary, summary_path)
    audit_event = create_audit_event(
        "demo_pipeline_completed",
        [evidence, seed_cells, marginals, scenario, config_file],
        [summary_path, strategy, personas, saturation_path],
        owner="demo_operator",
        approval_status="not_requested",
        metadata={
            "synthetic_data_only": True,
            "duration_seconds": round(time.perf_counter() - started, 3),
            "status": governance_gate["status"],
            "thresholds_passed": governance_gate["thresholds_passed"],
            "saturation_score": saturation_result["score"],
            "maximum_group_outcome_gap": governance_gate["maximum_group_outcome_gap"],
            "real_deployment_authorised": False,
        },
        base_dir=ROOT,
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
    demo.add_argument("--config", help="Path to a config.yaml (defaults to tools/config.yaml)")

    clean = subparsers.add_parser("clean", help="Remove generated files from the outputs directory")
    clean.add_argument("--output", default="outputs")

    verify = subparsers.add_parser("verify-audit", help="Verify the hash-chained audit log")
    verify.add_argument("--log", default="outputs/governance/audit.jsonl")

    export = subparsers.add_parser("export-dashboard", help="Write dashboard JSON from engine outputs")
    export.add_argument("--output", default="outputs", help="Engine outputs directory to read")
    export.add_argument("--target", default=None, help="Directory to write (defaults to ../app/generated)")
    export.add_argument("--config", help="Path to a config.yaml (defaults to tools/config.yaml)")
    export.add_argument(
        "--check",
        action="store_true",
        help="Do not write; exit 1 if the committed dashboard files do not match these outputs",
    )

    subparsers.add_parser("validate", help="Check that required project files are present")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "demo":
        result = run_demo(clean=args.clean, output_dir=args.output, config_path=args.config)
    elif args.command == "clean":
        result = {"cleaned": str(clean_outputs(args.output))}
    elif args.command == "verify-audit":
        result = verify_audit_log(_path(args.log))
        print(json.dumps(result, indent=2))
        raise SystemExit(0 if result["valid"] else 1)
    elif args.command == "export-dashboard":
        from tools.export_dashboard import check_dashboard, export_dashboard

        if args.check:
            result = check_dashboard(_path(args.output), target_dir=args.target, config_path=args.config)
            print(json.dumps(result, indent=2))
            raise SystemExit(0 if result["in_sync"] else 1)
        result = export_dashboard(_path(args.output), target_dir=args.target, config_path=args.config)
    else:
        result = validate_repository()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
