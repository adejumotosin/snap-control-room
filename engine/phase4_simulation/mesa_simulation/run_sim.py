from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Any

from phase4_simulation.analysis.summarize import summarize_agents
from phase4_simulation.mesa_simulation.agents import SimulationAgent
from phase4_simulation.mesa_simulation.messages import (
    MessageScheduler,
    resolve_messages,
    rotation_for,
)
from phase6_governance.monitoring.saturation_index import calculate_saturation_index
from tools.utils import load_yaml, read_jsonl, write_json, write_jsonl

# Comprehension thresholds follow a Beta(4, 4) distribution rescaled to
# [0.2, 1.0]: most agents need moderately clear material, a few understand
# almost anything, and a few need very clear material. The informed share is
# therefore an S-shaped function of clarity rather than a step.
THRESHOLD_LOW = 0.2
THRESHOLD_HIGH = 1.0
THRESHOLD_SHAPE = 4.0


def _draw_threshold(rng: random.Random) -> float:
    draw = rng.betavariate(THRESHOLD_SHAPE, THRESHOLD_SHAPE)
    return THRESHOLD_LOW + (THRESHOLD_HIGH - THRESHOLD_LOW) * draw


def _step_metrics(step: int, agents: list[SimulationAgent]) -> dict[str, Any]:
    count = len(agents)
    return {
        "step": step,
        "adoption_rate": round(sum(agent.adopted for agent in agents) / count, 6),
        "informed_rate": round(sum(agent.informed for agent in agents) / count, 6),
        "mean_trust": round(sum(agent.trust for agent in agents) / count, 6),
        "mean_fatigue": round(sum(agent.fatigue for agent in agents) / count, 6),
        "mean_exposures": round(sum(agent.exposures for agent in agents) / count, 6),
    }


def simulate_replication(
    records: list[dict[str, Any]],
    intervention: dict[str, Any],
    *,
    steps: int = 12,
    seed: int = 42,
) -> dict[str, Any]:
    """Run one seeded replication and return final states, events and a per-step timeline."""
    if steps <= 0:
        raise ValueError("steps must be positive")
    rng = random.Random(seed)
    variants = resolve_messages(intervention)
    scheduler = MessageScheduler(variants, rotation_for(intervention), rng)
    framings = {variant.id: variant.framing(intervention) for variant in variants}
    agents = [SimulationAgent.from_record(record) for record in records]
    for agent, record in zip(agents, records):
        if "comprehension_threshold" not in record:
            agent.comprehension_threshold = _draw_threshold(rng)
        scheduler.start(agent.agent_id)
    events: list[dict[str, Any]] = []
    timeline: list[dict[str, Any]] = []
    reach = max(0.0, min(1.0, float(intervention.get("reach", 0.5))))
    for step in range(1, steps + 1):
        indices = list(range(len(agents)))
        rng.shuffle(indices)
        for index in indices:
            agent = agents[index]
            if rng.random() > reach:
                continue
            message = scheduler.choose(agent.agent_id)
            event = agent.respond(framings[message.id], rng.random(), step)
            events.append({"agent_id": agent.agent_id, **event})
        timeline.append(_step_metrics(step, agents))
    return {
        "states": [agent.snapshot() for agent in agents],
        "events": events,
        "timeline": timeline,
        "message_ids": [variant.id for variant in variants],
    }


