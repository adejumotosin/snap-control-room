from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from phase3_architect.executive_agents.cultural_agent import CulturalAgent
from phase3_architect.executive_agents.risk_agent import RiskAgent
from phase3_architect.executive_agents.strategy_agent import StrategyAgent
from tools.utils import load_yaml, write_json


def architect_strategy(
    scenario: dict[str, Any], evidence: list[dict[str, Any]] | None = None
) -> dict[str, Any]:
    strategist = StrategyAgent()
    proposal = strategist.propose(str(scenario.get("objective", "")), scenario.get("intervention", {}))
    risk_review = RiskAgent().review(proposal)
    cultural_review = CulturalAgent().review(proposal, scenario.get("context", {}))
    recommendations = risk_review["recommendations"] + cultural_review["recommendations"]
    revised = strategist.revise(proposal, recommendations)
    safe_evidence = [
        {key: item.get(key) for key in ("document_id", "title", "text", "source", "score")}
        for item in (evidence or [])
    ]
    return {
        "proposal": revised,
        "reviews": [risk_review, cultural_review],
        "evidence_context": safe_evidence,
        "evidence_items": len(safe_evidence),
        "human_approval_required": True,
        "simulation_authorised": risk_review["decision"] != "revise",
    }


def run_architect(
    scenario_path: str | Path,
    output_path: str | Path,
    evidence: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    result = architect_strategy(load_yaml(scenario_path), evidence=evidence)
    write_json(result, output_path)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Design and review a SNAP intervention")
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--output", default="outputs/architect/strategy.json")
    args = parser.parse_args()
    result = run_architect(args.scenario, args.output)
    print(json.dumps({"simulation_authorised": result["simulation_authorised"]}, indent=2))


if __name__ == "__main__":
    main()
