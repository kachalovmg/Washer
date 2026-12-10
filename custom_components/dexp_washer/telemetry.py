"""Interpret the values observed on the washer's UART."""

from dataclasses import dataclass
from enum import StrEnum
from math import isfinite


class Stage(StrEnum):
    """States supported by the observed protocol."""

    STANDBY = "standby"
    PROGRAM_RUNNING = "program_running"
    RINSING = "rinsing"
    SPINNING = "spinning"
    PAUSED = "paused"
    FINISHED = "finished"
    NO_DATA = "no_data"
    UNKNOWN_STAGE = "unknown_stage"


STAGES_BY_CODE = {
    0: Stage.STANDBY,
    3: Stage.PROGRAM_RUNNING,
    4: Stage.RINSING,
    5: Stage.SPINNING,
    11: Stage.PAUSED,
    12: Stage.FINISHED,
}
TIMED_STAGES = {Stage.PROGRAM_RUNNING, Stage.RINSING, Stage.SPINNING, Stage.PAUSED, Stage.FINISHED}


@dataclass(frozen=True)
class Telemetry:
    """Latest washer state derived from the ESPHome entities."""

    stage: Stage | None
    remaining: int | None
    panel_active: bool | None
    program: str | None = None
    mute: bool | None = None
    child_lock: bool | None = None
    spin_speed: int | None = None
    temperature: int | None = None


PROGRAMS = {0: "cotton", 8: "spin", 13: "quick_15"}
SPIN_SPEEDS = {3: 800, 5: 1200}
TEMPERATURES = {1: 20, 3: 40}


def _boolean(value: str | None) -> bool | None:
    code = _integer(value)
    return bool(code) if code in (0, 1) else None


def _integer(value: str | None) -> int | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not isfinite(number) or not number.is_integer() or number < 0:
        return None
    return int(number)


def read_telemetry(
    uart_active: str | None, stage: str | None, remaining: str | None,
    *, program: str | None = None, mute: str | None = None,
    child_lock: str | None = None, spin_speed: str | None = None,
    temperature: str | None = None,
) -> Telemetry:
    """Suppress stored UART sensor values when the bridge stops hearing the washer."""
    if uart_active == "off":
        return Telemetry(Stage.NO_DATA, None, False)
    if uart_active != "on":
        return Telemetry(None, None, None)

    code = _integer(stage)
    decoded = STAGES_BY_CODE.get(code, Stage.UNKNOWN_STAGE) if code is not None else None
    minutes = _integer(remaining) if decoded in TIMED_STAGES else None
    if decoded == Stage.FINISHED:
        minutes = 0
    program_code = _integer(program)
    return Telemetry(
        stage=decoded,
        remaining=minutes,
        panel_active=True,
        program=PROGRAMS.get(program_code, "unknown_program") if program_code is not None else None,
        mute=_boolean(mute),
        child_lock=_boolean(child_lock),
        spin_speed=SPIN_SPEEDS.get(_integer(spin_speed)),
        temperature=TEMPERATURES.get(_integer(temperature)),
    )
