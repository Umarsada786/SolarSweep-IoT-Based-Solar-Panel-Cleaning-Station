# LAB 5, step 3 - test of the I2C power meter DFRobot SEN0291 (INA219 chip)
# SDA -> 11a (D21), SCL -> 14a (D22), VCC -> lower + rail (3.3 V), GND -> - rail
from machine import Pin, I2C
import time

i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=100000)
found = i2c.scan()
print("I2C devices:", [hex(a) for a in found])
ADDR = 0x45 if 0x45 in found else (found[0] if found else None)
if ADDR is None:
    raise SystemExit("No meter on I2C - check the SDA, SCL, VCC, GND wires")

def reg(r):
    v = int.from_bytes(i2c.readfrom_mem(ADDR, r, 2), "big")
    return v - 65536 if v > 32767 else v

while True:
    shunt = reg(0x01)                  # 1 unit = 10 uV across the 0.01 Ohm resistor = 1 mA
    bus = (reg(0x02) >> 3) * 0.004     # voltage after the meter [V]
    i_ma = shunt * 1.0                 # current [mA]
    p_mw = bus * i_ma                  # power [mW]
    print("U = {:.2f} V   I = {:.0f} mA   P = {:.0f} mW".format(bus, i_ma, p_mw))
    time.sleep(1)
