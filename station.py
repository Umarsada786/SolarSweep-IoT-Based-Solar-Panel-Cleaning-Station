import json


class EnergyMonitor:
    def __init__(
        self,
        voltage_adc,
        current_adc,
        voltage_scale,
        current_zero_volts,
        current_sensitivity,
        clock_ms,
        ticks_diff,
        reference_voltage=3.3,
    ):
        self.voltage_adc = voltage_adc
        self.current_adc = current_adc
        self.voltage_scale = voltage_scale
        self.current_zero_volts = current_zero_volts
        self.current_sensitivity = current_sensitivity
        self.clock_ms = clock_ms
        self.ticks_diff = ticks_diff
        self.reference_voltage = reference_voltage
        self.energy_wh = 0.0
        self._last_ms = None
        self._last_power_w = 0.0

    def read(self):
        voltage = (
            self.voltage_adc.read_u16()
            * self.reference_voltage
            / 65535
            * self.voltage_scale
        )
        current_sensor_volts = (
            self.current_adc.read_u16() * self.reference_voltage / 65535
        )
        current = max(
            0.0,
            (current_sensor_volts - self.current_zero_volts)
            / self.current_sensitivity,
        )
        power = voltage * current
        now = self.clock_ms()
        if self._last_ms is not None:
            elapsed_ms = self.ticks_diff(now, self._last_ms)
            if elapsed_ms > 0:
                self.energy_wh += (
                    (self._last_power_w + power) / 2 * elapsed_ms / 3600000
                )
        self._last_ms = now
        self._last_power_w = power
        return {
            "voltage_v": round(voltage, 2),
            "current_a": round(current, 2),
            "power_w": round(power, 2),
            "energy_wh": round(self.energy_wh, 4),
        }


class SolarSweepController:
    def __init__(
        self,
        read_water_level_cm,
        energy_monitor,
        pump,
        mqtt,
        topic,
        clock_ms,
        ticks_diff,
        minimum_water_cm,
        cleaning_interval_ms,
        cleaning_duration_ms,
        telemetry_interval_ms,
    ):
        self.read_water_level_cm = read_water_level_cm
        self.energy_monitor = energy_monitor
        self.pump = pump
        self.mqtt = mqtt
        self.topic = topic
        self.clock_ms = clock_ms
        self.ticks_diff = ticks_diff
        self.minimum_water_cm = minimum_water_cm
        self.cleaning_interval_ms = cleaning_interval_ms
        self.cleaning_duration_ms = cleaning_duration_ms
        self.telemetry_interval_ms = telemetry_interval_ms
        self._last_cleaning_ms = clock_ms()
        self._last_publish_ms = None
        self._pump_on = False

    def _set_pump(self, enabled):
        if self._pump_on != enabled:
            self.pump.set(enabled)
            self._pump_on = enabled

    def step(self):
        now = self.clock_ms()
        try:
            water_level = self.read_water_level_cm()
        except Exception:
            water_level = None
        if water_level is not None and water_level < 0:
            water_level = None

        if self._pump_on:
            elapsed = self.ticks_diff(now, self._last_cleaning_ms)
            if water_level is None or not (
                water_level >= self.minimum_water_cm
            ):
                self._set_pump(False)
            elif elapsed >= self.cleaning_duration_ms:
                self._set_pump(False)
        elif (
            water_level is not None
            and water_level >= self.minimum_water_cm
            and self.ticks_diff(now, self._last_cleaning_ms)
            >= self.cleaning_interval_ms
        ):
            self._last_cleaning_ms = now
            self._set_pump(True)

        try:
            energy = self.energy_monitor.read()
        except Exception:
            self._set_pump(False)
            energy = {}

        if (
            self._last_publish_ms is None
            or self.ticks_diff(now, self._last_publish_ms)
            >= self.telemetry_interval_ms
        ):
            payload = {
                "water_level_cm": water_level,
                "pump_on": self._pump_on,
            }
            payload.update(energy)
            self.mqtt.publish(self.topic, json.dumps(payload))
            self._last_publish_ms = now
            return payload
        return None
