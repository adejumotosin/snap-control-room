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
    level = "low" if score < 40 else "moderate" if score < 70 else "high"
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
        "recommended_action": {
            "low": "Continue monitoring.",
            "moderate": "Reduce frequency or increase useful message variety.",
            "high": "Pause exposure and require a human review before resuming.",
        }[level],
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

