from __future__ import annotations

import unittest

from phase3_architect.orchestrator import architect_strategy


class ArchitectTests(unittest.TestCase):
    def test_high_dosage_is_blocked(self) -> None:
        scenario = {
            "objective": "Provide useful information",
            "context": {"language_style": "plain", "community_norms": ["be transparent"]},
            "intervention": {
                "name": "Test",
                "topic": "employment",
                "clarity": 0.8,
                "reach": 0.5,
                "dosage": 0.9,
                "value_weights": {"fairness": 1.0},
            },
        }
        result = architect_strategy(scenario)
        self.assertFalse(result["simulation_authorised"])


if __name__ == "__main__":
    unittest.main()

