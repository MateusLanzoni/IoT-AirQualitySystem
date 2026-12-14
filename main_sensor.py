import logging
import asyncio
import os
import sys
import httpx
import yaml
import os

# Sensor
from components.sensor.airguard_sensor import AirguardSensor
from components.sensor import SensorEntityDescription, SensorDeviceClass
from components.drivers.hardware import SensorDriver

# Actuator
from components.actuator.airguard_actuator import AirguardActuator
from components.actuator import ActuatorEntityDescription, ActuatorDeviceClass
from components.drivers.hardware import ActuatorDriver

# Event bus
from core.event_bus import EventBus
from components.mqtt.client import MQTTGateway
from components.mqtt.const import EVENT_STATE_CHANGED

_LOGGER = logging.getLogger(__name__)

# Setup sensors from catalog
def setup_sensors_from_catalog(config_list: list, bus: EventBus) -> list:
    sensors = []
    for item in config_list:
        # Dynamically create descriptions based on config
        desc = SensorEntityDescription(
            room_id= item["room_id"],
            key = item["key"],
            name = item["name"],
            device_class = SensorDeviceClass(item["device_class"]),
            native_unit_of_measurement = item["unit"]
        )

        # Create sensor driver with full config (base_val, noise, effects)
        driver = SensorDriver(
            sensor_key=item["key"],
            sensor_config=item,
            bus=bus
        )

        # Create the sensor instance with the dynamically created description and driver
        sensors.append(AirguardSensor(description=desc, driver=driver, bus=bus))
    return sensors

# Read sensors config from catalog
async def get_devices_from_catalog(url: str, timeout: float = 10.0)-> list:
    """Fetch device configurations from the catalog service."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{url}/devices")
            if response.status_code == 200:
                data = response.json()
                return data.get("data", [])
            _LOGGER.warning(f"Catalog returned status {response.status_code} or empty device list.")
    except Exception as e:
        _LOGGER.warning(f"Failed to connect to Catalog at {url}: {e}")
        return []

# Setup actuators from catalog
def setup_actuators_from_catalog(config_list: list, bus: EventBus) -> list:
    actuators = []
    for item in config_list:
        device_class = item.get("device_class") or item.get("type")
        if not device_class:
            raise KeyError(f"Missing device class for actuator config: {item}")

        desc = ActuatorEntityDescription(
            room_id= item["room_id"],
            key = item["key"],
            name=item["name"],
            device_class=ActuatorDeviceClass(device_class)
        )
        driver = ActuatorDriver()
        actuators.append(AirguardActuator(description=desc, driver=driver, bus=bus))
    return actuators


async def main():
    # Load sensor-specific parameters from configuration file
    config_path = os.path.join(
        os.path.dirname(__file__), "components", "drivers", "sensor_value_config.yaml"
    )
    with open(config_path, "r", encoding="utf-8") as f:
        sensor_config_data = yaml.safe_load(f)
    # Create mapping: sensor_key → sensor_config
    sensor_params_map = {s["device_class"]: s for s in sensor_config_data.get("sensors", [])}

    # Load configuration from YAML file ,later catalog from outside
    catalog_url = os.getenv(
        "CATALOG_SERVICE_URL",
        os.getenv("CATALOG_BASE_URL", "http://catalog-service:8001"),
    )
    all_devices = await get_devices_from_catalog(catalog_url)
    while not all_devices:
        _LOGGER.warning("Catalog has no devices yet; retrying in 5 seconds.")
        await asyncio.sleep(5)
        all_devices = await get_devices_from_catalog(catalog_url)

    # Separate sensors and actuators based on device_class
    sensors_config = [d for d in all_devices if d["category"] == "sensor"]
    actuators_config = [d for d in all_devices if d["category"] == "actuator"]

    # Merge sensor-specific parameters into sensor config from catalog
    for sensor_conf in sensors_config:
        sensor_type = sensor_conf["device_class"]
        if sensor_type in sensor_params_map:
            sensor_conf.update(sensor_params_map[sensor_type])

    # Initialize the event bus only once
    bus = EventBus()

    # Boot the MQTT Gateway
    mqtt_gateway = MQTTGateway(bus)
    asyncio.create_task(mqtt_gateway.start())

    # test , listen to all state change events and print them out
    # bus.async_listen(EVENT_STATE_CHANGED, test_bus_monitor)
    
    # Initialize sensors and actuators, and register them to the bus
    all_sensors = setup_sensors_from_catalog(sensors_config, bus)
    all_actuators = setup_actuators_from_catalog(actuators_config, bus)

    _LOGGER.info(f"Initialized {len(all_sensors)} sensors with Event Bus")
    _LOGGER.info(f"Initialized {len(all_actuators)} actuators with Event Bus")

    while True:
        # Trigger sensors to read hardware
        for sensor in all_sensors:
            await sensor.async_update()   # Update each sensor to fetch the latest value from the simulator

        # Trigger actuators to update
        for actuator in all_actuators:
            await actuator.async_update() # Update each actuator to fetch the latest state from the simulator

        await asyncio.sleep(30)            # Wait for 30 seconds before the next update cycle

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())