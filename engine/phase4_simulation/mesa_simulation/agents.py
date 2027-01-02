from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tools.utils import clamp, sigmoid


@dataclass(slots=True)
class SimulationAgent:
    agent_id: str
    age_group: str
    location: str
    income_group: str
    employment: str
    moral_profile: dict[str, float]
    concerns: dict[str, float]
    trust: float
    # Clarity an agent needs before the information counts as understood.
    # Drawn per agent at the start of a run (see run_sim), so the share of
    # informed agents rises smoothly with clarity instead of jumping at 0.65.
    comprehension_threshold: float = 0.65
    exposures: int = 0
    fatigue: float = 0.0
    adopted: bool = False
    informed: bool = False
    message_exposures: dict[str, int] = field(default_factory=dict)
    history: list[dict[str, Any]] = field(default_factory=list)

    @classmethod
    def from_record(cls, record: dict[str, Any]) -> "SimulationAgent":
        return cls(
            agent_id=str(record["agent_id"]),
            age_group=str(record["age_group"]),
            location=str(record["location"]),
            income_group=str(record["income_group"]),
            employment=str(record["employment"]),
            moral_profile={k: float(v) for k, v in record.get("moral_profile", {}).items()},
            concerns={k: float(v) for k, v in record.get("concerns", {}).items()},
            trust=float(record.get("trust", 0.5)),
            comprehension_threshold=float(record.get("comprehension_threshold", 0.65)),
        )

    def _weighted_alignment(self, weights: dict[str, float], traits: dict[str, float]) -> float:
        total = sum(max(0.0, float(value)) for value in weights.values())
        if total <= 0:
            return 0.5
        return sum(max(0.0, float(weight)) * traits.get(key, 0.5) for key, weight in weights.items()) / total

    def respond(self, intervention: dict[str, Any], random_value: float, step: int) -> dict[str, Any]:
        """Respond to one exposure. ``intervention`` is already framed by a message variant."""
        self.exposures += 1
        message_id = str(intervention.get("message_id", "default"))
        self.message_exposures[message_id] = self.message_exposures.get(message_id, 0) + 1
        clarity = clamp(float(intervention.get("clarity", 0.5)))
        dosage = clamp(float(intervention.get("dosage", 0.5)))
        value_alignment = self._weighted_alignment(intervention.get("value_weights", {}), self.moral_profile)
        relevance = self._weighted_alignment(intervention.get("concern_weights", {}), self.concerns)

        repeated_exposure_penalty = max(0, self.exposures - 3) * 0.08
        self.fatigue = clamp(self.fatigue + max(0.0, dosage - 0.35) * 0.12 + repeated_exposure_penalty)
        score = (
            -2.0
            + 1.1 * self.trust
            + 1.2 * value_alignment
            + 1.0 * relevance
            + 0.9 * clarity
            - 1.3 * self.fatigue
        )
        probability = sigmoid(score)
        decision = random_value < probability
        # Trusting agents give unclear material a little more benefit of the doubt.
        effective_threshold = self.comprehension_threshold - 0.15 * (self.trust - 0.5)
        self.informed = self.informed or clarity >= effective_threshold
        self.adopted = self.adopted or (decision and self.informed)
        trust_delta = 0.025 * (value_alignment - 0.5) + 0.025 * (clarity - 0.5) - 0.04 * self.fatigue
        self.trust = clamp(self.trust + trust_delta)
        event = {
            "step": step,
            "message_id": message_id,
            "probability": round(probability, 6),
            "decision": decision,
            "informed": self.informed,
            "trust": round(self.trust, 6),
            "fatigue": round(self.fatigue, 6),
        }
        self.history.append(event)
        return event

    def snapshot(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "age_group": self.age_group,
            "location": self.location,
            "income_group": self.income_group,
            "employment": self.employment,
            "trust": round(self.trust, 6),
            "exposures": self.exposures,
            "message_exposures": dict(sorted(self.message_exposures.items())),
            "fatigue": round(self.fatigue, 6),
            "adopted": self.adopted,
            "informed": self.informed,
        }

