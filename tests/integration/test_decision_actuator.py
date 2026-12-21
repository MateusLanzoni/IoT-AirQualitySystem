import asyncio
import json
import time
import unittest
from pathlib import Path
import sys

import paho.mqtt.client as mqtt

from components.actuator import ActuatorDeviceClass, ActuatorEntityDescription
from components.actuator.airguard_actuator import AirguardActuator
from components.drivers.hardware import ActuatorDriver
from core.event_bus import Event, EventBus

DECISION_DIR = Path(__file__).resolve().parents[2] / "decision_service"
if str(DECISION_DIR) not in sys.path:
    sys.path.insert(0, str(DECISION_DIR))
from mqtt_handler import MQTTPublisher  # noqa: E402

from .support import IntegrationEnvironment


class DecisionActuatorMqttIntegrationTests(unittest.TestCase):
    """Decision MQTT serialization to a simulated actuator and feedback bus."""

    @classmethod
    def setUpClass(cls):
        cls.environment = IntegrationEnvironment(("mosquitto",))
        cls.environment.start()
        cls.bus = EventBus()
        cls.driver = ActuatorDriver(initial_state=False)
        cls.actuator = AirguardActuator(
            ActuatorEntityDescription("fan_1", "Fan 1", ActuatorDeviceClass.SWITCH, "room1"),
            cls.driver,
            cls.bus,
        )
        cls.client = mqtt.Client(client_id="integration-decision-publisher")
        cls.client.connect("127.0.0.1", cls.environment.ports["mqtt"], keepalive=30)
        cls.client.loop_start()
        cls.publisher = MQTTPublisher(cls.client)

    @classmethod
    def tearDownClass(cls):
        cls.client.loop_stop()
        cls.client.disconnect()
        cls.environment.stop()

    def _publish_and_deliver(self, command: str) -> None:
        topic = "airguard/room1/command/device/fan_1"
        # Observe the exact MQTT payload using a separate subscriber, then
        # hand the existing schema-shaped event to the production actuator
        # handler. The MQTTGateway's dynamic-port limitation is documented in
        # the report rather than changed in production code.
        observer = mqtt.Client(client_id=f"integration-observer-{command.lower()}")
        received = []
        observer.on_message = lambda client, userdata, message: received.append(
            json.loads(message.payload.decode("utf-8"))
        )
        observer.connect("127.0.0.1", self.environment.ports["mqtt"], keepalive=30)
        observer.subscribe(topic)
        observer.loop_start()
        try:
            time.sleep(0.2)
            self.publisher.publish_command(
                "room1", "fan_1", {"device_id": "fan_1", "command": command}
            )
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline and not received:
                time.sleep(0.05)
            self.assertEqual(len(received), 1)
            asyncio.run(
                self.actuator._on_command_received(
                    Event(
                        "command_received",
                        {**received[0], "room_id": "room1", "device_type": "FAN"},
                    )
                )
            )
        finally:
            observer.loop_stop()
            observer.disconnect()

    def test_turn_on_command_is_received_and_updates_simulated_actuator(self):
        self._publish_and_deliver("TURN_ON")
        self.assertTrue(self.driver.get_state())

    def test_turn_off_command_is_received_and_updates_simulated_actuator(self):
        self._publish_and_deliver("TURN_OFF")
        self.assertFalse(self.driver.get_state())


if __name__ == "__main__":
    unittest.main()
