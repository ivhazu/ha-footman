"""Describe what an appliance is doing when it starts.

Footman never computes appliance state itself: it only reads what the
appliance's own integration already exposes on the same device (program,
set temperature, cooking time, estimated end) and puts it into words.
"""

from __future__ import annotations

from datetime import datetime
import re

from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .composer import Composer

EMPTY_VALUES = frozenset(
    {"", "unknown", "unavailable", "none", "no_operation", "off", "idle", "0", "0.0"}
)

# Words in an entity id that point to the program / cycle / mode selector.
_PROGRAM_RE = re.compile(
    r"(ciclo|program|programma|course|cycle|modalita|modalità|mode|wash_?type)",
    re.IGNORECASE,
)
# Words that point to a set (target) value rather than a measurement.
_SETPOINT_RE = re.compile(
    r"(valore_impostato|setpoint|set_?point|target|impostat)", re.IGNORECASE
)
# Words that point to a duration or a cooking time.
_DURATION_RE = re.compile(
    r"(tempo_di_cottura|cooking_time|durata|duration|tempo_di_completamento|"
    r"remaining|rimanente|completion)",
    re.IGNORECASE,
)
# A start delay is not the length of the cycle.
_DELAY_RE = re.compile(r"(ritardo|delay)", re.IGNORECASE)
# Words that point to an estimated end time.
_END_RE = re.compile(r"(fine|end|completion|finish)", re.IGNORECASE)


def _is_empty(value: str) -> bool:
    return value.strip().lower() in EMPTY_VALUES


def _number(value: str) -> float | None:
    try:
        return float(value)
    except ValueError:
        return None


def _minutes_text(minutes: float, unit: str | None) -> str:
    if unit in ("h", "hours"):
        minutes *= 60
    elif unit in ("s", "seconds"):
        minutes /= 60
    total = round(minutes)
    if total < 60:
        return f"{total} min"
    hours, rest = divmod(total, 60)
    return f"{hours} h {rest:02d}'" if rest else f"{hours} h"


def _siblings(hass: HomeAssistant, entity_id: str) -> list[State]:
    registry = er.async_get(hass)
    entry = registry.async_get(entity_id)
    if entry is None or entry.device_id is None:
        return []
    states: list[State] = []
    for item in er.async_entries_for_device(registry, entry.device_id):
        if item.entity_id == entity_id or item.disabled_by is not None:
            continue
        if (state := hass.states.get(item.entity_id)) is not None:
            states.append(state)
    return states


def start_details(
    hass: HomeAssistant,
    entity_id: str,
    composer: Composer,
    now: datetime | None = None,
) -> list[str]:
    """Return short phrases describing the cycle that just started."""
    now = now or dt_util.utcnow()
    program: str | None = None
    temperature: str | None = None
    duration: str | None = None
    end: str | None = None

    for state in sorted(_siblings(hass, entity_id), key=lambda s: s.entity_id):
        domain = state.domain
        object_id = state.entity_id.split(".", 1)[1]
        value = state.state
        if _is_empty(value):
            continue
        device_class = state.attributes.get("device_class")
        unit = state.attributes.get("unit_of_measurement")

        if (
            program is None
            and domain in ("select", "sensor")
            and device_class not in ("timestamp", "duration", "temperature")
            and _PROGRAM_RE.search(object_id)
            and _number(value) is None
        ):
            program = composer.value_label(value)
            continue

        if (
            temperature is None
            and device_class == "temperature"
            and (domain == "number" or _SETPOINT_RE.search(object_id))
            and (number := _number(value)) is not None
            and number > 0
        ):
            temperature = f"{round(number)} {unit or '°C'}"
            continue

        if end is None and device_class == "timestamp" and _END_RE.search(object_id):
            when = dt_util.parse_datetime(value)
            if when is not None and when > now:
                end = composer.text(
                    "detail_end", time=dt_util.as_local(when).strftime("%H:%M")
                )
            continue

        if (
            duration is None
            and not _DELAY_RE.search(object_id)
            and domain in ("number", "sensor")
            and (device_class == "duration" or _DURATION_RE.search(object_id))
            and (number := _number(value)) is not None
            and number > 0
        ):
            duration = _minutes_text(number, unit)

    details = [item for item in (program, temperature) if item]
    # An end time says more than a duration; show the duration only without it.
    if end:
        details.append(end)
    elif duration:
        details.append(duration)
    return details
