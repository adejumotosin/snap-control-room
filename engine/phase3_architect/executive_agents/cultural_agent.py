from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class CulturalAgent:
    name: str = "cultural"

    def review(self, proposal: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
        recommendations: list[str] = []
        norms = context.get("community_norms", [])
        style = context.get("language_style")
        if not style:
            recommendations.append("Define and test a locally appropriate language style.")
        if not norms:
            recommendations.append("Run community listening sessions before interpreting cultural fit.")
        recommendations.extend(
            [
                "Validate translations with native speakers and accessibility reviewers.",
                "Use community review as evidence, not demographic stereotypes.",
            ]
        )
        return {
            "reviewer": self.name,
            "region": context.get("region", "unspecified"),
            "language_style": style or "to_be_validated",
            "community_norms": norms,
            "recommendations": recommendations,
            "decision": "proceed_with_local_validation" if norms and style else "revise",
        }

