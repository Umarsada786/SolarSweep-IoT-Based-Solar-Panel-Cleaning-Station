# LAB 5 - PV panel cleaning station with an energy storage (BMS)
# Change only the lines in the SETTINGS section.
from machine import Pin, I2C, time_pulse_us
import time, json

# ---------- SETTINGS ----------
USE_MQTT = False           # step 6: False (Shell only), step 7: True
D_EMPTY_CM = 15.0          # distance from the sensor to the bottom of the EMPTY cup [cm] - measure in step 4
MIN_LEVEL_CM = 2.0         # below this water level the pump must not run (dry run)
BAT_CUTOFF_V = 6.6         # below - the BMS switches the pump off (cell protection)
BAT_RECOVER_V = 7.0        # above - the BMS allows the pump again (hysteresis)
PERIOD_S = 2               # measurement period in seconds
# ---------------------------------

i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=100000)
ADDR = 0x45
trig = Pin(16, Pin.OUT, value=0)
echo = Pin(17, Pin.IN)
relay = Pin(23, Pin.OUT, value=1)      # 1 = pump off

def reg(r):
    v = int.from_bytes(i2c.readfrom_mem(ADDR, r, 2), "big")
    return v - 65536 if v > 32767 else v

def read_power():
    i_ma = reg(0x01) * 1.0
    u = (reg(0x02) >> 3) * 0.004
    return u, i_ma, u * i_ma / 1000    # V, mA, W

def distance_cm():
    trig.value(0); time.sleep_us(5)
    trig.value(1); time.sleep_us(10)
    trig.value(0)
    t = time_pulse_us(echo, 1, 30000)
    return None if t < 0 else t * 0.0343 / 2

def soc_percent(u):                    # a very simple model: 6.4 V = 0 %, 8.4 V = 100 %
    return max(0, min(100, round((u - 6.4) / 2.0 * 100)))

pump_request = False                   # does the operator want to clean the panels
bat_ok = True
energy_wh = 0.0
last = time.ticks_ms()

client = None
if USE_MQTT:
    import network, config
    from umqtt.simple import MQTTClient
    wlan = network.WLAN(network.STA_IF); wlan.active(True)
    wlan.connect(config.WIFI_SSID, config.WIFI_PASSWORD)
    for _ in range(20):
        if wlan.isconnected():
            break
        time.sleep(1)
    print("Wi-Fi:", wlan.isconnected(), wlan.ifconfig()[0])
    TOPIC = config.PREFIX + "/station"
    CMD = config.PREFIX + "/pump"
    def on_msg(topic, msg):
        global pump_request
        pump_request = (msg == b"on")
        print("command:", msg)
    client = MQTTClient("pwr-iotlab-" + config.WORKSTATION + "-l5", config.BROKER,
                        port=config.BROKER_PORT, keepalive=30)
    client.set_last_will(config.PREFIX + "/status", b"offline", retain=True)
    client.set_callback(on_msg)
    client.connect()
    client.subscribe(CMD)
    client.publish(config.PREFIX + "/status", b"online", retain=True)
    print("MQTT: publishing to", TOPIC, "- commands on", CMD, "(on / off)")
else:
    pump_request = True                # without MQTT: the pump runs whenever it is allowed

while True:
    if client:
        client.check_msg()
    u, i_ma, p_w = read_power()
    now = time.ticks_ms()
    energy_wh += p_w * time.ticks_diff(now, last) / 3600000
    last = now
    d = distance_cm()
    level = None if d is None else round(D_EMPTY_CM - d, 1)

    # BMS with hysteresis
    if u < BAT_CUTOFF_V:
        bat_ok = False
    elif u > BAT_RECOVER_V:
        bat_ok = True
    water_ok = level is not None and level > MIN_LEVEL_CM
    pump = pump_request and bat_ok and water_ok
    relay.value(0 if pump else 1)

    alarm = []
    if not bat_ok: alarm.append("low battery")
    if not water_ok: alarm.append("no water")
    data = {"u_bat": round(u, 2), "i_ma": round(i_ma), "p_mw": round(p_w * 1000),
            "soc": soc_percent(u), "e_wh": round(energy_wh, 4), "level_cm": level,
            "pump": int(pump), "alarm": ", ".join(alarm) or "ok"}
    print(data)
    if client:
        client.publish(TOPIC, json.dumps(data))
    time.sleep(PERIOD_S)
