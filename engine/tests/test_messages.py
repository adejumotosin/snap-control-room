from __future__ import annotations

import random
import unittest
from pathlib import Path

from phase4_simulation.mesa_simulation.messages import (
    MessageScheduler,
    resolve_messages,
    rotation_for,
)
from phase4_simulation.mesa_simulation.run_sim import simulate_replication
from phase6_governance.monitoring.saturation_index import (
    calculate_saturation_index,
    message_concentration,
)
from tools.utils import load_yaml

ENGINE = Path(__file__).resolve().parents[1]
BASE = {
    "name": "Campaign",
    "reach": 0.8,
    "clarity": 0.8,
    "dosage": 0.4,
    "value_weights": {"care": 0.5, "fairness": 0.5},
    "concern_weights": {"employment": 1.0},
}


def _agents(count: int = 60) -> list[dict]:
    return [
        {
            "agent_id": f"agent_{index}",
            "age_group": "25-34",
            "location": "Urban",
            "income_group": "low",
            "employment": "unemployed",
            "moral_profile": {"care": 0.6, "fairness": 0.6},
            "concerns": {"employment": 0.8},
            "trust": 0.55,
        }
        for index in range(count)
    ]


def _three(**extra) -> dict:
    return {
        **BASE,
        **extra,
        "messages": [
            {"id": "a", "concern_weights": {"employment": 1.0}},
            {"id": "b", "value_weights": {"care": 1.0}},
            {"id": "c"},
        ],
    }


class ResolveMessagesTests(unittest.TestCase):
    def test_no_messages_means_one_implicit_message(self) -> None:
        variants = resolve_messages(BASE)
        self.assertEqual([variant.id for variant in variants], ["default"])
        self.assertEqual(variants[0].value_weights, BASE["value_weights"])

    def test_variants_inherit_missing_framing(self) -> None:
        a, b, c = resolve_messages(_three())
        self.assertEqual(a.value_weights, BASE["value_weights"])
        self.assertEqual(b.value_weights, {"care": 1.0})
        self.assertEqual(c.concern_weights, BASE["concern_weights"])

    def test_invalid_messages_are_rejected(self) -> None:
        bad = [
            [{"id": "a"}, {"id": "a"}],
            [{"name": "no id"}],
            [{"id": "a", "clarity": 0.2}],
            [{"id": "a", "share": 0}],
            [{"id": "a", "value_weights": {"care": -1}}],
            [{"id": f"m{index}"} for index in range(13)],
        ]
        for messages in bad:
            with self.subTest(messages=messages), self.assertRaises(ValueError):
                resolve_messages({**BASE, "messages": messages})
        with self.assertRaises(ValueError):
            rotation_for({"message_rotation": "shuffle"})


class SchedulerTests(unittest.TestCase):
    def test_round_robin_cycles_each_agent_through_every_variant(self) -> None:
        scheduler = MessageScheduler(resolve_messages(_three()), "round_robin", random.Random(1))
        scheduler.start("x")
        seen = [scheduler.choose("x").id for _ in range(6)]
        self.assertEqual(sorted(seen[:3]), ["a", "b", "c"])
        self.assertEqual(seen[:3], seen[3:])

    def test_weighted_follows_shares(self) -> None:
        variants = resolve_messages(
            {**BASE, "messages": [{"id": "big", "share": 9}, {"id": "small", "share": 1}]}
        )
        scheduler = MessageScheduler(variants, "weighted", random.Random(2))
        scheduler.start("x")
        picks = [scheduler.choose("x").id for _ in range(2000)]
        self.assertAlmostEqual(picks.count("big") / len(picks), 0.9, delta=0.03)

    def test_single_message_consumes_no_randomness(self) -> None:
        rng = random.Random(5)
        scheduler = MessageScheduler(resolve_messages(BASE), "round_robin", rng)
        scheduler.start("x")
        scheduler.choose("x")
        self.assertEqual(rng.random(), random.Random(5).random())


class ConcentrationTests(unittest.TestCase):
    def test_single_message_is_fully_concentrated(self) -> None:
        states = [{"exposures": 6, "message_exposures": {"default": 6}}]
        self.assertEqual(message_concentration(states, available_messages=1), 1.0)

    def test_even_rotation_is_zero(self) -> None:
        states = [
            {"exposures": 8, "message_exposures": {"a": 3, "b": 3, "c": 2}},
            {"exposures": 3, "message_exposures": {"a": 1, "b": 1, "c": 1}},
        ]
        self.assertEqual(message_concentration(states, available_messages=3), 0.0)

    def test_one_of_three_variants_is_fully_concentrated(self) -> None:
        states = [{"exposures": 5, "message_exposures": {"a": 5}}]
        self.assertEqual(message_concentration(states, available_messages=3), 1.0)

    def test_partial_concentration_is_between(self) -> None:
        states = [{"exposures": 6, "message_exposures": {"a": 4, "b": 1, "c": 1}}]
        value = message_concentration(states, available_messages=3)
        self.assertGreater(value, 0.0)
        self.assertLess(value, 1.0)

    def test_single_exposures_are_ignored(self) -> None:
        states = [
            {"exposures": 1, "message_exposures": {"a": 1}},
            {"exposures": 4, "message_exposures": {"a": 2, "b": 2}},
        ]
        self.assertEqual(message_concentration(states, available_messages=2), 0.0)

    def test_older_states_without_message_counts_keep_the_old_value(self) -> None:
        result = calculate_saturation_index([{"exposures": 6, "fatigue": 0.5}])
        self.assertEqual(result["components"]["message_concentration"], 1.0)


class SimulationWithVariantsTests(unittest.TestCase):
    def test_rotation_spreads_exposures_and_removes_concentration(self) -> None:
        single = simulate_replication(_agents(), BASE, steps=8, seed=4)
        rotated = simulate_replication(_agents(), _three(), steps=8, seed=4)
        single_score = calculate_saturation_index(single["states"], available_messages=1)
        rotated_score = calculate_saturation_index(rotated["states"], available_messages=3)
        self.assertEqual(single_score["components"]["message_concentration"], 1.0)
        self.assertEqual(rotated_score["components"]["message_concentration"], 0.0)
        self.assertLess(rotated_score["score"], single_score["score"])
        self.assertEqual({event["message_id"] for event in rotated["events"]}, {"a", "b", "c"})

    def test_demo_scenario_defines_grounded_variants(self) -> None:
        intervention = load_yaml(ENGINE / "data/scenarios/employment_program.yaml")["intervention"]
        self.assertGreaterEqual(len(resolve_messages(intervention)), 2)
        self.assertEqual(rotation_for(intervention), "round_robin")


if __name__ == "__main__":
    unittest.main()
