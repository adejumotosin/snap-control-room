from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from phase4_simulation.scenario_preview import preview_scenario
from phase6_governance.gate import evaluate_governance_gate, gate_checks
from snap import ROOT, run_demo
from tools.config import load_config


def _saturation(score: float, exposures: float) -> dict:
    return {
        "score": score,
        "aggregation": "mean",
        "recommended_action": "Reduce frequency or increase useful message variety.",
        "components": {"mean_exposures": exposures},
    }


class GateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = load_config()
        self.limit = self.config["simulation"]["maximum_recommended_exposures"]

    def test_exposure_limit_comes_from_config(self) -> None:
        checks = gate_checks(
            saturation_score=10, group_gap=0, mean_exposures=1, smallest_cohort=20, config=self.config
        )
        exposure = next(check for check in checks if check["id"] == "mean_exposures")
        self.assertEqual(exposure["limit"], self.limit)

    def test_overexposure_blocks_even_when_saturation_passes(self) -> None:
        gate = evaluate_governance_gate(
            saturation=_saturation(60, self.limit * 1.5), group_gap=0.01, smallest_cohort=20, config=self.config
        )
        self.assertEqual(gate["status"], "blocked_pending_revision")
        self.assertEqual(gate["failed_checks"], ["mean_exposures"])
        self.assertIn("less often", gate["recommended_action"])
        self.assertFalse(gate["real_deployment_authorised"])

    def test_exactly_at_the_limit_passes(self) -> None:
        gate = evaluate_governance_gate(
            saturation=_saturation(60, self.limit), group_gap=0.01, smallest_cohort=20, config=self.config
        )
        self.assertEqual(gate["status"], "pending_human_approval")
        self.assertFalse(gate["real_deployment_authorised"])

    def test_preview_skips_cohort_check(self) -> None:
        checks = gate_checks(
            saturation_score=10,
            group_gap=0,
            mean_exposures=1,
            smallest_cohort=None,
            config=self.config,
            include_cohort=False,
        )
        self.assertNotIn("minimum_cohort", [check["id"] for check in checks])


class DemoFrequencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.temp = tempfile.TemporaryDirectory()
        cls.output = Path(cls.temp.name) / "out"
        cls.summary = run_demo(output_dir=cls.output)
        cls.config = load_config()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temp.cleanup()

    def test_demo_is_blocked_by_frequency_not_saturation(self) -> None:
        gate = self.summary["governance_gate"]
        self.assertEqual(gate["status"], "blocked_pending_revision")
        self.assertEqual(gate["failed_checks"], ["mean_exposures"])

    def test_lower_reach_passes_every_check(self) -> None:
        preview = preview_scenario(
            self.output / "twin/agents.jsonl",
            ROOT / "data/scenarios/employment_program.yaml",
            reach=0.3,
            clarity=0.85,
            dosage=0.45,
            config=self.config,
        )
        self.assertEqual(preview["failed_checks"], [])
        self.assertEqual(preview["governance_status"], "pending_human_approval")
        self.assertLessEqual(preview["mean_exposures"], self.config["simulation"]["maximum_recommended_exposures"])


if __name__ == "__main__":
    unittest.main()
