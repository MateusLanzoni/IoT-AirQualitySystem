# Integration tests

These tests use `unittest` and create a private Docker Compose project for
each test module. The project name is process/UUID-scoped, and host ports are
allocated dynamically. The test process starts the requested services and
always calls `docker compose down --volumes --remove-orphans` in
`tearDownClass`.

The two core MQTT tests use the real Mosquitto broker. The actuator is the
existing simulated `ActuatorDriver`; no physical device is required. The
Telegram test keeps the external HTTP boundary out of scope. The current
test set does not invent a `critical` command field because the production
Command schema has no such field.

Install only the test harness dependencies in an isolated Python 3.11 test
environment:

```bash
python3.11 -m venv .venv-integration
. .venv-integration/bin/activate
python -m pip install -r tests/integration/requirements.txt
```

Run all integration tests (this starts/builds only the private test Compose
projects and cleans them up afterward):

```bash
python -m unittest discover -s tests/integration -p 'test_*.py' -v
```

Run only the two core MQTT paths:

```bash
python -m unittest \
  tests.integration.test_sensor_adaptor \
  tests.integration.test_decision_actuator -v
```

The requested audit turn does not execute these commands or build images.
