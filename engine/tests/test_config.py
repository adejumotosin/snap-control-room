from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import yaml

from snap import run_demo
from tools.config import DEFAULTS, load_config


class ConfigTests(unittest.TestCase):
    def _write(self, directory: str, value: dict) -> Path:
        path = Path(directory) / "config.yaml"
        path.write_text(yaml.safe_dump(value), encoding="utf-8")
        return path

    def test_repository_config_loads(self) -> None:
        config = load_config()
        self.assertEqual(config["governance"]["maximum_saturation_score"], 70)
        self.assertEqual(config["simulation"]["replications"], 5)

    def test_partial_override_keeps_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config = load_config(self._write(temp_dir, {"simulation": {"steps": 3}}))
        self.assertEqual(config["simulation"]["steps"], 3)
        self.assertEqual(config["simulation"]["replications"], DEFAULTS["simulation"]["replications"])

    def test_invalid_values_are_rejected(self) -> None:
        bad = [
            {"embedding": {"backend": "magic"}},
            {"simulation": {"replications": 0}},
            {"privacy": {"minimum_persona_cohort": 2}},
            {"governance": {"require_human_approval": False}},
            {"governance": {"saturation_aggregation": "median"}},
        ]
        with tempfile.TemporaryDirectory() as temp_dir:
            for override in bad:
                with self.subTest(override=override), self.assertRaises(ValueError):
                    load_config(self._write(temp_dir, override))

    def test_pipeline_uses_config(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = self._write(
                temp_dir,
                {
                    "simulation": {"steps": 4, "replications": 2},
                    "governance": {"maximum_saturation_score": 99.9},
                },
            )
            result = run_demo(output_dir=Path(temp_dir) / "out", config_path=config_path)
        self.assertEqual(result["simulation"]["steps"], 4)
        self.assertEqual(result["simulation"]["replications"], 2)
        self.assertEqual(result["saturation"]["replications"], 2)
        saturation_check = result["governance_gate"]["checks"][0]
        self.assertEqual(saturation_check["limit"], 99.9)


if __name__ == "__main__":
    unittest.main()
