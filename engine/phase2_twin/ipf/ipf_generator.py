from __future__ import annotations

import argparse
import csv
import json
import random
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable

from tools.utils import load_yaml, stable_id, write_json, write_jsonl

RESERVED_COLUMNS = {"weight", "probability"}
PROHIBITED_FIELDS = {
    "full_name",
    "email",
    "phone",
    "precise_address",
    "national_identifier",
    "device_identifier",
}


def read_seed(
    path: str | Path, *, prohibited_fields: Iterable[str] = PROHIBITED_FIELDS
) -> list[dict[str, Any]]:
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        rows = [dict(row) for row in csv.DictReader(handle)]
    if not rows:
        raise ValueError("The seed table is empty")
    forbidden = set(prohibited_fields).intersection(rows[0])
    if forbidden:
        raise ValueError(f"Seed table contains prohibited identifying fields: {sorted(forbidden)}")
    for row in rows:
        row["weight"] = float(row.get("weight", 1.0))
        if row["weight"] <= 0:
            raise ValueError("All seed weights must be positive")
    return rows


def _normalise_targets(targets: dict[str, float]) -> dict[str, float]:
    converted = {str(key): float(value) for key, value in targets.items()}
    total = sum(converted.values())
    if total <= 0:
        raise ValueError("Marginal targets must have a positive total")
    return {key: value / total for key, value in converted.items()}


def fit_ipf(
    rows: list[dict[str, Any]],
    marginals: dict[str, dict[str, float]],
    *,
    tolerance: float = 1e-8,
    max_iterations: int = 500,
) -> tuple[list[float], dict[str, Any]]:
    """Rake seed-cell weights until each supplied marginal is matched."""
    weights = [float(row.get("weight", 1.0)) for row in rows]
    targets = {field: _normalise_targets(values) for field, values in marginals.items()}

    for field, values in targets.items():
        observed = {str(row.get(field, "")) for row in rows}
        missing = set(values) - observed
        if missing:
            raise ValueError(f"Seed has no cells for {field}: {sorted(missing)}")

    converged = False
    maximum_error = float("inf")
    iteration = 0
    for iteration in range(1, max_iterations + 1):
        for field, target_distribution in targets.items():
            total = sum(weights)
            current: dict[str, float] = defaultdict(float)
            for row, weight in zip(rows, weights):
                current[str(row[field])] += weight / total
            for category, target_share in target_distribution.items():
                share = current.get(category, 0.0)
                if share <= 0:
                    raise ValueError(f"Cannot fit zero-support category {field}={category}")
                factor = target_share / share
                for index, row in enumerate(rows):
                    if str(row[field]) == category:
                        weights[index] *= factor

        total = sum(weights)
        maximum_error = 0.0
        for field, target_distribution in targets.items():
            current: dict[str, float] = defaultdict(float)
            for row, weight in zip(rows, weights):
                current[str(row[field])] += weight / total
            for category, target_share in target_distribution.items():
                maximum_error = max(maximum_error, abs(current[category] - target_share))
        if maximum_error <= tolerance:
            converged = True
            break

    probabilities = [weight / sum(weights) for weight in weights]
    diagnostics = {
        "converged": converged,
        "iterations": iteration,
        "maximum_marginal_error": maximum_error,
        "tolerance": tolerance,
    }
    return probabilities, diagnostics


def sample_population(
    rows: list[dict[str, Any]], probabilities: list[float], population_size: int, *, seed: int = 42
) -> list[dict[str, Any]]:
    if population_size <= 0:
        raise ValueError("population_size must be positive")
    rng = random.Random(seed)
    indices = rng.choices(range(len(rows)), weights=probabilities, k=population_size)
    population: list[dict[str, Any]] = []
    for ordinal, index in enumerate(indices, start=1):
        traits = {
            key: value
            for key, value in rows[index].items()
            if key not in RESERVED_COLUMNS
        }
        population.append(
            {
                "agent_id": stable_id(seed, ordinal, index, prefix="agent_"),
                "synthetic": True,
                **traits,
            }
        )
    return population


def generate_population(
    seed_path: str | Path,
    marginals_path: str | Path,
    output_path: str | Path,
    *,
    random_seed: int = 42,
    prohibited_fields: Iterable[str] = PROHIBITED_FIELDS,
) -> dict[str, Any]:
    rows = read_seed(seed_path, prohibited_fields=prohibited_fields)
    config = load_yaml(marginals_path)
    population_size = int(config.get("population", 1000))
    marginals = config.get("marginals", {})
    if not isinstance(marginals, dict) or not marginals:
        raise ValueError("marginals.yaml must define a non-empty marginals mapping")
    probabilities, diagnostics = fit_ipf(rows, marginals)
    population = sample_population(rows, probabilities, population_size, seed=random_seed)
    write_jsonl(population, output_path)
    manifest = {
        "population_size": population_size,
        "seed_cells": len(rows),
        "marginal_fields": sorted(marginals),
        "random_seed": random_seed,
        **diagnostics,
    }
    write_json(manifest, Path(output_path).with_suffix(".manifest.json"))
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a synthetic population with IPF")
    parser.add_argument("--seed", required=True)
    parser.add_argument("--marginals", required=True)
    parser.add_argument("--output", default="outputs/twin/agents_raw.jsonl")
    parser.add_argument("--random-seed", type=int, default=42)
    args = parser.parse_args()
    print(json.dumps(generate_population(args.seed, args.marginals, args.output, random_seed=args.random_seed), indent=2))


if __name__ == "__main__":
    main()
