import unittest

from .support import IntegrationEnvironment, get_json


class DecisionPredictionIntegrationTests(unittest.TestCase):
    """Prediction service availability and HTTP boundary checks."""

    @classmethod
    def setUpClass(cls):
        cls.environment = IntegrationEnvironment(("prediction-service",))
        cls.environment.start()
        cls.environment.wait_http(cls.environment.ports["prediction"])

    @classmethod
    def tearDownClass(cls):
        cls.environment.stop()

    def test_prediction_health_reports_dependency_configuration(self):
        body = get_json(self.environment.ports["prediction"], "/health")
        self.assertEqual(body.get("status"), "ok")
        self.assertIn("dependencies", body)


if __name__ == "__main__":
    unittest.main()
