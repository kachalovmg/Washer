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
    FINISHED = "finished"
    NO_DATA = "no_data"
    UNKNOWN_STAGE = "unknown_stage"


STAGES_BY_CODE = {
    0: Stage.STANDBY,
    3: Stage.PROGRAM_RUNNING,
    4: Stage.RINSING,
    5: Stage.SPINNING,
    12: Stage.FINISHED,
}
TIMED_STAGES = {Stage.PROGRAM_RUNNING, Stage.RINSING, Stage.SPINNING, Stage.FINISHED}


@dataclass(frozen=True)
class Telemetry:
    """Latest washer state derived from the ESPHome entities."""

    stage: Stage | None
    remaining: int | None
    panel_active: bool | None


def _integer(value: str | None) -> int | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not isfinite(number) or not number.is_integer() or number < 0:
        return None
    return int(number)


def read_telemetry(
    uart_active: str | None, stage: str | None, remaining: str | None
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
    return Telemetry(decoded, minutes, True)
