import unittest

from .support import IntegrationEnvironment, get_json


class DashboardIntegrationTests(unittest.TestCase):
    """Dashboard API health boundary; snapshot is data-dependent."""

    @classmethod
    def setUpClass(cls):
        cls.environment = IntegrationEnvironment(("dashboard-service",))
        cls.environment.start()
        cls.environment.wait_http(cls.environment.ports["dashboard"])

    @classmethod
    def tearDownClass(cls):
        cls.environment.stop()

    def test_dashboard_health(self):
        body = get_json(self.environment.ports["dashboard"], "/health")
        self.assertEqual(body.get("status"), "ok")


if __name__ == "__main__":
    unittest.main()
