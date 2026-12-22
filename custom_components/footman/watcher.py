"""Watch the entities that have a rule and turn changes into notifications."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import timedelta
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
from homeassistant.util import dt as dt_util

from .composer import Composer
from .const import (
    BATTERY_HYSTERESIS,
    RUNNING_START_DELAY_SECONDS,
    UNAVAILABLE_STATES,
    Priority,
)
from .models import Notification
from .rules import Defaults, Kind, Rule, classify_state
from .store import FootmanStore

_LOGGER = logging.getLogger(__name__)

Dispatch = Callable[[Notification], Awaitable[object]]

# Labels used by Footman 0.1: imported once as rules, then no longer read.
LEGACY_LABEL = "footman"
LEGACY_CRITICAL_LABEL = "footman_critico"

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
        rule: Rule,
        composer: Composer,
        dispatch: Dispatch,
    ) -> None:
        """Initialize the watch."""
        self.hass = hass
        self.rule = rule
        self.entity_id = rule.entity_id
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

    @property
    def critical(self) -> bool:
        """The rule asks for critical notifications."""
        return self.rule.priority is Priority.CRITICAL

    @staticmethod
    def _name(state: State) -> str:
        return state.name or state.entity_id

    def _priority(self, default: Priority = Priority.NORMAL) -> Priority:
        return Priority.CRITICAL if self.critical else default

    def _send(self, message: str, key: str, priority: Priority | None = None) -> None:
        if details := format_details(self.hass, self.rule):
            message = f"{message.rstrip('.!')} — {details}."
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

        kind = classify_state(new)
        handler = getattr(self, f"_on_{kind.value}")
        handler(old, new)

    # --- unavailable -----------------------------------------------------

    def _start_unavailable_timer(self) -> None:
        if not self.rule.notify_unavailable or self._unavailable_timer:
            return
        self._unavailable_timer = async_call_later(
            self.hass,
            timedelta(minutes=self.rule.unavailable_minutes),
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
                minutes=self.rule.unavailable_minutes,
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
                timedelta(minutes=self.rule.open_minutes),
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
                minutes=self.rule.open_minutes,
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
                self.rule.notify_start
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
                timedelta(seconds=self.rule.finish_seconds),
                self._finished_elapsed,
            )

    @callback
    def _started_elapsed(self, _now: object) -> None:
        self._started_timer = None
        state = self.hass.states.get(self.entity_id)
        if state is None or state.state != "on":
            return
        self._start_announced = True
        self._send(
            self._composer.text(
                "running_started", name=appliance_name(self.hass, state)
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
                    timedelta(minutes=self.rule.connectivity_minutes),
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
        threshold = self.rule.battery_threshold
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


def _short_name(hass: HomeAssistant, state: State) -> str:
    """The entity's own name, without the device name in front."""
    entry = er.async_get(hass).async_get(state.entity_id)
    if entry is not None:
        own = entry.name or entry.original_name
        if own:
            return own
    return state.name or state.entity_id


def _value_text(state: State, labels: dict[str, str]) -> str | None:
    value = state.state
    if value in UNAVAILABLE_STATES or value == "":
        return None
    if value in labels:
        return labels[value]
    if state.attributes.get("device_class") == "timestamp":
        when = dt_util.parse_datetime(value)
        if when is not None:
            return dt_util.as_local(when).strftime("%H:%M")
    unit = state.attributes.get("unit_of_measurement")
    return f"{value} {unit}" if unit else value


def format_details(hass: HomeAssistant, rule: Rule) -> str:
    """The values of the rule's detail entities, as 'Name: value · ...'."""
    parts: list[str] = []
    for entity_id in rule.details:
        state = hass.states.get(entity_id)
        if state is None:
            continue
        text = _value_text(state, rule.values)
        if text is None:
            continue
        parts.append(f"{_short_name(hass, state)}: {text}")
    return " · ".join(parts)


