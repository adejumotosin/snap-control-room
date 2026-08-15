from __future__ import annotations

import unittest
from collections import defaultdict

from phase2_twin.ipf.ipf_generator import fit_ipf, sample_population


class IPFTests(unittest.TestCase):
    def test_matches_requested_marginals(self) -> None:
        rows = [
            {"region": "A", "group": "X", "weight": 1.0},
            {"region": "A", "group": "Y", "weight": 1.0},
            {"region": "B", "group": "X", "weight": 1.0},
            {"region": "B", "group": "Y", "weight": 1.0},
        ]
        targets = {"region": {"A": 0.7, "B": 0.3}, "group": {"X": 0.4, "Y": 0.6}}
        probabilities, diagnostics = fit_ipf(rows, targets)
        self.assertTrue(diagnostics["converged"])
        totals = defaultdict(float)
        for row, probability in zip(rows, probabilities):
            totals[("region", row["region"])] += probability
            totals[("group", row["group"])] += probability
        self.assertAlmostEqual(totals[("region", "A")], 0.7, places=7)
        self.assertAlmostEqual(totals[("group", "Y")], 0.6, places=7)

    def test_sampling_is_reproducible(self) -> None:
        rows = [{"category": "A", "weight": 1.0}, {"category": "B", "weight": 1.0}]
        probabilities = [0.4, 0.6]
        self.assertEqual(
            sample_population(rows, probabilities, 20, seed=5),
            sample_population(rows, probabilities, 20, seed=5),
        )


if __name__ == "__main__":
    unittest.main()

