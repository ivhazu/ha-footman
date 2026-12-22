"""Notification rules: what to watch and how, chosen in the panel."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from enum import StrEnum
from typing import Any

from homeassistant.core import State

from .const import (
    HAZARD_CLASSES,
    MOTION_CLASSES,
    OPENING_CLASSES,
    RUNNING_CLASSES,
    TOGGLE_DOMAINS,
    Priority,
)


class Kind(StrEnum):
    """Preset applied to a watched entity."""

    OPENING = "opening"
    HAZARD = "hazard"
    RUNNING = "running"
    CONNECTIVITY = "connectivity"
    BATTERY_LOW = "battery_low"
    PROBLEM = "problem"
    MOTION = "motion"
    TOGGLE = "toggle"
    PERSON = "person"
    BATTERY = "battery"
    ALARM = "alarm"
    DOORBELL = "doorbell"
    EVENT = "event"
    GENERIC = "generic"


def classify(domain: str, device_class: str | None) -> Kind:
    """Pick the preset for an entity from its domain and device class."""
    if domain == "binary_sensor":
        if device_class in OPENING_CLASSES:
            return Kind.OPENING
        if device_class in HAZARD_CLASSES:
            return Kind.HAZARD
        if device_class in RUNNING_CLASSES:
            return Kind.RUNNING
        if device_class == "connectivity":
            return Kind.CONNECTIVITY
        if device_class == "battery":
            return Kind.BATTERY_LOW
        if device_class == "problem":
            return Kind.PROBLEM
        if device_class in MOTION_CLASSES:
            return Kind.MOTION
        return Kind.TOGGLE
    if domain in TOGGLE_DOMAINS:
        return Kind.TOGGLE
    if domain in ("person", "device_tracker"):
        return Kind.PERSON
    if domain == "sensor" and device_class == "battery":
        return Kind.BATTERY
    if domain == "alarm_control_panel":
        return Kind.ALARM
    if domain == "event":
        return Kind.DOORBELL if device_class == "doorbell" else Kind.EVENT
    return Kind.GENERIC


def classify_state(state: State) -> Kind:
    """Pick the preset for a state."""
    return classify(state.domain, state.attributes.get("device_class"))


# Kinds that are dangerous by nature: critical unless the user lowers them.
CRITICAL_KINDS = frozenset({Kind.HAZARD})


class Category(StrEnum):
    """Groups shown as quick filters in the panel."""

    APPLIANCES = "appliances"
    OPENINGS = "openings"
    SAFETY = "safety"
    ALARMS = "alarms"
    LIGHTS = "lights"
    VEHICLES = "vehicles"
    BATTERIES = "batteries"
    CONNECTIVITY = "connectivity"
    PEOPLE = "people"


# Integrations whose devices are vehicles (there is no generic marker in HA).
VEHICLE_INTEGRATIONS = frozenset(
    {
        "audi_connect",
        "bmw_connected_drive",
        "cardata",
        "hyundai_kia_connect",
        "kia_uvo",
        "mazda",
        "mercedes_me",
        "mbapi2020",
        "mg_saic",
        "mypeugeot",
        "nissan_connect",
        "nissan_leaf",
        "polestar_api",
        "renault",
        "skoda_connect",
        "smartcar",
        "subaru",
        "tesla_custom",
        "tesla_fleet",
        "teslemetry",
        "toyota",
        "volkswagen_we_connect_id",
        "volkswagencarnet",
        "volvo",
        "volvooncall",
        "fordpass",
        "stellantis_vehicles",
    }
)


def categories(
    domain: str, device_class: str | None, platform: str | None
) -> list[Category]:
    """The quick-filter groups an entity belongs to."""
    result: list[Category] = []
    if platform in VEHICLE_INTEGRATIONS:
        result.append(Category.VEHICLES)
    kind = classify(domain, device_class)
    if kind is Kind.RUNNING:
        result.append(Category.APPLIANCES)
    elif kind is Kind.OPENING or domain in ("cover", "lock"):
        result.append(Category.OPENINGS)
    elif kind is Kind.HAZARD:
        result.append(Category.SAFETY)
    elif kind is Kind.ALARM:
        result.append(Category.ALARMS)
    elif kind is Kind.CONNECTIVITY:
        result.append(Category.CONNECTIVITY)
    elif kind in (Kind.BATTERY, Kind.BATTERY_LOW):
        result.append(Category.BATTERIES)
    if domain == "light":
        result.append(Category.LIGHTS)
    if domain == "person" or (
        domain == "device_tracker" and Category.VEHICLES not in result
    ):
        result.append(Category.PEOPLE)
    return result


@dataclass(slots=True)
class Defaults:
    """Defaults for new rules, from the integration's options."""

    open_minutes: int = 10
    battery_threshold: int = 15
    notify_unavailable: bool = True
    unavailable_minutes: int = 10
    notify_start: bool = False


@dataclass(slots=True)
class Rule:
    """How one entity is watched."""

    entity_id: str
    enabled: bool = True
    priority: Priority = Priority.NORMAL
    # Openings: minutes left open before the alert.
    open_minutes: int = 10
    # Appliances: seconds off before the cycle counts as finished.
    finish_seconds: int = 60
    # Appliances: also announce the start of a cycle.
    notify_start: bool = False
    # Connectivity: minutes down before the alert.
    connectivity_minutes: int = 2
    # Battery sensors: percentage that counts as low.
    battery_threshold: int = 15
    # Any entity: alert when it stops responding.
    notify_unavailable: bool = True
    unavailable_minutes: int = 10
    # Other entities of the same device whose values go into the message.
    details: list[str] = field(default_factory=list)
    # Labels for raw values the device reports (codes, identifiers).
    values: dict[str, str] = field(default_factory=dict)

    @classmethod
    def proposal(
        cls, entity_id: str, kind: Kind, defaults: Defaults, critical: bool = False
    ) -> Rule:
        """The rule Footman proposes for an entity of this kind."""
        priority = (
            Priority.CRITICAL if critical or kind in CRITICAL_KINDS else Priority.NORMAL
        )
        return cls(
            entity_id=entity_id,
            priority=priority,
            open_minutes=defaults.open_minutes,
            battery_threshold=defaults.battery_threshold,
            notify_unavailable=defaults.notify_unavailable,
            unavailable_minutes=defaults.unavailable_minutes,
            notify_start=defaults.notify_start,
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Rule:
        """Build a rule from stored or received data, ignoring unknown keys."""
        known = {f.name for f in fields(cls)}
        values = {key: value for key, value in data.items() if key in known}
        if "priority" in values:
            values["priority"] = Priority(values["priority"])
        if "details" in values:
            values["details"] = [str(item) for item in values["details"]]
        if "values" in values:
            values["values"] = {
                str(key): str(label) for key, label in values["values"].items()
            }
        return cls(**values)

    def as_dict(self) -> dict[str, Any]:
        """Serialisable form."""
        data = asdict(self)
        data["priority"] = self.priority.value
        return data
