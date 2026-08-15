from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from tools.utils import read_jsonl, stable_id, write_json


def _mean_profiles(records: list[dict[str, Any]], field: str) -> dict[str, float]:
    keys = sorted({key for record in records for key in record.get(field, {})})
    return {
        key: round(sum(float(record.get(field, {}).get(key, 0)) for record in records) / len(records), 4)
        for key in keys
    }


def build_personas(
    records: list[dict[str, Any]],
    *,
    cohort_fields: tuple[str, ...] = ("location", "employment"),
    minimum_cohort_size: int = 10,
) -> dict[str, Any]:
    if minimum_cohort_size < 5:
        raise ValueError("minimum_cohort_size must be at least 5")
    cohorts: dict[tuple[str, ...], list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        key = tuple(str(record.get(field, "unknown")) for field in cohort_fields)
        cohorts[key].append(record)

    personas = []
    suppressed_agents = 0
    for key, cohort in sorted(cohorts.items()):
        if len(cohort) < minimum_cohort_size:
            suppressed_agents += len(cohort)
            continue
        segment = dict(zip(cohort_fields, key))
        morals = _mean_profiles(cohort, "moral_profile")
        concerns = _mean_profiles(cohort, "concerns")
        primary_concern = max(concerns, key=concerns.get) if concerns else "unknown"
        age_mix = dict(sorted(Counter(str(row.get("age_group", "unknown")) for row in cohort).items()))
        personas.append(
            {
                "persona_id": stable_id(*key, prefix="persona_"),
                "name": " / ".join(key),
                "segment": segment,
                "cohort_size": len(cohort),
                "age_mix": age_mix,
                "average_value_profile": morals,
                "average_concerns": concerns,
                "primary_information_need": primary_concern,
                "communication_principles": [
                    "Use plain, verifiable information.",
                    "State limitations and eligibility conditions.",
                    "Provide accessible channels and an opt-out.",
                ],
                "permitted_use": "aggregate research and simulation only",
            }
        )
    return {
        "personas": personas,
        "cohort_fields": list(cohort_fields),
        "minimum_cohort_size": minimum_cohort_size,
        "suppressed_agents": suppressed_agents,
        "individual_personas_created": False,
    }


def build_personas_from_file(
    agents_path: str | Path, output_path: str | Path, *, minimum_cohort_size: int = 10
) -> dict[str, Any]:
    result = build_personas(list(read_jsonl(agents_path)), minimum_cohort_size=minimum_cohort_size)
    write_json(result, output_path)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Build privacy-preserving aggregate personas")
    parser.add_argument("--agents", required=True)
    parser.add_argument("--output", default="outputs/deploy/personas.json")
    parser.add_argument("--minimum-cohort-size", type=int, default=10)
    args = parser.parse_args()
    result = build_personas_from_file(args.agents, args.output, minimum_cohort_size=args.minimum_cohort_size)
    print(json.dumps({"personas_created": len(result["personas"]), "suppressed_agents": result["suppressed_agents"]}, indent=2))


if __name__ == "__main__":
    main()