def simulate_once(
    records: list[dict[str, Any]],
    intervention: dict[str, Any],
    *,
    steps: int = 12,
    seed: int = 42,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    result = simulate_replication(records, intervention, steps=steps, seed=seed)
    return result["states"], result["events"]


def _message_mix(events: list[dict[str, Any]], message_ids: list[str]) -> dict[str, float]:
    total = len(events)
    counts = {message_id: 0 for message_id in message_ids}
    for event in events:
        counts[event["message_id"]] = counts.get(event["message_id"], 0) + 1
    return {key: round(value / total, 6) if total else 0.0 for key, value in counts.items()}


def _mean(values: list[float]) -> float:
    return round(sum(values) / len(values), 6)


def _aggregate_timelines(timelines: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    keys = [key for key in timelines[0][0] if key != "step"]
    return [
        {"step": rows[0]["step"], **{key: _mean([row[key] for row in rows]) for key in keys}}
        for rows in zip(*timelines)
    ]


def run_simulation(
    agents_path: str | Path,
    scenario_path: str | Path,
    output_dir: str | Path,
    *,
    steps: int = 12,
    replications: int = 5,
    seed: int = 42,
    minimum_group_size: int = 10,
    recommended_exposures: int = 4,
    intervention_override: dict[str, Any] | None = None,
    write_outputs: bool = True,
) -> dict[str, Any]:
    if replications <= 0:
        raise ValueError("replications must be positive")
    records = list(read_jsonl(agents_path))
    if not records:
        raise ValueError("No agents were supplied")
    scenario = load_yaml(scenario_path)
    intervention = {**scenario.get("intervention", {}), **(intervention_override or {})}
    target_dir = Path(output_dir)
    summaries: list[dict[str, Any]] = []
    timelines: list[list[dict[str, Any]]] = []
    for replication in range(replications):
        result = simulate_replication(records, intervention, steps=steps, seed=seed + replication)
        summary = summarize_agents(result["states"], minimum_group_size=minimum_group_size)
        summary["replication"] = replication + 1
        summary["seed"] = seed + replication
        summary["saturation"] = calculate_saturation_index(
            result["states"],
            recommended_exposures=recommended_exposures,
            available_messages=len(result["message_ids"]),
        )
        summary["message_mix"] = _message_mix(result["events"], result["message_ids"])
        summary["timeline"] = result["timeline"]
        if write_outputs:
            replication_dir = target_dir / f"replication_{replication + 1:03d}"
            write_jsonl(result["states"], replication_dir / "agent_states.jsonl")
            write_jsonl(result["events"], replication_dir / "events.jsonl")
            write_json(summary, replication_dir / "summary.json")
        summaries.append(summary)
        timelines.append(result["timeline"])

    adoption_rates = [summary["overall"]["adoption_rate"] for summary in summaries]
    trust_means = [summary["overall"]["mean_trust"] for summary in summaries]
    group_gaps = [summary["maximum_group_outcome_gap"] for summary in summaries]
    aggregate = {
        "scenario": intervention.get("name", "unnamed"),
        "intervention": {key: intervention.get(key) for key in ("reach", "clarity", "dosage")},
        "agents": len(records),
        "steps": steps,
        "replications": replications,
        "seed": seed,
        "minimum_group_size": minimum_group_size,
        "mean_adoption_rate": _mean(adoption_rates),
        "min_adoption_rate": min(adoption_rates),
        "max_adoption_rate": max(adoption_rates),
        "mean_informed_rate": _mean([summary["overall"]["informed_rate"] for summary in summaries]),
        "mean_final_trust": _mean(trust_means),
        "maximum_group_outcome_gap": max(group_gaps),
        "timeline": _aggregate_timelines(timelines),
        "messages": [
            {"id": variant.id, "name": variant.name, "summary": variant.summary, "share": variant.share}
            for variant in resolve_messages(intervention)
        ],
        "message_rotation": rotation_for(intervention),
        "message_mix": {
            message_id: _mean([summary["message_mix"][message_id] for summary in summaries])
            for message_id in summaries[0]["message_mix"]
        },
        "replication_summaries": summaries,
    }
    if write_outputs:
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
    parser.add_argument("--minimum-group-size", type=int, default=10)
    args = parser.parse_args()
    result = run_simulation(
        args.agents,
        args.scenario,
        args.output,
        steps=args.steps,
        replications=args.replications,
        seed=args.seed,
        minimum_group_size=args.minimum_group_size,
    )
    print(json.dumps({key: value for key, value in result.items() if key != "replication_summaries"}, indent=2))


if __name__ == "__main__":
    main()
