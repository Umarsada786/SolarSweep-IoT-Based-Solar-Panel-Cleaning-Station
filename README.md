# SolarSweep IoT Solar Panel Cleaning Station

ESP32 MicroPython controller for scheduled solar-panel cleaning with solar
energy telemetry, ultrasonic tank-level monitoring, pump dry-run protection,
and MQTT reporting.

## Hardware and wiring

The pin defaults in `main.py` target an ESP32. Change them there to match your
board and wiring.

| Function | ESP32 pin | Notes |
| --- | --- | --- |
| HC-SR04 trigger | GPIO 5 | Sensor VCC and ground to suitable supply and common ground |
| HC-SR04 echo | GPIO 18 | **Use a voltage divider** to reduce a 5 V echo to 3.3 V |
| Pump relay input | GPIO 19 | Use a properly rated relay/driver; do not power a pump from a GPIO |
| Solar voltage ADC | GPIO 34 | Use a divider sized for the panel's maximum voltage |
| Solar current ADC | GPIO 35 | Connect a current sensor compatible with the ADC input range |

Use a protected low-voltage DC supply for the ESP32 and a common ground for
the sensor and ADC circuits. Install appropriate fusing and isolation for the
pump and solar panel. Never connect panel voltage directly to an ESP32 pin.

Mount the ultrasonic sensor at the top of the tank. Set `TANK_DEPTH_CM` to
the distance from the sensor to the tank bottom. The pump runs only when the
measured water depth is at least `MINIMUM_WATER_CM`. A timeout or invalid
reading is treated as unsafe and keeps the pump off. Cleaning runs every
`CLEANING_INTERVAL_MS` for `CLEANING_DURATION_MS`.

## Configuration and run

1. Install ESP32 MicroPython firmware that includes `umqtt.simple`.
2. Set `WIFI_SSID`, `WIFI_PASSWORD`, `MQTT_BROKER`, and optional MQTT
   credentials in `main.py`. Keep real credentials out of source control.
3. Calibrate `VOLTAGE_DIVIDER_SCALE`, `CURRENT_ZERO_VOLTS`, and
   `CURRENT_SENSITIVITY_V_PER_A` for the installed sensors.
4. Copy `main.py` and `station.py` to the ESP32 filesystem and run `main.py`
   (or configure it as `boot.py`).

The controller publishes JSON to `solarsweep/telemetry` every 10 seconds by
default. Fields include `water_level_cm`, `pump_on`, `voltage_v`, `current_a`,
`power_w`, and accumulated `energy_wh`. Change `MQTT_TOPIC` and
`TELEMETRY_INTERVAL_MS` to suit the broker and monitoring system.

## Tests

Run the host-side controller tests with:

```sh
python -m unittest discover -s tests
```