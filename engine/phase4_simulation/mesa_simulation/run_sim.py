from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Any

from phase4_simulation.analysis.summarize import summarize_agents
from phase4_simulation.mesa_simulation.agents import SimulationAgent
from tools.utils import load_yaml, read_jsonl, write_json, write_jsonl


def simulate_once(
    records: list[dict[str, Any]],
    intervention: dict[str, Any],
    *,
    steps: int = 12,
    seed: int = 42,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    if steps <= 0:
        raise ValueError("steps must be positive")
    rng = random.Random(seed)
    agents = [SimulationAgent.from_record(record) for record in records]
    events: list[dict[str, Any]] = []
    reach = max(0.0, min(1.0, float(intervention.get("reach", 0.5))))
    for step in range(1, steps + 1):
        indices = list(range(len(agents)))
        rng.shuffle(indices)
        for index in indices:
            agent = agents[index]
            if rng.random() > reach:
                continue
            event = agent.respond(intervention, rng.random(), step)
            events.append({"agent_id": agent.agent_id, **event})
    return [agent.snapshot() for agent in agents], events


def run_simulation(
    agents_path: str | Path,
    scenario_path: str | Path,
    output_dir: str | Path,
    *,
    steps: int = 12,
    replications: int = 5,
    seed: int = 42,
) -> dict[str, Any]:
    if replications <= 0:
        raise ValueError("replications must be positive")
    records = list(read_jsonl(agents_path))
    if not records:
        raise ValueError("No agents were supplied")
    scenario = load_yaml(scenario_path)
    intervention = scenario.get("intervention", {})
    target_dir = Path(output_dir)
    summaries: list[dict[str, Any]] = []
    for replication in range(replications):
        states, events = simulate_once(
            records,
            intervention,
            steps=steps,
            seed=seed + replication,
        )
        replication_dir = target_dir / f"replication_{replication + 1:03d}"
        write_jsonl(states, replication_dir / "agent_states.jsonl")
        write_jsonl(events, replication_dir / "events.jsonl")
        summary = summarize_agents(states, minimum_group_size=5)
        summary["replication"] = replication + 1
        write_json(summary, replication_dir / "summary.json")
        summaries.append(summary)

    adoption_rates = [summary["overall"]["adoption_rate"] for summary in summaries]
    trust_means = [summary["overall"]["mean_trust"] for summary in summaries]
    group_gaps = [summary["maximum_group_outcome_gap"] for summary in summaries]
    aggregate = {
        "scenario": scenario.get("intervention", {}).get("name", "unnamed"),
        "agents": len(records),
        "steps": steps,
        "replications": replications,
        "mean_adoption_rate": round(sum(adoption_rates) / len(adoption_rates), 6),
        "min_adoption_rate": min(adoption_rates),
        "max_adoption_rate": max(adoption_rates),
        "mean_final_trust": round(sum(trust_means) / len(trust_means), 6),
        "maximum_group_outcome_gap": max(group_gaps),
        "replication_summaries": summaries,
    }
    write_json(aggregate, target_dir / "aggregate_summary.json")
    return aggregate


def main() -> None:
    parser = argparse.ArgumentParser(description="Run SNAP agent-based simulations")
    parser.add_argument("--agents", required=True)
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--output", default="outputs/simulation")
    parser.add_argument("--steps", type=int, default=12)
    parser.add_argument("--replications", type=int, default=5)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    print(json.dumps(run_simulation(args.agents, args.scenario, args.output, steps=args.steps, replications=args.replications, seed=args.seed), indent=2))


if __name__ == "__main__":
    main()