def preview_messages(
    hass: HomeAssistant, composer: Composer, rule: Rule
) -> list[dict[str, str]]:
    """Example messages for a rule, built from the entity's current state."""
    state = hass.states.get(rule.entity_id)
    if state is None:
        return []
    name = state.name or state.entity_id
    kind = classify_state(state)
    texts: list[tuple[str, str]] = []
    if kind is Kind.RUNNING:
        appliance = appliance_name(hass, state)
        if rule.notify_start:
            texts.append(("start", composer.text("running_started", name=appliance)))
        texts.append(("finish", composer.text("running_finished", name=appliance)))
    elif kind is Kind.OPENING:
        texts.append(
            (
                "open",
                composer.text(
                    "opening_left_open", name=name, minutes=rule.open_minutes
                ),
            )
        )
    elif kind is Kind.HAZARD:
        texts.append(
            (
                "on",
                composer.text(
                    "hazard_on", state.attributes.get("device_class"), name=name
                ),
            )
        )
    elif kind is Kind.CONNECTIVITY:
        texts.append(("off", composer.text("connectivity_lost", name=name)))
    elif kind is Kind.BATTERY:
        texts.append(
            (
                "low",
                composer.text("battery_low", name=name, value=rule.battery_threshold),
            )
        )
    elif kind is Kind.BATTERY_LOW:
        texts.append(("low", composer.text("battery_binary_low", name=name)))
    elif kind is Kind.PERSON:
        texts.append(("home", composer.text("person_home", name=name)))
    elif kind is Kind.ALARM:
        texts.append(("triggered", composer.text("alarm_triggered", name=name)))
    elif kind is Kind.DOORBELL:
        texts.append(("ring", composer.text("doorbell", name=name)))
    elif kind is Kind.TOGGLE:
        texts.append(("on", composer.text("toggle_on", name=name)))
    elif kind is Kind.MOTION:
        texts.append(("on", composer.text("motion", name=name)))
    elif kind is Kind.PROBLEM:
        texts.append(("on", composer.text("problem_on", name=name)))
    else:
        texts.append(
            ("change", composer.text("state_changed", name=name, state=state.state))
        )
    details = format_details(hass, rule)
    return [
        {
            "event": event,
            "message": f"{text.rstrip('.!')} — {details}." if details else text,
        }
        for event, text in texts
    ]


class Watcher:
    """Keep one watch per enabled rule and route state changes to it."""

    def __init__(
        self,
        hass: HomeAssistant,
        store: FootmanStore,
        defaults: Defaults,
        composer: Composer,
        dispatch: Dispatch,
    ) -> None:
        """Initialize the watcher."""
        self.hass = hass
        self.store = store
        self.defaults = defaults
        self._composer = composer
        self._dispatch = dispatch
        self.watches: dict[str, EntityWatch] = {}
        self._unsub_state: CALLBACK_TYPE | None = None
        self._listeners: list[Callable[[], None]] = []

    async def async_start(self) -> None:
        """Import the old labels once, then start watching."""
        if not self.store.labels_imported:
            self._import_labels()
            self.store.labels_imported = True
            await self.store.async_save()
        self._rebuild()

    def _import_labels(self) -> None:
        """Turn the entities labelled by Footman 0.1 into rules."""
        labels = lr.async_get(self.hass)
        registry = er.async_get(self.hass)
        imported = 0
        for label_name, critical in (
            (LEGACY_LABEL, False),
            (LEGACY_CRITICAL_LABEL, True),
        ):
            label = labels.async_get_label_by_name(label_name)
            if label is None:
                continue
            for entry in er.async_entries_for_label(registry, label.label_id):
                if entry.entity_id in self.store.rules and not critical:
                    continue
                state = self.hass.states.get(entry.entity_id)
                kind = classify_state(state) if state is not None else Kind.GENERIC
                self.store.rules[entry.entity_id] = Rule.proposal(
                    entry.entity_id, kind, self.defaults, critical=critical
                )
                imported += 1
        if imported:
            _LOGGER.info("Footman imported %d labelled entities as rules", imported)

    @callback
    def async_stop(self) -> None:
        """Stop watching."""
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

    @callback
    def async_set_rule(self, rule: Rule) -> None:
        """Add or replace a rule and save it."""
        self.store.rules[rule.entity_id] = rule
        self.store.async_schedule_save()
        self._rebuild()

    @callback
    def async_delete_rule(self, entity_id: str) -> None:
        """Remove a rule and save."""
        if self.store.rules.pop(entity_id, None) is not None:
            self.store.async_schedule_save()
            self._rebuild()

    @callback
    def _rebuild(self) -> None:
        wanted = {
            entity_id: rule
            for entity_id, rule in self.store.rules.items()
            if rule.enabled
        }
        for entity_id in set(self.watches) - set(wanted):
            self.watches.pop(entity_id).cancel()
        for entity_id, rule in wanted.items():
            if watch := self.watches.get(entity_id):
                watch.rule = rule
            else:
                self.watches[entity_id] = EntityWatch(
                    self.hass, rule, self._composer, self._dispatch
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
