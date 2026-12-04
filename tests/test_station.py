import json
import unittest

from station import EnergyMonitor, SolarSweepController


class Clock:
    def __init__(self):
        self.now = 0

    def ticks_ms(self):
        return self.now

    @staticmethod
    def ticks_diff(new, old):
        return new - old


class ADC:
    def __init__(self, value):
        self.value = value

    def read_u16(self):
        return self.value


class Pump:
    def __init__(self):
        self.states = []

    def set(self, enabled):
        self.states.append(enabled)


class MQTT:
    def __init__(self):
        self.messages = []

    def publish(self, topic, message):
        self.messages.append((topic, json.loads(message)))


class Energy:
    def read(self):
        return {
            "voltage_v": 18.0,
            "current_a": 1.0,
            "power_w": 18.0,
            "energy_wh": 0.01,
        }


class FailedEnergy:
    def read(self):
        raise OSError("ADC read failed")


class StationTests(unittest.TestCase):
    def test_energy_monitor_converts_samples_and_accumulates_energy(self):
        clock = Clock()
        voltage_adc = ADC(32768)
        current_adc = ADC(65535)
        monitor = EnergyMonitor(
            voltage_adc,
            current_adc,
            voltage_scale=10,
            current_zero_volts=1.65,
            current_sensitivity=0.185,
            clock_ms=clock.ticks_ms,
            ticks_diff=clock.ticks_diff,
        )

        first = monitor.read()
        clock.now = 3600000
        second = monitor.read()

        self.assertAlmostEqual(first["voltage_v"], 16.5, places=1)
        self.assertGreater(first["current_a"], 8.0)
        self.assertGreater(second["energy_wh"], 0)

    def test_pump_cycles_only_with_safe_water_and_stops_at_duration(self):
        clock = Clock()
        level = [20]
        pump = Pump()
        mqtt = MQTT()
        controller = SolarSweepController(
            lambda: level[0],
            Energy(),
            pump,
            mqtt,
            "solarsweep/telemetry",
            clock.ticks_ms,
            clock.ticks_diff,
            minimum_water_cm=5,
            cleaning_interval_ms=100,
            cleaning_duration_ms=50,
            telemetry_interval_ms=1000,
        )

        clock.now = 100
        payload = controller.step()
        self.assertEqual(pump.states, [True])
        self.assertTrue(payload["pump_on"])
        self.assertEqual(mqtt.messages[0][0], "solarsweep/telemetry")

        clock.now = 150
        controller.step()
        self.assertEqual(pump.states, [True, False])

        clock.now = 200
        level[0] = 4
        controller.step()
        self.assertEqual(pump.states, [True, False])

    def test_invalid_or_failed_water_reading_stops_pump(self):
        clock = Clock()
        level = [15]
        pump = Pump()

        def read_level():
            if level[0] == "error":
                raise OSError("sensor error")
            return level[0]

        controller = SolarSweepController(
            read_level,
            Energy(),
            pump,
            MQTT(),
            "topic",
            clock.ticks_ms,
            clock.ticks_diff,
            minimum_water_cm=5,
            cleaning_interval_ms=10,
            cleaning_duration_ms=100,
            telemetry_interval_ms=1000,
        )

        clock.now = 10
        controller.step()
        level[0] = "error"
        clock.now = 11
        controller.step()

        self.assertEqual(pump.states, [True, False])

    def test_energy_sensor_failure_stops_pump(self):
        clock = Clock()
        pump = Pump()
        controller = SolarSweepController(
            lambda: 15,
            FailedEnergy(),
            pump,
            MQTT(),
            "topic",
            clock.ticks_ms,
            clock.ticks_diff,
            minimum_water_cm=5,
            cleaning_interval_ms=10,
            cleaning_duration_ms=100,
            telemetry_interval_ms=1000,
        )

        clock.now = 10
        payload = controller.step()

        self.assertEqual(pump.states, [True, False])
        self.assertFalse(payload["pump_on"])

    def test_insufficient_water_prevents_cleaning(self):
        clock = Clock()
        pump = Pump()
        controller = SolarSweepController(
            lambda: 4,
            Energy(),
            pump,
            MQTT(),
            "topic",
            clock.ticks_ms,
            clock.ticks_diff,
            minimum_water_cm=5,
            cleaning_interval_ms=10,
            cleaning_duration_ms=100,
            telemetry_interval_ms=1000,
        )

        clock.now = 10
        payload = controller.step()

        self.assertEqual(pump.states, [])
        self.assertFalse(payload["pump_on"])


if __name__ == "__main__":
    unittest.main()
