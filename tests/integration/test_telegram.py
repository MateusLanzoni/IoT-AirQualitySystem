import unittest
import time
from threading import Event
from unittest.mock import patch

import paho.mqtt.client as mqtt

from telegram_notifier import main as notifier

from .support import IntegrationEnvironment, publish_json


class TelegramIntegrationTests(unittest.TestCase):
    """MQTT alert delivery with Telegram HTTP kept behind a mock boundary."""

    @classmethod
    def setUpClass(cls):
        cls.environment = IntegrationEnvironment(("mosquitto",))
        cls.environment.start()

    @classmethod
    def tearDownClass(cls):
        cls.environment.stop()

    def test_alert_is_formatted_and_forwarded_to_mock_telegram(self):
        topic = "alert/room1"
        payload = {"type": "command_timeout", "device_id": "fan_1", "message": "test"}
        forwarded = Event()

        subscriber = mqtt.Client(client_id="integration-telegram-notifier")
        subscriber.on_connect = lambda client, userdata, flags, rc: client.subscribe(topic)

        def on_message(client, userdata, message):
            class Message:
                topic = message.topic
                payload = message.payload

            notifier._on_message(None, None, Message())
            forwarded.set()

        subscriber.on_message = on_message
        subscriber.connect("127.0.0.1", self.environment.ports["mqtt"], keepalive=30)
        subscriber.loop_start()
        try:
            with patch.object(notifier, "_send_telegram_message") as send:
                time.sleep(0.2)
                publish_json("127.0.0.1", self.environment.ports["mqtt"], topic, payload)
                self.assertTrue(forwarded.wait(10))
                send.assert_called_once()
                self.assertIn("command_timeout", send.call_args.args[0])
                self.assertIn("fan_1", send.call_args.args[0])
        finally:
            subscriber.loop_stop()
            subscriber.disconnect()


if __name__ == "__main__":
    unittest.main()
