"""Message variants for an intervention.

A scenario can list several message variants under ``intervention.messages``.
Each variant shares the intervention's reach, clarity and dosage (those stay
campaign-level, so the Simulation Lab sliders keep one meaning) and may
override the framing: ``value_weights`` and ``concern_weights``.

Scenarios without ``messages`` behave exactly as before: one implicit message,
so message concentration stays at its maximum.

Rotation:
* ``round_robin`` (default): each agent starts at a random variant and then
  cycles through them in order, so repeated exposures vary.
* ``weighted``: each exposure draws a variant at random using ``share``.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

ROTATIONS = {"round_robin", "weighted"}
MAXIMUM_VARIANTS = 12
DEFAULT_MESSAGE_ID = "default"


@dataclass(frozen=True, slots=True)
class MessageVariant:
    id: str
    name: str
    summary: str
    share: float
    value_weights: dict[str, float]
    concern_weights: dict[str, float]

    def framing(self, intervention: dict[str, Any]) -> dict[str, Any]:
        """The intervention as this variant presents it."""
        return {
            **intervention,
            "value_weights": self.value_weights,
            "concern_weights": self.concern_weights,
            "message_id": self.id,
        }


def _weights(value: Any, fallback: dict[str, float], label: str) -> dict[str, float]:
    if value is None:
        return dict(fallback)
    if not isinstance(value, dict) or not value:
        raise ValueError(f"{label} must be a non-empty mapping")
    weights = {str(key): float(weight) for key, weight in value.items()}
    if any(weight < 0 for weight in weights.values()):
        raise ValueError(f"{label} must not contain negative weights")
    if sum(weights.values()) <= 0:
        raise ValueError(f"{label} must have a positive total")
    return weights


def resolve_messages(intervention: dict[str, Any]) -> list[MessageVariant]:
    """Validate ``intervention.messages`` and fill each variant's missing framing."""
    base_values = {str(k): float(v) for k, v in intervention.get("value_weights", {}).items()}
    base_concerns = {str(k): float(v) for k, v in intervention.get("concern_weights", {}).items()}
    raw = intervention.get("messages")
    if not raw:
        return [
            MessageVariant(
                id=DEFAULT_MESSAGE_ID,
                name=str(intervention.get("name", "Single message")),
                summary="",
                share=1.0,
                value_weights=base_values,
                concern_weights=base_concerns,
            )
        ]
    if not isinstance(raw, list):
        raise ValueError("intervention.messages must be a list")
    if len(raw) > MAXIMUM_VARIANTS:
        raise ValueError(f"intervention.messages supports at most {MAXIMUM_VARIANTS} variants")
    variants: list[MessageVariant] = []
    seen: set[str] = set()
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            raise ValueError(f"intervention.messages[{index}] must be a mapping")
        message_id = str(item.get("id", "")).strip()
        if not message_id:
            raise ValueError(f"intervention.messages[{index}] needs an id")
        if message_id in seen:
            raise ValueError(f"Duplicate message id: {message_id}")
        seen.add(message_id)
        for forbidden in ("reach", "clarity", "dosage"):
            if forbidden in item:
                raise ValueError(
                    f"Message {message_id} sets {forbidden}; reach, clarity and dosage are campaign-level"
                )
        share = float(item.get("share", 1.0))
        if share <= 0:
            raise ValueError(f"Message {message_id} share must be positive")
        variants.append(
            MessageVariant(
                id=message_id,
                name=str(item.get("name", message_id)),
                summary=str(item.get("summary", "")),
                share=share,
                value_weights=_weights(item.get("value_weights"), base_values, f"{message_id}.value_weights"),
                concern_weights=_weights(
                    item.get("concern_weights"), base_concerns, f"{message_id}.concern_weights"
                ),
            )
        )
    return variants


def rotation_for(intervention: dict[str, Any]) -> str:
    rotation = str(intervention.get("message_rotation", "round_robin"))
    if rotation not in ROTATIONS:
        raise ValueError(f"intervention.message_rotation must be one of {sorted(ROTATIONS)}")
    return rotation


class MessageScheduler:
    """Chooses which variant each exposure delivers. Deterministic for a given rng."""

    def __init__(self, variants: list[MessageVariant], rotation: str, rng: random.Random) -> None:
        if not variants:
            raise ValueError("At least one message variant is required")
        self.variants = variants
        self.rotation = rotation
        self.rng = rng
        self._next: dict[str, int] = {}

    def start(self, agent_id: str) -> None:
        # Consumes no randomness for single-message scenarios, so their
        # random stream is unchanged from earlier versions.
        self._next[agent_id] = self.rng.randrange(len(self.variants)) if len(self.variants) > 1 else 0

    def choose(self, agent_id: str) -> MessageVariant:
        if len(self.variants) == 1:
            return self.variants[0]
        if self.rotation == "weighted":
            return self.rng.choices(self.variants, weights=[v.share for v in self.variants], k=1)[0]
        index = self._next[agent_id]
        self._next[agent_id] = (index + 1) % len(self.variants)
        return self.variants[index]
