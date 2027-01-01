from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from snap import run_demo, validate_repository


class PipelineTests(unittest.TestCase):
    def test_repository_contract(self) -> None:
        self.assertTrue(validate_repository()["valid"])

    def test_complete_demo(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "snap-output"
            result = run_demo(clean=False, output_dir=output)
            self.assertEqual(result["status"], "completed")
            self.assertEqual(result["agents_enriched"], 240)
            self.assertFalse(result["governance_gate"]["real_deployment_authorised"])
            self.assertTrue((output / result["outputs"]["audit"]).is_file())
            self.assertFalse(Path(result["outputs"]["audit"]).is_absolute())
            self.assertEqual(result["saturation"]["replications"], 5)


if __name__ == "__main__":
    unittest.main()
