# SolarSweep

SolarSweep is a MicroPython lab prototype for a battery-powered solar panel cleaning station. An LED represents the pump. The controller checks water level and battery voltage before activating the relay.

[Download the lab instructions](LAB5_instructions_EN.docx) · [Original project notes](README.txt)

## Run the station

1. Follow the lab guide to connect the hardware and load MicroPython.
2. Run `test_meter.py` to check the SEN0291 power meter, then `test_relay.py` to check the LED.
3. Run `test_hcsr04.py` with the reservoir empty. Set `D_EMPTY_CM` in `station.py` to the measured distance in centimetres.
4. Run `station.py`. By default the relay switches on whenever both checks pass. The shell prints measurements and alarms every two seconds.

The water level must exceed 2 cm. A missing distance reading disables the relay. Battery voltage below 6.6 V disables the relay until voltage rises above 7.0 V. These are the supplied lab settings. The charge percentage is a rough voltage-based estimate.

## Optional MQTT control

Install `umqtt.simple` on the board and set `USE_MQTT = True`. Supply a local `config.py` with `WIFI_SSID`, `WIFI_PASSWORD`, `BROKER`, `BROKER_PORT`, `WORKSTATION` and `PREFIX`. Keep credentials out of Git.

| Topic under your prefix | Purpose |
| --- | --- |
| `/station` | JSON measurements, energy use, relay state and alarms |
| `/pump` | Send lowercase `on` or `off`. An on request still requires both checks to pass. |
| `/status` | Online announcement and offline last will |

Use the LED for public broker demonstrations. Other clients may be able to publish pump commands.
