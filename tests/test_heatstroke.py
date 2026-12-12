import re
from pathlib import Path

import pytest

from heatstroke import controller
from heatstroke.analysis import analyse
from heatstroke.controller import Controller
from heatstroke.monitor import message, parse_line
from heatstroke.simulate import simulate
from heatstroke.trial import HEAT, REST

FIRMWARE = Path(__file__).parents[1] / "firmware/heat_stroke_helmet/heat_stroke_helmet.ino"


@pytest.mark.parametrize("r", HEAT)
def test_heat_trials_switch_on_then_off(r):
    c = Controller()
    assert c.step(r.initial).cooling
    assert not c.step(r.final).cooling


@pytest.mark.parametrize("r", REST)
def test_rest_trials_never_cool(r):
    assert not Controller().step(r.initial).cooling


def test_hysteresis_holds_state_between_thresholds():
    c = Controller()
    assert not c.step(37.95).cooling
    assert c.step(38.1).cooling
    assert c.step(37.95).cooling
    assert not c.step(37.9).cooling


@pytest.mark.parametrize("bad", [-127.0, 85.0, float("nan")])
def test_sensor_fault_turns_cooling_off(bad):
    c = Controller()
    c.step(39.0)
    state = c.step(bad)
    assert not state.ok and not state.cooling and c.integral == 0.0


def test_pid_rises_with_sustained_error_and_is_bounded():
    c = Controller()
    outputs = [c.step(39.0).pid for _ in range(200)]
    assert outputs[0] == pytest.approx(controller.KP + controller.KI)
    assert outputs == sorted(outputs)
    assert 0.9 < outputs[-1] <= 1.0


@pytest.mark.parametrize(
    "name",
    ["SETPOINT_C", "KP", "KI", "KD", "HYSTERESIS_C", "VALID_MIN_C", "VALID_MAX_C"],
)
def test_python_constants_match_firmware(name):
    value = re.search(rf"const float {name} = ([^;]+);", FIRMWARE.read_text(encoding="utf-8"))
    assert float(value.group(1)) == getattr(controller, name)


def test_analysis_reproduces_paper_anova():
    r = analyse()
    assert r["anova_f"] == pytest.approx(36.94505, abs=1e-4)
    assert r["anova_p"] == pytest.approx(0.000297, abs=1e-6)
    assert r["anova_p"] < r["paired_p"] < 0.05


def test_hysteresis_reduces_relay_switching():
    assert simulate(hysteresis=0.1).switches < simulate(hysteresis=0.0).switches


def test_telemetry():
    state = parse_line("38.56,0.1200,1,OK\r\n")
    assert state.temperature == 38.56 and state.cooling
    assert "WARNING" in message(state)
    assert "FAULT" in message(parse_line("-127.00,0.0000,0,SENSOR_FAULT"))
    assert parse_line("38.5,0.1") is None
    assert parse_line("abc,0,1,OK") is None
