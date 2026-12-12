"""Read the helmet's telemetry over USB or the HC-05 serial port and print alerts.

python -m heatstroke.monitor COM5
"""

from __future__ import annotations

import argparse

from .controller import SETPOINT_C, State


def parse_line(line: str) -> State | None:
    """Parse ``temperature,pid_output,cooling,status``. Returns None for a malformed line."""
    parts = line.strip().split(",")
    if len(parts) != 4 or parts[2] not in {"0", "1"} or parts[3] not in {"OK", "SENSOR_FAULT"}:
        return None
    try:
        return State(float(parts[0]), float(parts[1]), parts[2] == "1", parts[3] == "OK")
    except ValueError:
        return None


def message(state: State) -> str:
    if not state.ok:
        return "SENSOR FAULT - cooling is off, check the DS18B20 wiring"
    text = f"{state.temperature:.2f} C, cooling {'on' if state.cooling else 'off'}"
    if state.temperature > SETPOINT_C:
        text += " - WARNING: above 38 C, rest somewhere cool and drink water"
    return text


def main() -> None:
    import serial  # pyserial

    parser = argparse.ArgumentParser(description="Show live helmet telemetry")
    parser.add_argument("port", help="for example COM5 or /dev/rfcomm0")
    args = parser.parse_args()
    with serial.Serial(args.port, 9600, timeout=3) as link:
        while True:
            state = parse_line(link.readline().decode("ascii", "replace"))
            if state:
                print(message(state))


if __name__ == "__main__":
    main()
