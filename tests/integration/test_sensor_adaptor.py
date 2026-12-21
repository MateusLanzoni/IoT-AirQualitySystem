import time
import unittest
from threading import Event

import paho.mqtt.client as mqtt

from components.adaptor.buffer import buffer_instance
from components.adaptor.ingress_client import process_message

from .support import IntegrationEnvironment, MqttCollector, publish_json


class SensorAdaptorMqttIntegrationTests(unittest.TestCase):
    """Sensor-shaped MQTT traffic through the real broker and adaptor parser."""

    @classmethod
    def setUpClass(cls):
        cls.environment = IntegrationEnvironment(("mosquitto",))
        cls.environment.start()

    @classmethod
    def tearDownClass(cls):
        cls.environment.stop()

    def setUp(self):
        buffer_instance.drain_all()

    def tearDown(self):
        buffer_instance.drain_all()

    def test_sensor_payload_reaches_adaptor_ingress_and_buffer(self):
        topic = "airguard/room1/telemetry/temperature/temp_1"
        collector = MqttCollector("127.0.0.1", self.environment.ports["mqtt"], topic)
        self.assertTrue(collector.ready.wait(10))
        payload = {"device_id": "temp_1", "value": 23.5, "timestamp": int(time.time())}

        # The collector proves broker delivery; the existing adaptor parser is
        # applied to the delivered MQTT message without changing production code.
        parser_client = mqtt.Client(client_id="integration-adaptor-parser")
        parser_ready = Event()
        parser_client.on_connect = lambda client, userdata, flags, rc: parser_ready.set()
        parser_client.on_message = lambda client, userdata, message: process_message(message)
        parser_client.connect("127.0.0.1", self.environment.ports["mqtt"], keepalive=30)
        parser_client.subscribe(topic)
        parser_client.loop_start()
        try:
            self.assertTrue(parser_ready.wait(10))
            publish_json("127.0.0.1", self.environment.ports["mqtt"], topic, payload)
            collector.wait_for(lambda item: item[0] == topic and item[1] == payload)
            deadline = time.monotonic() + 10
            events = []
            while time.monotonic() < deadline and not events:
                events = buffer_instance.drain_all()
                time.sleep(0.05)
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["topic"], topic)
            self.assertEqual(events[0]["value"], 23.5)
        finally:
            parser_client.loop_stop()
            parser_client.disconnect()
            collector.close()


if __name__ == "__main__":
    unittest.main()
