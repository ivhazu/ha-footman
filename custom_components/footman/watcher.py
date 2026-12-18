"""Watch labelled entities and turn state changes into notifications."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import timedelta
from enum import StrEnum
import logging
import re

from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
    label_registry as lr,
)
from homeassistant.helpers.event import async_call_later, async_track_state_change_event

from .composer import Composer
from .const import (
    BATTERY_HYSTERESIS,
    CONNECTIVITY_GRACE_MINUTES,
    HAZARD_CLASSES,
    MOTION_CLASSES,
    OPENING_CLASSES,
    RUNNING_CLASSES,
    RUNNING_DEBOUNCE_SECONDS,
    RUNNING_START_DELAY_SECONDS,
    TOGGLE_DOMAINS,
    UNAVAILABLE_STATES,
    Priority,
)
from .details import start_details
from .models import Notification

_LOGGER = logging.getLogger(__name__)

Dispatch = Callable[[Notification], Awaitable[object]]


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


def classify(state: State) -> Kind:
    """Pick the preset for an entity from its domain and device class."""
    domain = state.domain
    device_class = state.attributes.get("device_class")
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


@dataclass(slots=True)
class WatchSettings:
    """User settings that shape the presets."""

    open_minutes: int
    battery_threshold: int
    notify_unavailable: bool
    unavailable_minutes: int
    notify_appliance_start: bool = False


# Words that describe the "running" sensor itself rather than the appliance.
_RUNNING_SUFFIX_RE = re.compile(
    r"\s*[-–:]?\s*(in funzione|in esecuzione|in corso|running|in operation)\s*$",
    re.IGNORECASE,
)
# Passing states of an alarm panel: only the final state is reported.
ALARM_TRANSITIONAL = frozenset({"arming", "disarming", "pending"})


def appliance_name(hass: HomeAssistant, state: State) -> str:
    """Name of the appliance behind a running sensor.

    Prefer the name the user gave the device ("Lavastoviglie") over the
    entity's full name ("Lavastoviglie In esecuzione"); otherwise drop the
    running wording. The integration's own device name is not used: it is
    often a model code ("Samsung Dishwasher (DA_DW_TP1_21_COMMON)").
    """
    entry = er.async_get(hass).async_get(state.entity_id)
    if entry and entry.device_id:
        device = dr.async_get(hass).async_get(entry.device_id)
        if device and device.name_by_user:
            return device.name_by_user
    name = state.name or state.entity_id
    return _RUNNING_SUFFIX_RE.sub("", name) or name


class EntityWatch:
    """Per-entity state machine."""

    def __init__(
        self,
        hass: HomeAssistant,
        entity_id: str,
        critical: bool,
        settings: WatchSettings,
        composer: Composer,
        dispatch: Dispatch,
    ) -> None:
        """Initialize the watch."""
        self.hass = hass
        self.entity_id = entity_id
        self.critical = critical
        self._settings = settings
        self._composer = composer
        self._dispatch = dispatch
        self._open_timer: CALLBACK_TYPE | None = None
        self._unavailable_timer: CALLBACK_TYPE | None = None
        self._disconnect_timer: CALLBACK_TYPE | None = None
        self._finished_timer: CALLBACK_TYPE | None = None
        self._started_timer: CALLBACK_TYPE | None = None
        # The start of the current cycle was already announced.
        self._start_announced = False
        self._disconnect_notified = False
        self._open_notified = False
        self._unavailable_notified = False
        self._battery_low = False

    @staticmethod
    def _name(state: State) -> str:
        return state.name or state.entity_id

    def _priority(self, default: Priority = Priority.NORMAL) -> Priority:
        return Priority.CRITICAL if self.critical else default

    def _send(self, message: str, key: str, priority: Priority | None = None) -> None:
        notification = Notification(
            message=message,
            priority=priority or self._priority(),
            entity_id=self.entity_id,
            key=f"{self.entity_id}:{key}",
        )
        self.hass.async_create_task(
            self._dispatch(notification), f"footman notify {self.entity_id}"
        )

    @callback
    def cancel(self) -> None:
        """Cancel pending timers."""
        for attr in (
            "_open_timer",
            "_unavailable_timer",
            "_disconnect_timer",
            "_finished_timer",
            "_started_timer",
        ):
            if (unsub := getattr(self, attr)) is not None:
                unsub()
                setattr(self, attr, None)

    @callback
    def handle(self, old: State | None, new: State | None) -> None:
        """React to a state change."""
        if new is None:  # entity removed
            self.cancel()
            return

        if new.state in UNAVAILABLE_STATES:
            if old is None or old.state not in UNAVAILABLE_STATES:
                self._start_unavailable_timer()
            return

        if old is not None and old.state in UNAVAILABLE_STATES:
            self._clear_unavailable(new)
            # Coming back is not a real change of state: no other preset fires.
            return

        if old is None:
            return

        kind = classify(new)
        handler = getattr(self, f"_on_{kind.value}")
        handler(old, new)

    # --- unavailable -----------------------------------------------------

    def _start_unavailable_timer(self) -> None:
        if not self._settings.notify_unavailable or self._unavailable_timer:
            return
        self._unavailable_timer = async_call_later(
            self.hass,
            timedelta(minutes=self._settings.unavailable_minutes),
            self._unavailable_elapsed,
        )

    @callback
    def _unavailable_elapsed(self, _now: object) -> None:
        self._unavailable_timer = None
        state = self.hass.states.get(self.entity_id)
        if state is None or state.state not in UNAVAILABLE_STATES:
            return
        self._unavailable_notified = True
        self._send(
            self._composer.text(
                "unavailable",
                name=self._name(state),
                minutes=self._settings.unavailable_minutes,
            ),
            "unavailable",
            Priority.NORMAL,
        )

    def _clear_unavailable(self, new: State) -> None:
        if self._unavailable_timer:
            self._unavailable_timer()
            self._unavailable_timer = None
        if self._unavailable_notified:
            self._unavailable_notified = False
            self._send(
                self._composer.text("available_again", name=self._name(new)),
                "available",
                Priority.NORMAL,
            )

    # --- presets ---------------------------------------------------------

    def _on_opening(self, old: State, new: State) -> None:
        if old.state == new.state:
            return
        if new.state == "on":
            if self._open_timer:
                self._open_timer()
            self._open_timer = async_call_later(
                self.hass,
                timedelta(minutes=self._settings.open_minutes),
                self._open_elapsed,
            )
            return
        if self._open_timer:
            self._open_timer()
            self._open_timer = None
        if self._open_notified:
            self._open_notified = False
            self._send(
                self._composer.text("opening_closed", name=self._name(new)), "closed"
            )

    @callback
    def _open_elapsed(self, _now: object) -> None:
        self._open_timer = None
        state = self.hass.states.get(self.entity_id)
        if state is None or state.state != "on":
            return
        self._open_notified = True
        self._send(
            self._composer.text(
                "opening_left_open",
                name=self._name(state),
                minutes=self._settings.open_minutes,
            ),
            "open",
        )

    def _on_hazard(self, old: State, new: State) -> None:
        if old.state == new.state:
            return
        name = self._name(new)
        if new.state == "on":
            self._send(
                self._composer.text(
                    "hazard_on", new.attributes.get("device_class"), name=name
                ),
                "hazard_on",
                Priority.CRITICAL,
            )
        else:
            self._send(self._composer.text("hazard_off", name=name), "hazard_off")

    def _on_running(self, old: State, new: State) -> None:
        if old.state == new.state:
            return
        if new.state == "on":
            # Back on within the debounce window: it was a glitch, not the end.
            if self._finished_timer:
                self._finished_timer()
                self._finished_timer = None
            if (
                self._settings.notify_appliance_start
                and not self._start_announced
                and self._started_timer is None
            ):
                self._started_timer = async_call_later(
                    self.hass,
                    timedelta(seconds=RUNNING_START_DELAY_SECONDS),
                    self._started_elapsed,
                )
            return
        if self._started_timer:
            # Off again right after starting: not a real start (yet).
            self._started_timer()
            self._started_timer = None
        if old.state == "on" and new.state == "off" and self._finished_timer is None:
            self._finished_timer = async_call_later(
                self.hass,
                timedelta(seconds=RUNNING_DEBOUNCE_SECONDS),
                self._finished_elapsed,
            )

    @callback
    def _started_elapsed(self, _now: object) -> None:
        self._started_timer = None
        state = self.hass.states.get(self.entity_id)
        if state is None or state.state != "on":
            return
        self._start_announced = True
        details = start_details(self.hass, self.entity_id, self._composer)
        self._send(
            self._composer.text(
                "running_started",
                name=appliance_name(self.hass, state),
                details=f" — {' · '.join(details)}" if details else "",
            ),
            "started",
        )

    @callback
    def _finished_elapsed(self, _now: object) -> None:
        self._finished_timer = None
        state = self.hass.states.get(self.entity_id)
        if state is None or state.state != "off":
            return
        self._start_announced = False
        self._send(
            self._composer.text(
                "running_finished", name=appliance_name(self.hass, state)
            ),
            "finished",
        )

    def _on_connectivity(self, old: State, new: State) -> None:
        if old.state == new.state:
            return
        if new.state == "off":
            if self._disconnect_timer is None:
                self._disconnect_timer = async_call_later(
                    self.hass,
                    timedelta(minutes=CONNECTIVITY_GRACE_MINUTES),
                    self._disconnect_elapsed,
                )
            return
        if self._disconnect_timer:
            self._disconnect_timer()
            self._disconnect_timer = None
        if self._disconnect_notified:
            self._disconnect_notified = False
            self._send(
                self._composer.text("connectivity_restored", name=self._name(new)),
                "connected",
            )

    @callback
    def _disconnect_elapsed(self, _now: object) -> None:
        self._disconnect_timer = None
        state = self.hass.states.get(self.entity_id)
        if state is None or state.state != "off":
            return
        self._disconnect_notified = True
        self._send(
            self._composer.text("connectivity_lost", name=self._name(state)),
            "disconnected",
        )

    def _on_battery_low(self, old: State, new: State) -> None:
        if old.state != "on" and new.state == "on":
            self._send(
                self._composer.text("battery_binary_low", name=self._name(new)),
                "battery_low",
            )

    def _on_problem(self, old: State, new: State) -> None:
        if old.state == new.state:
            return
        key = "problem_on" if new.state == "on" else "problem_off"
        self._send(self._composer.text(key, name=self._name(new)), key)

    def _on_motion(self, old: State, new: State) -> None:
        if old.state != "on" and new.state == "on":
            self._send(self._composer.text("motion", name=self._name(new)), "motion")

    def _on_toggle(self, old: State, new: State) -> None:
        if old.state == new.state or new.state not in ("on", "off"):
            return
        key = "toggle_on" if new.state == "on" else "toggle_off"
        self._send(self._composer.text(key, name=self._name(new)), key)

    def _on_person(self, old: State, new: State) -> None:
        if old.state == new.state:
            return
        if new.state == "home":
            key = "person_home"
        elif old.state == "home":
            key = "person_away"
        else:
            return
        self._send(self._composer.text(key, name=self._name(new)), key)

    def _on_battery(self, old: State, new: State) -> None:
        try:
            value = float(new.state)
        except ValueError:
            return
        threshold = self._settings.battery_threshold
        if value <= threshold and not self._battery_low:
            self._battery_low = True
            self._send(
                self._composer.text(
                    "battery_low", name=self._name(new), value=round(value)
                ),
                "battery_low",
            )
        elif value > threshold + BATTERY_HYSTERESIS:
            self._battery_low = False

    def _on_alarm(self, old: State, new: State) -> None:
        if old.state == new.state:
            return
        name = self._name(new)
        if new.state == "triggered":
            self._send(
                self._composer.text("alarm_triggered", name=name),
                "triggered",
                Priority.CRITICAL,
            )
            return
        if new.state in ALARM_TRANSITIONAL:
            return
        self._send(
            self._composer.text(
                "alarm_state", name=name, state=self._composer.alarm_state(new.state)
            ),
            f"alarm_{new.state}",
        )

    def _on_doorbell(self, old: State, new: State) -> None:
        if old.state == new.state:
            return
        self._send(self._composer.text("doorbell", name=self._name(new)), "doorbell")

    def _on_event(self, old: State, new: State) -> None:
        if old.state == new.state:
            return
        event_type = new.attributes.get("event_type") or ""
        self._send(
            self._composer.text("event", name=self._name(new), event_type=event_type),
            f"event_{event_type}",
        )

    def _on_generic(self, old: State, new: State) -> None:
        if old.state == new.state:
            return
        unit = new.attributes.get("unit_of_measurement")
        state_text = f"{new.state} {unit}" if unit else new.state
        self._send(
            self._composer.text(
                "state_changed", name=self._name(new), state=state_text
            ),
            f"state_{new.state}",
        )


class Watcher:
    """Keep the set of labelled entities in sync and route their changes."""

    def __init__(
        self,
        hass: HomeAssistant,
        label_name: str,
        critical_label_name: str,
        settings: WatchSettings,
        composer: Composer,
        dispatch: Dispatch,
    ) -> None:
        """Initialize the watcher."""
        self.hass = hass
        self._label_name = label_name
        self._critical_label_name = critical_label_name
        self._settings = settings
        self._composer = composer
        self._dispatch = dispatch
        self.watches: dict[str, EntityWatch] = {}
        self._unsub_state: CALLBACK_TYPE | None = None
        self._unsub_registry: list[CALLBACK_TYPE] = []
        self._listeners: list[Callable[[], None]] = []

    async def async_start(self) -> None:
        """Make sure the labels exist and start watching."""
        labels = lr.async_get(self.hass)
        for name in (self._label_name, self._critical_label_name):
            if labels.async_get_label_by_name(name) is None:
                labels.async_create(name, icon="mdi:bell-ring-outline")
                _LOGGER.info("Created label '%s' for Footman", name)
        self._unsub_registry = [
            self.hass.bus.async_listen(
                er.EVENT_ENTITY_REGISTRY_UPDATED, self._registry_changed
            ),
            self.hass.bus.async_listen(
                lr.EVENT_LABEL_REGISTRY_UPDATED, self._registry_changed
            ),
        ]
        self._rebuild()

    @callback
    def async_stop(self) -> None:
        """Stop watching."""
        for unsub in self._unsub_registry:
            unsub()
        self._unsub_registry = []
        if self._unsub_state:
            self._unsub_state()
            self._unsub_state = None
        for watch in self.watches.values():
            watch.cancel()
        self.watches = {}

    @callback
    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Be told when the watched set changes."""
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    def _label_entities(self, name: str) -> set[str]:
        label = lr.async_get(self.hass).async_get_label_by_name(name)
        if label is None:
            return set()
        registry = er.async_get(self.hass)
        return {
            entry.entity_id
            for entry in er.async_entries_for_label(registry, label.label_id)
            if entry.disabled_by is None
        }

    @callback
    def _registry_changed(self, _event: Event) -> None:
        self._rebuild()

    @callback
    def _rebuild(self) -> None:
        critical = self._label_entities(self._critical_label_name)
        wanted = self._label_entities(self._label_name) | critical

        for entity_id in set(self.watches) - wanted:
            self.watches.pop(entity_id).cancel()
        for entity_id in wanted:
            if watch := self.watches.get(entity_id):
                watch.critical = entity_id in critical
            else:
                self.watches[entity_id] = EntityWatch(
                    self.hass,
                    entity_id,
                    entity_id in critical,
                    self._settings,
                    self._composer,
                    self._dispatch,
                )

        if self._unsub_state:
            self._unsub_state()
            self._unsub_state = None
        if self.watches:
            self._unsub_state = async_track_state_change_event(
                self.hass, list(self.watches), self._state_changed
            )
        _LOGGER.debug("Footman watches %d entities", len(self.watches))
        for listener in self._listeners:
            listener()

    @callback
    def _state_changed(self, event: Event[EventStateChangedData]) -> None:
        watch = self.watches.get(event.data["entity_id"])
        if watch:
            watch.handle(event.data["old_state"], event.data["new_state"])
