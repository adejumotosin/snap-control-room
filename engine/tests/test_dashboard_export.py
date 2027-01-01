"""Fails when the dashboard's committed data no longer matches the engine."""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

from snap import run_demo
from tools.export_dashboard import DEFAULT_TARGET, GRID_AXIS, check_dashboard

ENGINE = Path(__file__).resolve().parents[1]
REPO = ENGINE.parent
# A few representative points: the default scenario's neighbourhood, corners,
# and points either side of the old 0.65 clarity cliff.
GRID_SAMPLES = [(0.6, 0.8, 0.5), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0), (0.3, 0.6, 0.3), (0.3, 0.7, 0.3)]


class DashboardDriftTests(unittest.TestCase):
    def test_committed_dashboard_matches_a_fresh_engine_run(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "outputs"
            run_demo(output_dir=output)
            report = check_dashboard(output, grid_samples=GRID_SAMPLES)
        self.assertTrue(
            report["in_sync"],
            "Dashboard data is stale. Run `python snap.py demo --clean && python snap.py export-dashboard`.\n"
            + "\n".join(report["problems"]),
        )

    def test_committed_dashboard_matches_committed_outputs(self) -> None:
        report = check_dashboard(ENGINE / "outputs", grid_samples=GRID_SAMPLES[:1])
        self.assertTrue(report["in_sync"], "\n".join(report["problems"]))

    def test_grid_shape(self) -> None:
        grid = json.loads((DEFAULT_TARGET / "scenario-grid.json").read_text(encoding="utf-8"))
        self.assertEqual(grid["axis"], GRID_AXIS)
        for values in grid["fields"].values():
            self.assertEqual(len(values), len(GRID_AXIS) ** 3)

    def test_no_machine_paths_in_committed_outputs(self) -> None:
        pattern = re.compile(r"(/home/|/Users/|/workspace/|/tmp/|[A-Za-z]:\\\\)")
        for path in list((ENGINE / "outputs").rglob("*.json")) + [DEFAULT_TARGET / "dashboard.json"]:
            with self.subTest(path=path.name):
                self.assertIsNone(pattern.search(path.read_text(encoding="utf-8")))


class VersionTests(unittest.TestCase):
    def test_versions_agree(self) -> None:
        version = (REPO / "VERSION").read_text(encoding="utf-8").strip()
        package = json.loads((REPO / "package.json").read_text(encoding="utf-8"))["version"]
        pyproject = re.search(r'^version = "([^"]+)"', (ENGINE / "pyproject.toml").read_text(), re.M)
        self.assertEqual(package, version)
        self.assertIsNotNone(pyproject)
        self.assertEqual(pyproject.group(1), version)


if __name__ == "__main__":
    unittest.main()
