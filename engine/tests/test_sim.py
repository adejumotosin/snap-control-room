from __future__ import annotations

import unittest

from phase4_simulation.analysis.summarize import summarize_agents
from phase4_simulation.mesa_simulation.run_sim import simulate_once


class SimulationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.records = [
            {
                "agent_id": f"agent_{index}",
                "age_group": "25-34",
                "location": "Urban" if index < 10 else "Rural",
                "income_group": "low",
                "employment": "unemployed",
                "moral_profile": {"care": 0.7, "fairness": 0.8},
                "concerns": {"employment": 0.9},
                "trust": 0.6,
            }
            for index in range(20)
        ]
        self.intervention = {
            "clarity": 0.8,
            "reach": 0.7,
            "dosage": 0.4,
            "value_weights": {"care": 0.5, "fairness": 0.5},
            "concern_weights": {"employment": 1.0},
        }

    def test_seeded_simulation_is_reproducible(self) -> None:
        first = simulate_once(self.records, self.intervention, steps=5, seed=17)
        second = simulate_once(self.records, self.intervention, steps=5, seed=17)
        self.assertEqual(first, second)

    def test_summary_suppresses_small_groups(self) -> None:
        states, _ = simulate_once(self.records, self.intervention, steps=2, seed=1)
        summary = summarize_agents(states, minimum_group_size=11)
        self.assertTrue(summary["groups"]["location"]["Urban"]["suppressed"])
        self.assertEqual(summary["overall"]["count"], 20)


if __name__ == "__main__":
    unittest.main()

