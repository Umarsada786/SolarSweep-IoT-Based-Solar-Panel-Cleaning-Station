LAB 5 - project: PV panel cleaning station powered from an energy storage
==========================================================================

Files:
  test_meter.py    step 3 - I2C power meter SEN0291: U, I, P
  test_hcsr04.py   step 4 - HC-SR04 distance sensor
  test_relay.py    step 5 - relay and the "pump" (LED)
  station.py       steps 6-7 - station program (BMS, dry run, MQTT)

The board must have (from LAB 3): config.py (NAWA-PWr, broker.hivemq.com, WORKSTATION)
and the lib folder with the umqtt library.

In station.py change only the SETTINGS section:
  USE_MQTT    False in step 6, True in step 7
  D_EMPTY_CM  distance from the sensor to the bottom of the empty cup (step 4)

MQTT topics:
  pwr/iot/stXX/station  station data (JSON)
  pwr/iot/stXX/pump     command: on / off
  pwr/iot/stXX/status   online / offline (last will)
