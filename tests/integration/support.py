"""Shared lifecycle and protocol helpers for integration tests.

The helpers deliberately do not start at import time. Each unittest module
owns its Compose project and tears it down in ``tearDownClass``.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from threading import Event, Lock
from typing import Any

import paho.mqtt.client as mqtt


ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "docker-compose.yml"
OVERLAY = Path(__file__).resolve().with_name("docker-compose.integration.yml")


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class IntegrationEnvironment:
    """Private Compose project for one unittest module."""

    def __init__(self, services: tuple[str, ...]):
        self.services = services
        self.project = f"airguard-it-{os.getpid()}-{uuid.uuid4().hex[:8]}"
        self.ports = {
            "mqtt": free_port(),
            "adaptor": free_port(),
            "dashboard": free_port(),
            "decision": free_port(),
            "catalog": free_port(),
            "prediction": free_port(),
        }
        self._compose_env = {
            **os.environ,
            "INTEGRATION_MQTT_PORT": str(self.ports["mqtt"]),
            "INTEGRATION_ADAPTOR_PORT": str(self.ports["adaptor"]),
            "INTEGRATION_DASHBOARD_PORT": str(self.ports["dashboard"]),
            "INTEGRATION_DECISION_PORT": str(self.ports["decision"]),
            "INTEGRATION_CATALOG_PORT": str(self.ports["catalog"]),
            "INTEGRATION_PREDICTION_PORT": str(self.ports["prediction"]),
        }

    def _compose(self, *args: str) -> list[str]:
        return [
            "docker",
            "compose",
            "--project-name",
            self.project,
            "--env-file",
            str(ROOT / ".env"),
            "--file",
            str(COMPOSE),
            "--file",
            str(OVERLAY),
            *args,
        ]

    def start(self) -> None:
        # Build/start is performed only when an integration test is explicitly
        # run. This module itself is never invoked during repository auditing.
        subprocess.run(
            self._compose("up", "--detach", "--build", *self.services),
            cwd=ROOT,
            env=self._compose_env,
            check=True,
        )
        self.wait_tcp(self.ports["mqtt"])

    def stop(self) -> None:
        subprocess.run(
            self._compose("down", "--volumes", "--remove-orphans"),
            cwd=ROOT,
            env=self._compose_env,
            check=False,
        )

    def wait_tcp(self, port: int, timeout: float = 60.0) -> None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=1):
                    return
            except OSError:
                time.sleep(0.25)
        raise TimeoutError(f"Timed out waiting for TCP port {port}")

    def wait_http(self, port: int, path: str = "/health", timeout: float = 60.0) -> dict[str, Any]:
        deadline = time.monotonic() + timeout
        url = f"http://127.0.0.1:{port}{path}"
        last_error: Exception | None = None
        while time.monotonic() < deadline:
            try:
                with urllib.request.urlopen(url, timeout=2) as response:
                    return json.loads(response.read().decode("utf-8"))
            except Exception as exc:  # service may still be starting
                last_error = exc
                time.sleep(0.5)
        raise TimeoutError(f"Timed out waiting for {url}: {last_error}")


class MqttCollector:
    """Small paho-based collector with explicit connect/cleanup semantics."""

    def __init__(self, host: str, port: int, topic: str):
        self.messages: list[tuple[str, dict[str, Any]]] = []
        self.ready = Event()
        self.lock = Lock()
        self.client = mqtt.Client(client_id=f"integration-{uuid.uuid4().hex}")
        self.client.on_connect = lambda client, userdata, flags, rc: (
            client.subscribe(topic), self.ready.set()
        )
        self.client.on_message = self._on_message
        self.client.connect(host, port, keepalive=30)
        self.client.loop_start()

    def _on_message(self, client, userdata, message) -> None:
        try:
            payload = json.loads(message.payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return
        with self.lock:
            self.messages.append((str(message.topic), payload))

    def wait_for(self, predicate, timeout: float = 10.0) -> tuple[str, dict[str, Any]]:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            with self.lock:
                for message in self.messages:
                    if predicate(message):
                        return message
            time.sleep(0.05)
        raise AssertionError("Timed out waiting for MQTT message")

    def close(self) -> None:
        self.client.loop_stop()
        self.client.disconnect()


def publish_json(host: str, port: int, topic: str, payload: dict[str, Any]) -> None:
    client = mqtt.Client(client_id=f"integration-publisher-{uuid.uuid4().hex}")
    client.connect(host, port, keepalive=30)
    client.loop_start()
    try:
        info = client.publish(topic, json.dumps(payload), qos=1)
        info.wait_for_publish(timeout=10)
    finally:
        client.loop_stop()
        client.disconnect()


def get_json(port: int, path: str) -> dict[str, Any]:
    with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))
