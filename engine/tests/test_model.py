from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from phase1_radar.ingestion import search as search_module
from phase1_radar.ingestion.embeddings import HashingEmbedder
from phase1_radar.ingestion.ingest import ingest_documents
from phase4_simulation.mesa_simulation.run_sim import simulate_replication
from phase4_simulation.scenario_preview import preview_scenario
from phase6_governance.monitoring.saturation_index import aggregate_saturation
from tools.config import load_config

ENGINE = Path(__file__).resolve().parents[1]


def _agents(count: int = 200) -> list[dict]:
    return [
        {
            "agent_id": f"agent_{index}",
            "age_group": "25-34",
            "location": "Urban" if index % 2 else "Rural",
            "income_group": "low",
            "employment": "unemployed",
            "moral_profile": {"care": 0.6, "fairness": 0.6},
            "concerns": {"employment": 0.8},
            "trust": 0.55,
        }
        for index in range(count)
    ]


INTERVENTION = {
    "reach": 0.6,
    "dosage": 0.4,
    "value_weights": {"care": 0.5, "fairness": 0.5},
    "concern_weights": {"employment": 1.0},
}


class ClarityModelTests(unittest.TestCase):
    def _informed(self, clarity: float) -> float:
        result = simulate_replication(_agents(), {**INTERVENTION, "clarity": clarity}, steps=8, seed=3)
        return result["timeline"][-1]["informed_rate"]

    def test_informed_share_rises_smoothly_with_clarity(self) -> None:
        clarities = [0.3, 0.5, 0.6, 0.65, 0.7, 0.9]
        rates = [self._informed(value) for value in clarities]
        self.assertEqual(rates, sorted(rates), "informed share should not fall as clarity rises")
        # The old model jumped from 0% to 100% between 0.64 and 0.65.
        self.assertGreater(self._informed(0.6), 0.2)
        self.assertLess(self._informed(0.66), 0.95)
        self.assertLess(self._informed(0.6), self._informed(0.66))

    def test_timeline_has_one_row_per_step(self) -> None:
        result = simulate_replication(_agents(20), {**INTERVENTION, "clarity": 0.8}, steps=6, seed=1)
        self.assertEqual([row["step"] for row in result["timeline"]], list(range(1, 7)))


class SaturationAggregationTests(unittest.TestCase):
    def _result(self, score: float) -> dict:
        return {"score": score, "agents": 10, "components": {"mean_fatigue": score / 100}}

    def test_mean_and_max(self) -> None:
        results = [self._result(value) for value in (60, 65, 80)]
        mean = aggregate_saturation(results, method="mean", threshold=70)
        worst = aggregate_saturation(results, method="max", threshold=70)
        self.assertEqual(mean["score"], 68.33)
        self.assertEqual(mean["level"], "moderate")
        self.assertEqual(worst["score"], 80)
        self.assertEqual(mean["replications_at_or_above_threshold"], 1)
        self.assertEqual(mean["replication_scores"], [60, 65, 80])


class SearchBackendTests(unittest.TestCase):
    def test_query_uses_backend_recorded_in_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir)
            source = output / "docs.jsonl"
            source.write_text(json.dumps({"id": "d1", "title": "T", "text": "clear trusted information"}) + "\n")
            ingest_documents([source], output, dimension=32)
            manifest_path = output / "ingestion_manifest.json"
            manifest = json.loads(manifest_path.read_text())
            manifest["embedding_backend"] = "sentence-transformers"
            manifest["embedding_model"] = "example/model"
            manifest_path.write_text(json.dumps(manifest))
            with mock.patch.object(
                search_module, "make_embedder", return_value=HashingEmbedder(dimension=32)
            ) as factory:
                search_module.search_local_index(output / "evidence_index.jsonl", "trust", top_k=1)
        factory.assert_called_once_with("sentence-transformers", dimension=32, model_name="example/model")

    def test_dimension_mismatch_is_an_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir)
            source = output / "docs.jsonl"
            source.write_text(json.dumps({"id": "d1", "title": "T", "text": "clear trusted information"}) + "\n")
            ingest_documents([source], output, dimension=32)
            with self.assertRaises(ValueError):
                search_module.search_local_index(
                    output / "evidence_index.jsonl", "trust", embedder=HashingEmbedder(dimension=64)
                )


class ScenarioPreviewTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.agents = Path(self.temp.name) / "agents.jsonl"
        self.agents.write_text("".join(json.dumps(agent) + "\n" for agent in _agents(40)))
        self.config = load_config()
        self.scenario = ENGINE / "data/scenarios/employment_program.yaml"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_preview_runs_engine_and_never_authorises(self) -> None:
        preview = preview_scenario(self.agents, self.scenario, reach=0.3, clarity=0.8, dosage=0.3, config=self.config)
        self.assertEqual(preview["method"], "engine_run")
        self.assertEqual(preview["replications"], 5)
        self.assertFalse(preview["real_deployment_authorised"])

    def test_risk_review_blocks_high_dosage(self) -> None:
        preview = preview_scenario(self.agents, self.scenario, reach=0.2, clarity=0.9, dosage=0.8, config=self.config)
        self.assertEqual(preview["governance_status"], "blocked_by_risk_review")

    def test_rejects_out_of_range_inputs(self) -> None:
        with self.assertRaises(ValueError):
            preview_scenario(self.agents, self.scenario, reach=1.2, clarity=0.8, dosage=0.3, config=self.config)


if __name__ == "__main__":
    unittest.main()
