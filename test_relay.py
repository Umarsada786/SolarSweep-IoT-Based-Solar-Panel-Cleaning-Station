# LAB 5, step 5 - relay test (pump = LED)
# IN1 -> 15a (D23). The relay switches on at 0 and off at 1.
from machine import Pin
import time

relay = Pin(23, Pin.OUT, value=1)      # 1 = off (safe state)
for i in range(3):
    relay.value(0); print("pump ON");  time.sleep(2)
    relay.value(1); print("pump off"); time.sleep(2)
