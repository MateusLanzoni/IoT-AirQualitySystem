import json
import unittest

from components.adaptor.buffer import buffer_instance
from components.adaptor.ingress_client import process_message


class FakeMessage:
    def __init__(self, topic: str, payload: bytes):
        self.topic = topic
        self.payload = payload


class AdaptorIngressTests(unittest.TestCase):
    def setUp(self):
        buffer_instance.drain_all()

    def tearDown(self):
        buffer_instance.drain_all()

    def test_json_sensor_message_reaches_buffer(self):
        process_message(FakeMessage(
            "airguard/room1/telemetry/temperature/temp_1",
            json.dumps({"device_id": "temp_1", "value": 22.5}).encode(),
        ))

        self.assertEqual(buffer_instance.drain_all()[0]["value"], 22.5)

    def test_plain_text_actuator_state_is_normalized(self):
        process_message(FakeMessage(
            "airguard/room1/state/FAN/fan_1",
            b"ON",
        ))

        self.assertEqual(buffer_instance.drain_all()[0]["value"], 1)


if __name__ == "__main__":
    unittest.main()
