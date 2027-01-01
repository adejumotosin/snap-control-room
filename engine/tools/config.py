"""Single source of truth for SNAP runtime settings.

Every phase used to hardcode its own thresholds, seeds and sizes, so editing
``tools/config.yaml`` had no effect. ``load_config`` merges the YAML file over
the defaults below, validates the result, and returns an immutable-by-convention
dictionary that ``snap.run_demo`` passes to each phase.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

from tools.utils import load_yaml

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent / "config.yaml"

DEFAULTS: dict[str, Any] = {
    "project": {"name": "SNAP", "environment": "development", "random_seed": 42},
    "privacy": {
        "mask_pii": True,
        "minimum_persona_cohort": 10,
        "prohibited_fields": [
            "full_name",
            "email",
            "phone",
            "precise_address",
            "national_identifier",
            "device_identifier",
        ],
    },
    "embedding": {
        "backend": "hashing",
        "dimension": 128,
        "model_name": "sentence-transformers/all-MiniLM-L6-v2",
    },
    "storage": {
        "backend": "local",
        "output_directory": "outputs",
        "milvus_collection": "snap_documents",
        "neo4j_database": "neo4j",
    },
    "simulation": {
        "steps": 12,
        "replications": 5,
        "minimum_group_size": 10,
        "maximum_recommended_exposures": 4,
    },
    "governance": {
        "require_human_approval": True,
        "block_individual_targeting": True,
        "maximum_saturation_score": 70,
        "maximum_group_outcome_gap": 0.25,
        "saturation_aggregation": "mean",
    },
}

_EMBEDDING_BACKENDS = {"hashing", "sentence-transformers"}
_STORAGE_BACKENDS = {"local", "milvus"}
_SATURATION_AGGREGATIONS = {"mean", "max"}


def _merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def validate_config(config: dict[str, Any]) -> dict[str, Any]:
    embedding = config["embedding"]
    if embedding["backend"] not in _EMBEDDING_BACKENDS:
        raise ValueError(f"embedding.backend must be one of {sorted(_EMBEDDING_BACKENDS)}")
    if int(embedding["dimension"]) <= 0:
        raise ValueError("embedding.dimension must be positive")
    if config["storage"]["backend"] not in _STORAGE_BACKENDS:
        raise ValueError(f"storage.backend must be one of {sorted(_STORAGE_BACKENDS)}")

    simulation = config["simulation"]
    for key in ("steps", "replications", "minimum_group_size", "maximum_recommended_exposures"):
        if int(simulation[key]) <= 0:
            raise ValueError(f"simulation.{key} must be positive")

    privacy = config["privacy"]
    if int(privacy["minimum_persona_cohort"]) < 5:
        raise ValueError("privacy.minimum_persona_cohort must be at least 5")

    governance = config["governance"]
    if not 0 < float(governance["maximum_saturation_score"]) <= 100:
        raise ValueError("governance.maximum_saturation_score must be in (0, 100]")
    if not 0 <= float(governance["maximum_group_outcome_gap"]) <= 1:
        raise ValueError("governance.maximum_group_outcome_gap must be in [0, 1]")
    if governance["saturation_aggregation"] not in _SATURATION_AGGREGATIONS:
        raise ValueError(
            f"governance.saturation_aggregation must be one of {sorted(_SATURATION_AGGREGATIONS)}"
        )
    if not governance["require_human_approval"]:
        raise ValueError("governance.require_human_approval cannot be disabled")
    return config


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    """Load ``config.yaml`` (or ``path``) merged over the defaults."""
    config_path = Path(path) if path else DEFAULT_CONFIG_PATH
    overrides = load_yaml(config_path) if config_path.is_file() else {}
    return validate_config(_merge(DEFAULTS, overrides))
