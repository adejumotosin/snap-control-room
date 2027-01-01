from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from tools.utils import clamp, read_jsonl, write_json


def calculate_saturation_index(
    agent_states: list[dict[str, Any]],
    *,
    message_ids: list[str] | None = None,
    recommended_exposures: int = 4,
) -> dict[str, Any]:
    if recommended_exposures <= 0:
        raise ValueError("recommended_exposures must be positive")
    if not agent_states:
        return {"score": 0.0, "level": "low", "components": {}, "agents": 0}
    mean_exposures = sum(float(row.get("exposures", 0)) for row in agent_states) / len(agent_states)
    mean_fatigue = sum(float(row.get("fatigue", 0)) for row in agent_states) / len(agent_states)
    frequency_pressure = clamp(mean_exposures / recommended_exposures)

    if message_ids:
        counts = Counter(message_ids)
        total = sum(counts.values())
        raw_hhi = sum((count / total) ** 2 for count in counts.values())
        minimum_hhi = 1 / len(counts)
        concentration = 0.0 if len(counts) == 1 else (raw_hhi - minimum_hhi) / (1 - minimum_hhi)
    else:
        concentration = 1.0

    score = round(100 * (0.45 * frequency_pressure + 0.30 * clamp(mean_fatigue) + 0.25 * clamp(concentration)), 2)
    level = _level(score)
    return {
        "score": score,
        "level": level,
        "agents": len(agent_states),
        "components": {
            "mean_exposures": round(mean_exposures, 4),
            "frequency_pressure": round(frequency_pressure, 4),
            "mean_fatigue": round(mean_fatigue, 4),
            "message_concentration": round(concentration, 4),
        },
        "recommended_action": RECOMMENDED_ACTIONS[level],
    }


def _level(score: float) -> str:
    return "low" if score < 40 else "moderate" if score < 70 else "high"


RECOMMENDED_ACTIONS = {
    "low": "Continue monitoring.",
    "moderate": "Reduce frequency or increase useful message variety.",
    "high": "Pause exposure and require a human review before resuming.",
}


def aggregate_saturation(
    replication_results: list[dict[str, Any]],
    *,
    method: str = "mean",
    threshold: float = 70,
) -> dict[str, Any]:
    """Combine per-replication saturation results into one gate input.

    The gate previously looked at replication 1 only. This reports every
    replication, the spread, and the aggregated score the gate uses.
    """
    if not replication_results:
        raise ValueError("At least one replication result is required")
    if method not in {"mean", "max"}:
        raise ValueError("method must be 'mean' or 'max'")
    scores = [float(result["score"]) for result in replication_results]
    mean_score = round(sum(scores) / len(scores), 2)
    score = mean_score if method == "mean" else max(scores)
    component_keys = sorted(replication_results[0].get("components", {}))
    components = {
        key: round(
            sum(float(result["components"][key]) for result in replication_results)
            / len(replication_results),
            4,
        )
        for key in component_keys
    }
    level = _level(score)
    return {
        "score": score,
        "level": level,
        "aggregation": method,
        "threshold": threshold,
        "replications": len(scores),
        "replication_scores": scores,
        "mean_score": mean_score,
        "min_score": min(scores),
        "max_score": max(scores),
        "replications_at_or_above_threshold": sum(value >= threshold for value in scores),
        "agents": replication_results[0].get("agents", 0),
        "components": components,
        "recommended_action": RECOMMENDED_ACTIONS[level],
    }


def saturation_from_file(input_path: str | Path, output_path: str | Path) -> dict[str, Any]:
    result = calculate_saturation_index(list(read_jsonl(input_path)))
    write_json(result, output_path)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Calculate the SNAP saturation index")
    parser.add_argument("--states", required=True)
    parser.add_argument("--output", default="outputs/governance/saturation.json")
    args = parser.parse_args()
    print(json.dumps(saturation_from_file(args.states, args.output), indent=2))


if __name__ == "__main__":
    main()

