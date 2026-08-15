from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path
from typing import Any

from tools.utils import clamp, read_jsonl, write_jsonl


DIMENSIONS = ("care", "fairness", "loyalty", "authority", "sanctity", "liberty")


def _rng_for_agent(agent_id: str, seed: int) -> random.Random:
    digest = hashlib.sha256(f"{seed}:{agent_id}".encode("utf-8")).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def create_synthetic_profile(agent: dict[str, Any], *, seed: int = 42) -> dict[str, float]:
    """Create bounded demo traits without claiming to infer a real person's morals."""
    rng = _rng_for_agent(str(agent["agent_id"]), seed)
    baseline = {dimension: 0.35 + rng.random() * 0.30 for dimension in DIMENSIONS}
    if agent.get("income_group") == "low":
        baseline["care"] += 0.08
        baseline["fairness"] += 0.08
    if agent.get("employment") in {"student", "unemployed"}:
        baseline["liberty"] += 0.05
    if agent.get("location") == "Rural":
        baseline["loyalty"] += 0.05
    return {key: round(clamp(value), 4) for key, value in baseline.items()}


def enrich_agents(input_path: str | Path, output_path: str | Path, *, seed: int = 42) -> int:
    output = []
    for agent in read_jsonl(input_path):
        output.append(
            {
                **agent,
                "moral_profile": create_synthetic_profile(agent, seed=seed),
                "profile_provenance": "synthetic_demo_not_individual_inference",
                "concerns": _synthetic_concerns(agent),
                "trust": round(0.35 + _rng_for_agent(str(agent["agent_id"]), seed + 1).random() * 0.45, 4),
            }
        )
    return write_jsonl(output, output_path)


def _synthetic_concerns(agent: dict[str, Any]) -> dict[str, float]:
    concerns = {"employment": 0.45, "affordability": 0.35, "access": 0.30}
    if agent.get("employment") == "unemployed":
        concerns["employment"] += 0.35
    if agent.get("income_group") == "low":
        concerns["affordability"] += 0.30
    if agent.get("location") == "Rural":
        concerns["access"] += 0.25
    return {key: round(clamp(value), 4) for key, value in concerns.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description="Add explicitly synthetic demo profiles")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", default="outputs/twin/agents.jsonl")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    print(json.dumps({"agents_enriched": enrich_agents(args.input, args.output, seed=args.seed)}, indent=2))


if __name__ == "__main__":
    main()

