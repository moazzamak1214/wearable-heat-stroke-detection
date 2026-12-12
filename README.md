# Wearable Heat Stroke Detection and Cooling Helmet

A safety helmet that senses head temperature, warns the wearer, and switches on a Peltier cooler above 38 °C. This repository accompanies the paper:

> M. Khan, M. Qureshi, A. Hasib, M. Faiz, H. Sarwar, F. Shamim. **Development of a Wearable Heat Stroke Detection and Controlling System.** *Pakistan Journal of Science*, 75(4), 645–651, 2023. [doi:10.57041/pjs.v75i04.1036](https://doi.org/10.57041/pjs.v75i04.1036)

<p align="center">
  <img src="docs/images/prototype.png" height="300" alt="White safety helmet containing the prototype">
  <img src="docs/images/workflow.png" height="300" alt="Flowchart: sensed temperature, PID controller, then vibrator and Peltier on if above 38 degrees">
</p>

> **Research prototype, not a medical device.** Heat stroke is an emergency. Do not rely on this project to prevent, detect or treat it.

## What is original and what was rebuilt

The final sketch used in the study is not included here, so this repository separates original material from rebuilt code:

| Part | Status |
|---|---|
| [`firmware/prototype_v1_lm35`](firmware/prototype_v1_lm35) | **Original** early sketch from November 2022, unmodified. It uses an LM35 sensor and bench-test thresholds of 30 and 60 °C. |
| [`data/trial.csv`](data/trial.csv) | **Original** measurements from Tables 1 and 2 of the paper. |
| [`firmware/heat_stroke_helmet`](firmware/heat_stroke_helmet) | **Re-implementation** written from the paper's description, PID gains, set point and circuit diagram. It compiles for the Arduino Uno but has not been run on the helmet. The study results did not come from this code. |
| [`heatstroke/`](heatstroke) | **New** Python code: controller port, simulation, statistics and a telemetry reader. |

The paper also describes a React Native companion app, *Temp Care*. Its source is not included.

## Hardware

![Circuit diagram](docs/images/circuit.png)

| Arduino Uno pin | Connected to |
|---|---|
| A0 | DS18B20 data, with a 4.7 kΩ pull-up to 5 V |
| D7 | Relay that switches the 12 V Peltier supply |
| D8 | Vibration motor |
| D9 | Buzzer * |
| D10 / D11 | HC-05 TX / RX, with a voltage divider on RX * |

\* Not shown in the paper's diagram. These pins were chosen for the re-implementation.

The recorded parts cost was PKR 3,900, reported in the paper as about $16: Arduino 1,000, helmet 600, relay 200, jumper wires 100, temperature sensor 350, vibrator 150 and lithium-ion battery 1,500.

## How the control works

Every second the firmware reads the DS18B20 and:

1. Updates a PID controller with the paper's gains (Kp = 0.002068, Ki = 0.033978, Kd = 3.147 × 10⁻⁵) and a 38 °C set point.
2. Turns the Peltier, vibrator and buzzer **on above 38 °C**.
3. Turns them **off at 37.9 °C or below**.
4. Sends `temperature,pid_output,cooling,status` over USB and Bluetooth.

As in the paper, the relay is switched by the 38 °C comparison. A relay is only on or off, so the PID output is calculated and reported but does not change the cooling power. Proportional cooling would need a MOSFET driver in place of the relay.

The re-implementation adds a 0.1 °C hysteresis band, integral anti-windup, and a fail-safe that switches cooling off when the sensor reading is invalid.

### Build and upload

Install the **OneWire** and **DallasTemperature** libraries in the Arduino IDE, open the sketch and upload, or:

```bash
arduino-cli lib install OneWire DallasTemperature
arduino-cli compile --fqbn arduino:avr:uno firmware/heat_stroke_helmet
```

Check whether your relay board is active-low and set `RELAY_ON` to match before connecting the Peltier.

## Results from the paper

| Participant | Before (°C) | After (°C) | Cooling time (s) |
|---|---|---|---|
| 1 | 38.5 | 37.5 | 60 |
| 2 | 38.7 | 37.9 | 72 |
| 3 | 38.4 | 37.8 | 70 |
| 4 | 38.3 | 37.9 | 58 |
| 5 | 38.9 | 37.6 | 75 |

Cooling stayed off in all five resting measurements (37.3 to 37.8 °C).

`python -m heatstroke.analysis` reproduces the paper's ANOVA and adds a paired test:

| Analysis | Result |
|---|---|
| Mean drop | 0.82 °C (95% CI 0.39 to 1.25) |
| One-way ANOVA, as published | F = 36.945, p = 0.000297 |
| Paired t-test, added here | t = 5.250, p = 0.0063 |

The before and after readings come from the same people, so the paired test is the better fit. The drop is still significant at 0.05, with a larger p-value.

**Limitations.** There were five participants and no uncooled control group, so some of the drop may come from resting or leaving the heat. The sensor measures temperature at the head, close to the cooler, and not core body temperature, which is what defines heat stroke.

## Simulation

```bash
pip install -e ".[dev]"
python -m heatstroke.simulate
```

| Hysteresis | Relay switches in 30 min | Peltier duty |
|---|---|---|
| 0.0 °C | 767 | 31% |
| 0.1 °C | 141 | 31% |
| 0.2 °C | 59 | 31% |
| 0.3 °C | 45 | 31% |

With a bare threshold, sensor noise makes the relay chatter, which is why the firmware adds hysteresis. The cooling rate (0.0122 °C/s) is the Table 1 average. The warming rate and noise level are assumptions, so use this to compare control settings and not to predict how the helmet performs on a person.

## Live telemetry

```bash
pip install -e ".[monitor]"
python -m heatstroke.monitor COM5
```

## Tests

`pytest -q` runs 25 tests. They replay all ten participant readings through the controller, check sensor faults, reproduce the published ANOVA, and confirm that the Python and firmware constants match. CI also compiles both sketches for the Arduino Uno.

## Credits and license

The device and study are the work of all the paper's authors, at the Department of Biomedical Engineering, Ziauddin University, Karachi.

Code: [MIT](LICENSE). The figures and participant data come from the paper and are shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/); figures were resized.
