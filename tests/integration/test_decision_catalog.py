import unittest

from .support import IntegrationEnvironment, get_json


class DecisionCatalogIntegrationTests(unittest.TestCase):
    """Catalog HTTP contract used by Decision and other internal services."""

    @classmethod
    def setUpClass(cls):
        cls.environment = IntegrationEnvironment(("catalog-service",))
        cls.environment.start()
        cls.environment.wait_http(cls.environment.ports["catalog"])

    @classmethod
    def tearDownClass(cls):
        cls.environment.stop()

    def test_catalog_health_and_rooms_envelope(self):
        health = get_json(self.environment.ports["catalog"], "/health")
        rooms = get_json(self.environment.ports["catalog"], "/rooms")
        self.assertEqual(health.get("status"), "ok")
        self.assertIn("code", rooms)
        self.assertIn("data", rooms)


if __name__ == "__main__":
    unittest.main()
