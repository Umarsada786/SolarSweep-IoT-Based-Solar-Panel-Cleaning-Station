# LAB 5, step 4 - test of the HC-SR04 distance sensor
# Trig -> 6a (D16); Echo -> 30a -> divider 1 kOhm / 2.2 kOhm -> 33a -> 7a (D17)
from machine import Pin, time_pulse_us
import time

trig = Pin(16, Pin.OUT, value=0)
echo = Pin(17, Pin.IN)

def distance_cm():
    trig.value(0); time.sleep_us(5)
    trig.value(1); time.sleep_us(10)   # a 10 us pulse starts the measurement
    trig.value(0)
    t = time_pulse_us(echo, 1, 30000)  # echo return time [us], max. 30 ms
    if t < 0:
        return None                    # no echo
    return t * 0.0343 / 2              # speed of sound 343 m/s, there and back

while True:
    d = distance_cm()
    print("distance:", "no echo" if d is None else "{:.1f} cm".format(d))
    time.sleep(0.5)
