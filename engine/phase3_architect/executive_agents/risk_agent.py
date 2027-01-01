from __future__ import annotations

from dataclasses import dataclass
from typing import Any

# Exported to the dashboard so the hosted preview applies the same rules.
RISK_RULES = {
    "maximum_reach": 0.85,
    "maximum_dosage": 0.65,
    "minimum_clarity": 0.55,
}


@dataclass(slots=True)
class RiskAgent:
    name: str = "risk"

    def review(self, proposal: dict[str, Any]) -> dict[str, Any]:
        intervention = proposal.get("intervention", {})
        risks: list[dict[str, str]] = []
        recommendations: list[str] = []
        reach = float(intervention.get("reach", 0))
        dosage = float(intervention.get("dosage", 0))
        clarity = float(intervention.get("clarity", 0))

        if reach > RISK_RULES["maximum_reach"]:
            risks.append({"severity": "medium", "risk": "Very high initial reach may create overexposure."})
            recommendations.append("Start with a limited pilot and expand only after review.")
        if dosage > RISK_RULES["maximum_dosage"]:
            risks.append({"severity": "high", "risk": "Message dosage exceeds the safe demo threshold."})
            recommendations.append("Reduce dosage to 0.65 or below before simulation.")
        if clarity < RISK_RULES["minimum_clarity"]:
            risks.append({"severity": "high", "risk": "Low clarity may produce uninformed participation."})
            recommendations.append("Rewrite eligibility, benefits, limitations, and opt-out terms in plain language.")
        if not proposal.get("guardrails"):
            risks.append({"severity": "high", "risk": "No explicit operational guardrails were supplied."})
            recommendations.append("Add privacy, non-deception, accessibility, and approval guardrails.")

        return {
            "reviewer": self.name,
            "risks": risks,
            "recommendations": recommendations,
            "decision": "revise" if any(r["severity"] == "high" for r in risks) else "proceed_to_simulation",
        }

