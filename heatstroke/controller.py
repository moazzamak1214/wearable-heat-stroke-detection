"""Python port of the firmware's control logic, so it can be tested without hardware."""

from __future__ import annotations

from dataclasses import dataclass

SETPOINT_C = 38.0
KP = 0.00206812507453938
KI = 0.0339782106923304
KD = 3.14697363162208e-05
HYSTERESIS_C = 0.1
VALID_MIN_C = 10.0
VALID_MAX_C = 60.0


@dataclass
class State:
    temperature: float
    pid: float
    cooling: bool
    ok: bool


class Controller:
    """One call to :meth:`step` is one pass through the firmware's sampling loop."""

    def __init__(self, setpoint: float = SETPOINT_C, hysteresis: float = HYSTERESIS_C):
        self.setpoint = setpoint
        self.hysteresis = hysteresis
        self.cooling = False
        self._reset_pid()

    def _reset_pid(self) -> None:
        self.integral = 0.0
        self.previous_error: float | None = None

    def _pid(self, temperature: float, dt: float) -> float:
        error = temperature - self.setpoint
        derivative = 0.0 if self.previous_error is None else (error - self.previous_error) / dt
        candidate = max(0.0, self.integral + error * dt)
        raw = KP * error + KI * candidate + KD * derivative
        if raw <= 1.0 or error < 0.0:
            self.integral = candidate
        self.previous_error = error
        return min(1.0, max(0.0, raw))

    def step(self, temperature: float, dt: float = 1.0) -> State:
        if not VALID_MIN_C <= temperature <= VALID_MAX_C:
            self.cooling = False
            self._reset_pid()
            return State(temperature, 0.0, False, False)
        pid = self._pid(temperature, dt)
        if temperature > self.setpoint:
            self.cooling = True
        elif temperature <= self.setpoint - self.hysteresis + 1e-9:
            self.cooling = False
        return State(temperature, pid, self.cooling, True)
