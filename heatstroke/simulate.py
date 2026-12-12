"""A deliberately simple simulation of the sensed temperature under relay control.

The sensed temperature rises at a constant rate when the Peltier is off and falls at a
constant rate when it is on. The cooling rate is the average from the paper's Table 1. The
warming rate and the sensor noise are assumptions. This exercises the control logic; it is
not a physiological model and it is not evidence that the device works.
"""

from __future__ import annotations

import argparse
import random
from dataclasses import dataclass

from .controller import HYSTERESIS_C, Controller
from .trial import HEAT

COOLING_RATE = sum(r.initial - r.final for r in HEAT) / sum(r.seconds for r in HEAT)
WARMING_RATE = 0.005  # C per second, assumed
SENSOR_STEP = 0.0625  # DS18B20 12-bit resolution


@dataclass
class Result:
    temperatures: list[float]
    cooling: list[bool]

    @property
    def switches(self) -> int:
        return sum(a != b for a, b in zip(self.cooling, self.cooling[1:]))

    @property
    def duty(self) -> float:
        return sum(self.cooling) / len(self.cooling)


def simulate(
    start: float = 38.6,
    seconds: int = 1800,
    hysteresis: float = HYSTERESIS_C,
    noise: float = 0.03,
    seed: int = 0,
) -> Result:
    rng = random.Random(seed)
    controller = Controller(hysteresis=hysteresis)
    temperature, temps, cooling = start, [], []
    for _ in range(seconds):
        reading = round((temperature + rng.gauss(0, noise)) / SENSOR_STEP) * SENSOR_STEP
        state = controller.step(reading)
        temps.append(temperature)
        cooling.append(state.cooling)
        temperature += -COOLING_RATE if state.cooling else WARMING_RATE
    return Result(temps, cooling)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--start", type=float, default=38.6)
    parser.add_argument("--seconds", type=int, default=1800)
    args = parser.parse_args()
    print(f"cooling {COOLING_RATE:.4f} C/s (Table 1 mean), warming {WARMING_RATE} C/s (assumed)")
    print("hysteresis  relay switches  Peltier duty  final temp")
    for h in (0.0, 0.1, 0.2, 0.3):
        r = simulate(args.start, args.seconds, hysteresis=h)
        print(f"{h:>8.1f} C  {r.switches:>14}  {r.duty:>12.0%}  {r.temperatures[-1]:>8.2f} C")


if __name__ == "__main__":
    main()
