"""Interpret the values observed on the washer's UART."""

from dataclasses import dataclass
from enum import StrEnum
from math import isfinite


class Stage(StrEnum):
    """States supported by the observed protocol."""

    OFF = "off"
    STANDBY = "standby"
    PROGRAM_RUNNING = "program_running"
    RINSING = "rinsing"
    SPINNING = "spinning"
    DRAINING = "draining"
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
TIMED_STAGES = {Stage.PROGRAM_RUNNING, Stage.RINSING, Stage.SPINNING, Stage.DRAINING, Stage.PAUSED, Stage.FINISHED}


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
    speed_up: bool | None = None
    extra_rinse: bool | None = None
    door_locked: bool | None = None


PROGRAMS = {0: "cotton", 8: "spin", 9: "mixed", 13: "quick_15"}
SPIN_SPEEDS = {0: 0, 1: 400, 2: 600, 3: 800, 4: 1000, 5: 1200}
TEMPERATURES = {1: 20, 2: 30, 3: 40}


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
    temperature: str | None = None, speed_up: str | None = None,
    extra_rinse: str | None = None, door_locked: str | None = None,
    power: str | None = None,
) -> Telemetry:
    """Suppress stored UART sensor values when the bridge stops hearing the washer."""
    if uart_active == "off":
        return Telemetry(Stage.NO_DATA, None, False)
    if uart_active != "on":
        return Telemetry(None, None, None)

    if _boolean(power) is False:
        return Telemetry(Stage.OFF, None, True, door_locked=_boolean(door_locked))

    code = _integer(stage)
    decoded = STAGES_BY_CODE.get(code, Stage.UNKNOWN_STAGE) if code is not None else None
    rpm = SPIN_SPEEDS.get(_integer(spin_speed))
    if decoded == Stage.SPINNING and rpm == 0:
        decoded = Stage.DRAINING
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
        spin_speed=rpm,
        speed_up=_boolean(speed_up),
        extra_rinse=_boolean(extra_rinse),
        door_locked=_boolean(door_locked),
        temperature=TEMPERATURES.get(_integer(temperature)),
    )


def read_bridge(
    uart_active: str | None, pages: tuple[str | None, ...]
) -> Telemetry:
    """Decode fixed-width numeric UART records exposed by the bridge."""
    def value(dp: int, expected_type: int) -> str | None:
        page, index = divmod(dp, 16)
        packed = pages[page]
        if packed is None or len(packed) != 144:
            return None
        offset = index * 9
        if packed[offset] != format(expected_type + 1, "x"):
            return None
        try:
            number = int(packed[offset + 1 : offset + 9], 16)
        except ValueError:
            return None
        if expected_type == 2 and number & 0x80000000:
            number -= 0x100000000
        return str(number)

    return read_telemetry(
        uart_active, value(12, 4), value(15, 2),
        program=value(3, 4), mute=value(8, 1), child_lock=value(11, 1),
        spin_speed=value(16, 4), temperature=value(26, 4),
        power=value(1, 1), speed_up=value(21, 1), extra_rinse=value(105, 1), door_locked=value(103, 1),
    )
