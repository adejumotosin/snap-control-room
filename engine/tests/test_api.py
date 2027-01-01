from __future__ import annotations

import unittest

try:
    from fastapi.testclient import TestClient

    from api.main import app
except (ImportError, RuntimeError):
    # Optional: pip install -e ".[api,dev]". Recent Starlette raises RuntimeError
    # (not ImportError) when its HTTP client dependency is missing.
    TestClient = None


@unittest.skipIf(TestClient is None, "fastapi test client is not installed")
class LocalApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_health_reports_version_and_method(self) -> None:
        body = self.client.get("/api/health").json()
        self.assertEqual(body["mode"], "local")
        self.assertEqual(body["preview_method"], "engine_run")

    def test_preview_runs_the_engine(self) -> None:
        response = self.client.post("/api/scenario/preview", json={"reach": 0.62, "clarity": 0.85, "dosage": 0.45})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["method"], "engine_run")
        self.assertEqual(body["replications"], 5)
        self.assertFalse(body["real_deployment_authorised"])
        # At the committed scenario's inputs the preview must equal the committed run.
        summary = self.client.get("/api/phase/overview").json()
        self.assertEqual(body["saturation_score"], summary["saturation"]["score"])
        self.assertEqual(body["adoption_rate"], round(100 * summary["simulation"]["mean_adoption_rate"], 2))

    def test_preview_validates_inputs(self) -> None:
        response = self.client.post("/api/scenario/preview", json={"reach": 2, "clarity": 0.5, "dosage": 0.5})
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
