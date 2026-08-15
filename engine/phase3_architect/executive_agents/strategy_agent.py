from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class StrategyAgent:
    name: str = "strategy"

    def propose(self, objective: str, intervention: dict[str, Any]) -> dict[str, Any]:
        if not objective.strip():
            raise ValueError("An objective is required")
        required = {"name", "topic", "clarity", "reach", "dosage", "value_weights"}
        missing = required - set(intervention)
        if missing:
            raise ValueError(f"Intervention is missing fields: {sorted(missing)}")
        return {
            "objective": objective.strip(),
            "intervention": intervention,
            "hypothesis": (
                "Clear, relevant, voluntary information delivered through trusted channels "
                "will improve informed participation without excessive exposure."
            ),
            "success_metrics": [
                "informed_adoption_rate",
                "trust_change",
                "saturation_score",
                "maximum_group_outcome_gap",
            ],
            "guardrails": [
                "no individual targeting",
                "no deceptive claims",
                "provide opt-out and accessible alternatives",
                "human approval before deployment",
            ],
        }

    def revise(self, proposal: dict[str, Any], recommendations: list[str]) -> dict[str, Any]:
        revised = {**proposal}
        revised["review_recommendations"] = sorted(set(recommendations))
        revised["status"] = "simulation_candidate"
        return revised

