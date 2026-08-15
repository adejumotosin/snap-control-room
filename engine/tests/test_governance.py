from __future__ import annotations

import unittest

from phase5_deploy.persona_forge.persona_builder import build_personas
from phase6_governance.monitoring.saturation_index import calculate_saturation_index


class GovernanceTests(unittest.TestCase):
    def test_personas_are_aggregate_only(self) -> None:
        records = [
            {
                "agent_id": f"agent_{index}",
                "location": "Urban",
                "employment": "employed",
                "age_group": "25-34",
                "moral_profile": {"care": 0.5},
                "concerns": {"employment": 0.6},
            }
            for index in range(10)
        ]
        result = build_personas(records, minimum_cohort_size=10)
        self.assertFalse(result["individual_personas_created"])
        self.assertEqual(result["personas"][0]["cohort_size"], 10)
        self.assertNotIn("agent_id", result["personas"][0])

    def test_high_exposure_produces_high_saturation(self) -> None:
        states = [{"exposures": 10, "fatigue": 0.9} for _ in range(20)]
        result = calculate_saturation_index(states)
        self.assertEqual(result["level"], "high")
        self.assertGreaterEqual(result["score"], 70)


if __name__ == "__main__":
    unittest.main()

