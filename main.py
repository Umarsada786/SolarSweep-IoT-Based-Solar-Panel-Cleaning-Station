import time

import network
from machine import ADC, Pin, time_pulse_us
from umqtt.simple import MQTTClient

from station import EnergyMonitor, SolarSweepController


WIFI_SSID = "YOUR_WIFI_SSID"
WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"
MQTT_BROKER = "192.168.1.10"
MQTT_PORT = 1883
MQTT_USER = None
MQTT_PASSWORD = None
MQTT_TOPIC = b"solarsweep/telemetry"
CLIENT_ID = b"solarsweep-station"

TRIGGER_PIN = 5
ECHO_PIN = 18
PUMP_PIN = 19
VOLTAGE_ADC_PIN = 34
CURRENT_ADC_PIN = 35
TANK_DEPTH_CM = 40
MINIMUM_WATER_CM = 5
VOLTAGE_DIVIDER_SCALE = 11.0
CURRENT_ZERO_VOLTS = 1.65
CURRENT_SENSITIVITY_V_PER_A = 0.185
PUMP_ACTIVE_LOW = False
CLEANING_INTERVAL_MS = 6 * 60 * 60 * 1000
CLEANING_DURATION_MS = 30 * 1000
TELEMETRY_INTERVAL_MS = 10 * 1000


def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        deadline = time.ticks_add(time.ticks_ms(), 20000)
        while not wlan.isconnected():
            if time.ticks_diff(deadline, time.ticks_ms()) <= 0:
                raise OSError("Wi-Fi connection timed out")
            time.sleep_ms(250)
    return wlan


def read_water_level(trigger, echo):
    trigger.value(0)
    time.sleep_us(2)
    trigger.value(1)
    time.sleep_us(10)
    trigger.value(0)
    duration_us = time_pulse_us(echo, 1, 30000)
    if duration_us < 0:
        return None
    distance_cm = duration_us / 58
    if distance_cm < 2:
        return None
    return max(0, min(TANK_DEPTH_CM, TANK_DEPTH_CM - distance_cm))


class Pump:
    def __init__(self, pin):
        self.pin = pin
        self.set(False)

    def set(self, enabled):
        active = not enabled if PUMP_ACTIVE_LOW else enabled
        self.pin.value(1 if active else 0)


class MQTTReporter:
    def __init__(self):
        credentials = {"user": MQTT_USER, "password": MQTT_PASSWORD}
        self.client = MQTTClient(
            CLIENT_ID,
            MQTT_BROKER,
            port=MQTT_PORT,
            **credentials
        )
        self.connected = False

    def publish(self, topic, message):
        try:
            if not self.connected:
                self.client.connect()
                self.connected = True
            self.client.publish(topic, message.encode())
        except OSError:
            self.connected = False
            try:
                self.client.connect()
                self.connected = True
                self.client.publish(topic, message.encode())
            except OSError:
                self.connected = False
                pass


def main():
    connect_wifi()
    trigger = Pin(TRIGGER_PIN, Pin.OUT)
    echo = Pin(ECHO_PIN, Pin.IN)
    trigger.value(0)
    voltage_adc = ADC(Pin(VOLTAGE_ADC_PIN))
    current_adc = ADC(Pin(CURRENT_ADC_PIN))
    voltage_adc.atten(ADC.ATTN_11DB)
    current_adc.atten(ADC.ATTN_11DB)
    pump_pin = Pin(PUMP_PIN, Pin.OUT, value=1 if PUMP_ACTIVE_LOW else 0)
    pump = Pump(pump_pin)
    mqtt = MQTTReporter()
    energy = EnergyMonitor(
        voltage_adc,
        current_adc,
        VOLTAGE_DIVIDER_SCALE,
        CURRENT_ZERO_VOLTS,
        CURRENT_SENSITIVITY_V_PER_A,
        time.ticks_ms,
        time.ticks_diff,
    )
    controller = SolarSweepController(
        lambda: read_water_level(trigger, echo),
        energy,
        pump,
        mqtt,
        MQTT_TOPIC,
        time.ticks_ms,
        time.ticks_diff,
        MINIMUM_WATER_CM,
        CLEANING_INTERVAL_MS,
        CLEANING_DURATION_MS,
        TELEMETRY_INTERVAL_MS,
    )
    while True:
        controller.step()
        time.sleep_ms(250)


if __name__ == "__main__":
    main()
