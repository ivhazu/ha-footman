"""Behaviour tests for Footman."""

from __future__ import annotations

from datetime import time, timedelta
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant import config_entries
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er, label_registry as lr
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.footman.const import (
    CONF_ALEXA_DND_END,
    CONF_ALEXA_DND_START,
    CONF_ALEXA_TARGETS,
    CONF_BATTERY_THRESHOLD,
    CONF_COOLDOWN_MINUTES,
    CONF_LANGUAGE,
    CONF_NOTIFY_UNAVAILABLE,
    CONF_OPEN_MINUTES,
    CONF_TELEGRAM_TARGETS,
    CONF_UNAVAILABLE_MINUTES,
    DOMAIN,
    Priority,
)
from custom_components.footman.router import in_window
from custom_components.footman.rules import Rule, classify_state

TELEGRAM = "notify.telegram_andrea"
ECHO = "media_player.echo_dot"

BASE = {
    CONF_LANGUAGE: "it",
    CONF_TELEGRAM_TARGETS: [TELEGRAM],
    CONF_ALEXA_TARGETS: [ECHO],
    CONF_ALEXA_DND_START: "22:30:00",
    CONF_ALEXA_DND_END: "07:30:00",
    CONF_OPEN_MINUTES: 10,
    CONF_BATTERY_THRESHOLD: 15,
    CONF_NOTIFY_UNAVAILABLE: True,
    CONF_UNAVAILABLE_MINUTES: 10,
    CONF_COOLDOWN_MINUTES: 5,
}

# Midday: outside Alexa's quiet window.
NOON = "2026-12-11 12:00:00+01:00"


class Calls:
    """Captured notify calls."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.telegram: list[ServiceCall] = async_mock_service(
            hass, "notify", "send_message"
        )
        self.alexa: list[ServiceCall] = async_mock_service(
            hass, "notify", "alexa_media"
        )

    def telegram_messages(self) -> list[str]:
        return [c.data["message"] for c in self.telegram]

    def alexa_messages(self) -> list[str]:
        return [c.data["message"] for c in self.alexa]


async def _setup(hass: HomeAssistant, **overrides) -> MockConfigEntry:
    registry = er.async_get(hass)
    # The Echo belongs to Alexa Media Player.
    registry.async_get_or_create(
        "media_player", "alexa_media", "echo_dot", suggested_object_id="echo_dot"
    )
    entry = MockConfigEntry(domain=DOMAIN, data={**BASE, **overrides}, title="Footman")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _register(hass: HomeAssistant, entity_id: str) -> None:
    """Create the registry entry (before its state exists, to keep the id)."""
    domain, object_id = entity_id.split(".")
    entry = er.async_get(hass).async_get_or_create(
        domain, "test", object_id, suggested_object_id=object_id
    )
    assert entry.entity_id == entity_id


def _label(hass: HomeAssistant, entity_id: str, label: str = "footman") -> None:
    """Watch an entity with the rule Footman proposes (critical on request)."""
    data = hass.config_entries.async_loaded_entries(DOMAIN)[0].runtime_data
    state = hass.states.get(entity_id)
    rule = Rule.proposal(
        entity_id,
        classify_state(state),
        data.watcher.defaults,
        critical=label == "footman_critico",
    )
    data.watcher.async_set_rule(rule)


def test_in_window() -> None:
    """The quiet window also works across midnight."""
    start, end = time(22, 30), time(7, 30)
    assert in_window(time(23, 0), start, end)
    assert in_window(time(3, 0), start, end)
    assert not in_window(time(12, 0), start, end)
    assert in_window(time(14, 0), time(13, 0), time(15, 0))
    assert not in_window(time(16, 0), time(13, 0), time(15, 0))


async def test_config_flow(hass: HomeAssistant) -> None:
    """The two-step flow creates the entry."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    with patch("custom_components.footman.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_LANGUAGE: "it",
                CONF_TELEGRAM_TARGETS: [TELEGRAM],
                CONF_ALEXA_DND_START: "22:30:00",
                CONF_ALEXA_DND_END: "07:30:00",
            },
        )
        assert result["step_id"] == "rules"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_OPEN_MINUTES: 10.0,
                CONF_BATTERY_THRESHOLD: 15.0,
                CONF_NOTIFY_UNAVAILABLE: True,
                CONF_UNAVAILABLE_MINUTES: 10.0,
                CONF_COOLDOWN_MINUTES: 5.0,
            },
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_ALEXA_TARGETS] == []
    assert result["data"][CONF_OPEN_MINUTES] == 10


async def test_labels_are_imported_once(hass: HomeAssistant) -> None:
    """Entities labelled by Footman 0.1 become rules on the first start."""
    labels = lr.async_get(hass)
    normal = labels.async_create("footman")
    critical = labels.async_create("footman_critico")
    for entity_id in ("switch.pompa", "binary_sensor.porta_freezer"):
        _register(hass, entity_id)
    hass.states.async_set("switch.pompa", "off")
    hass.states.async_set(
        "binary_sensor.porta_freezer", "off", {"device_class": "door"}
    )
    registry = er.async_get(hass)
    registry.async_update_entity("switch.pompa", labels={normal.label_id})
    registry.async_update_entity(
        "binary_sensor.porta_freezer", labels={critical.label_id}
    )
    entry = await _setup(hass)
    rules = entry.runtime_data.store.rules
    assert set(rules) == {"switch.pompa", "binary_sensor.porta_freezer"}
    assert rules["binary_sensor.porta_freezer"].priority is Priority.CRITICAL
    assert rules["switch.pompa"].priority is Priority.NORMAL
    assert entry.runtime_data.store.labels_imported

    # Afterwards labels no longer drive anything.
    registry.async_update_entity("switch.pompa", labels=set())
    await hass.async_block_till_done()
    assert "switch.pompa" in entry.runtime_data.watcher.watches


async def test_door_left_open(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A door open longer than the limit is reported, then its closing."""
    freezer.move_to(NOON)
    calls = Calls(hass)
    _register(hass, "binary_sensor.porta_ingresso")
    hass.states.async_set(
        "binary_sensor.porta_ingresso",
        "off",
        {"device_class": "door", "friendly_name": "Porta ingresso"},
    )
    await _setup(hass)
    _label(hass, "binary_sensor.porta_ingresso")
    await hass.async_block_till_done()

    hass.states.async_set(
        "binary_sensor.porta_ingresso",
        "on",
        {"device_class": "door", "friendly_name": "Porta ingresso"},
    )
    await hass.async_block_till_done()
    assert calls.telegram == []

    freezer.tick(timedelta(minutes=10, seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert calls.telegram_messages() == ["🔔 Porta ingresso è aperta da 10 minuti."]
    assert calls.telegram[0].data["entity_id"] == [TELEGRAM]
    assert calls.alexa_messages() == ["Porta ingresso è aperta da 10 minuti."]
    assert calls.alexa[0].data["data"] == {"type": "announce"}

    hass.states.async_set(
        "binary_sensor.porta_ingresso",
        "off",
        {"device_class": "door", "friendly_name": "Porta ingresso"},
    )
    await hass.async_block_till_done()
    assert calls.telegram_messages()[-1] == "🔔 Porta ingresso è stata chiusa."


async def test_short_opening_is_silent(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A door closed before the limit says nothing."""
    freezer.move_to(NOON)
    calls = Calls(hass)
    _register(hass, "binary_sensor.finestra")
    attrs = {"device_class": "window", "friendly_name": "Finestra"}
    hass.states.async_set("binary_sensor.finestra", "off", attrs)
    await _setup(hass)
    _label(hass, "binary_sensor.finestra")
    await hass.async_block_till_done()
    hass.states.async_set("binary_sensor.finestra", "on", attrs)
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=3))
    hass.states.async_set("binary_sensor.finestra", "off", attrs)
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=10))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert calls.telegram == []


async def test_dnd_silences_alexa_not_telegram(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """At night a normal message reaches Telegram but not the Echo."""
    freezer.move_to("2026-12-11 23:30:00+01:00")
    calls = Calls(hass)
    _register(hass, "binary_sensor.lavatrice_in_funzione")
    attrs = {"device_class": "running", "friendly_name": "Lavatrice in funzione"}
    hass.states.async_set("binary_sensor.lavatrice_in_funzione", "on", attrs)
    await _setup(hass)
    _label(hass, "binary_sensor.lavatrice_in_funzione")
    await hass.async_block_till_done()

    hass.states.async_set("binary_sensor.lavatrice_in_funzione", "off", attrs)
    await hass.async_block_till_done()
    assert calls.telegram == []
    freezer.tick(timedelta(seconds=61))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert calls.telegram_messages() == ["🔔 Ciclo terminato: Lavatrice."]
    assert calls.alexa == []


async def test_hazard_is_critical_even_at_night(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A leak is critical and wakes the Echo during do not disturb."""
    freezer.move_to("2026-12-11 03:00:00+01:00")
    calls = Calls(hass)
    _register(hass, "binary_sensor.perdita")
    attrs = {"device_class": "moisture", "friendly_name": "Sensore lavandino"}
    hass.states.async_set("binary_sensor.perdita", "off", attrs)
    await _setup(hass)
    _label(hass, "binary_sensor.perdita")
    await hass.async_block_till_done()

    hass.states.async_set("binary_sensor.perdita", "on", attrs)
    await hass.async_block_till_done()
    assert calls.telegram_messages() == [
        "🚨 Perdita d'acqua rilevata: Sensore lavandino!"
    ]
    assert calls.alexa_messages() == ["Perdita d'acqua rilevata: Sensore lavandino!"]


async def test_critical_label(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The critical label upgrades any entity to critical."""
    freezer.move_to("2026-12-11 03:00:00+01:00")
    calls = Calls(hass)
    _register(hass, "switch.irrigatore")
    hass.states.async_set("switch.irrigatore", "off", {"friendly_name": "Irrigatore"})
    await _setup(hass)
    _label(hass, "switch.irrigatore", "footman_critico")
    await hass.async_block_till_done()
    hass.states.async_set("switch.irrigatore", "on", {"friendly_name": "Irrigatore"})
    await hass.async_block_till_done()
    assert calls.telegram_messages() == ["🚨 Irrigatore: acceso."]
    assert calls.alexa_messages() == ["Irrigatore: acceso."]


async def test_battery_low_once(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Low battery is reported once until it recovers."""
    freezer.move_to(NOON)
    calls = Calls(hass)
    _register(hass, "sensor.batteria_porta")
    attrs = {
        "device_class": "battery",
        "friendly_name": "Sensore porta",
        "unit_of_measurement": "%",
    }
    hass.states.async_set("sensor.batteria_porta", "40", attrs)
    await _setup(hass)
    _label(hass, "sensor.batteria_porta")
    await hass.async_block_till_done()
    for value in ("14", "12", "10"):
        freezer.tick(timedelta(minutes=30))
        hass.states.async_set("sensor.batteria_porta", value, attrs)
        await hass.async_block_till_done()
    assert calls.telegram_messages() == ["🔔 Batteria bassa: Sensore porta al 14%."]


async def test_unavailable(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """An entity gone for the set time is reported, then its return."""
    freezer.move_to(NOON)
    calls = Calls(hass)
    _register(hass, "switch.presa")
    hass.states.async_set("switch.presa", "off", {"friendly_name": "Presa"})
    await _setup(hass)
    _label(hass, "switch.presa")
    await hass.async_block_till_done()
    hass.states.async_set("switch.presa", "unavailable", {"friendly_name": "Presa"})
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=10, seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    hass.states.async_set("switch.presa", "on", {"friendly_name": "Presa"})
    await hass.async_block_till_done()
    assert calls.telegram_messages() == [
        "🔔 Presa non risponde da 10 minuti.",
        "🔔 Presa è di nuovo raggiungibile.",
    ]


async def test_cooldown(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """The same event within the cooldown is sent once."""
    freezer.move_to(NOON)
    calls = Calls(hass)
    _register(hass, "switch.pompa")
    hass.states.async_set("switch.pompa", "off", {"friendly_name": "Pompa"})
    await _setup(hass)
    _label(hass, "switch.pompa")
    await hass.async_block_till_done()
    for state in ("on", "off", "on"):
        freezer.tick(timedelta(seconds=30))
        hass.states.async_set("switch.pompa", state, {"friendly_name": "Pompa"})
        await hass.async_block_till_done()
    assert calls.telegram_messages() == ["🔔 Pompa: acceso.", "🔔 Pompa: spento."]


async def test_deleted_rule_is_ignored(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Deleting the rule stops notifications."""
    freezer.move_to(NOON)
    calls = Calls(hass)
    _register(hass, "switch.luce")
    hass.states.async_set("switch.luce", "off", {"friendly_name": "Luce"})
    await _setup(hass)
    _label(hass, "switch.luce")
    await hass.async_block_till_done()
    data = hass.config_entries.async_loaded_entries(DOMAIN)[0].runtime_data
    data.watcher.async_delete_rule("switch.luce")
    await hass.async_block_till_done()
    hass.states.async_set("switch.luce", "on", {"friendly_name": "Luce"})
    await hass.async_block_till_done()
    assert calls.telegram == []


async def test_send_service_and_sensors(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """footman.send delivers and updates the sensors."""
    freezer.move_to(NOON)
    calls = Calls(hass)
    await _setup(hass)
    await hass.services.async_call(
        DOMAIN,
        "send",
        {"message": "Il tè è pronto", "channels": ["telegram"]},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert calls.telegram_messages() == ["🔔 Il tè è pronto"]
    assert calls.alexa == []

    registry = er.async_get(hass)
    last = registry.async_get_entity_id(
        "sensor", DOMAIN, f"{_entry_id(hass)}_last_notification"
    )
    today = registry.async_get_entity_id(
        "sensor", DOMAIN, f"{_entry_id(hass)}_notifications_today"
    )
    assert hass.states.get(last).state == "Il tè è pronto"
    assert hass.states.get(today).state == "1"


async def test_disabled_channel_switch(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Turning off the Alexa switch keeps the Echo silent."""
    freezer.move_to(NOON)
    calls = Calls(hass)
    await _setup(hass)
    registry = er.async_get(hass)
    alexa_switch = registry.async_get_entity_id(
        "switch", DOMAIN, f"{_entry_id(hass)}_alexa"
    )
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": alexa_switch}, blocking=True
    )
    await hass.services.async_call(DOMAIN, "test", {}, blocking=True)
    await hass.async_block_till_done()
    assert len(calls.telegram) == 1
    assert calls.alexa == []


def _entry_id(hass: HomeAssistant) -> str:
    return hass.config_entries.async_entries(DOMAIN)[0].entry_id


@pytest.fixture(autouse=True)
async def _time_zone(hass: HomeAssistant) -> None:
    """Run in the user's time zone."""
    await hass.config.async_set_time_zone("Europe/Rome")


async def test_connectivity(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A short drop is ignored; a long one is reported, then the recovery."""
    freezer.move_to(NOON)
    calls = Calls(hass)
    _register(hass, "binary_sensor.dongle")
    attrs = {"device_class": "connectivity", "friendly_name": "Dongle Zigbee"}
    hass.states.async_set("binary_sensor.dongle", "on", attrs)
    await _setup(hass)
    _label(hass, "binary_sensor.dongle")
    await hass.async_block_till_done()

    hass.states.async_set("binary_sensor.dongle", "off", attrs)
    await hass.async_block_till_done()
    freezer.tick(timedelta(seconds=30))
    hass.states.async_set("binary_sensor.dongle", "on", attrs)
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=3))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert calls.telegram == []

    hass.states.async_set("binary_sensor.dongle", "off", attrs)
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=2, seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    hass.states.async_set("binary_sensor.dongle", "on", attrs)
    await hass.async_block_till_done()
    assert calls.telegram_messages() == [
        "🔔 Connessione persa: Dongle Zigbee.",
        "🔔 Connessione ripristinata: Dongle Zigbee.",
    ]


async def test_binary_battery_and_problem(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Binary battery and problem sensors get their own wording."""
    freezer.move_to(NOON)
    calls = Calls(hass)
    _register(hass, "binary_sensor.cam_battery")
    _register(hass, "binary_sensor.tagliando")
    battery = {"device_class": "battery", "friendly_name": "Blink Atrio Battery"}
    problem = {"device_class": "problem", "friendly_name": "Tagliando"}
    hass.states.async_set("binary_sensor.cam_battery", "off", battery)
    hass.states.async_set("binary_sensor.tagliando", "off", problem)
    await _setup(hass)
    _label(hass, "binary_sensor.cam_battery")
    _label(hass, "binary_sensor.tagliando")
    await hass.async_block_till_done()
    hass.states.async_set("binary_sensor.cam_battery", "on", battery)
    hass.states.async_set("binary_sensor.tagliando", "on", problem)
    await hass.async_block_till_done()
    assert sorted(calls.telegram_messages()) == [
        "🔔 Batteria scarica: Blink Atrio Battery.",
        "🔔 Problema segnalato: Tagliando.",
    ]


async def test_running_glitch_at_start(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """on -> off -> on within seconds at start is not a finished cycle."""
    freezer.move_to(NOON)
    calls = Calls(hass)
    _register(hass, "binary_sensor.lavastoviglie_in_esecuzione")
    attrs = {"device_class": "running", "friendly_name": "Lavastoviglie"}
    hass.states.async_set("binary_sensor.lavastoviglie_in_esecuzione", "off", attrs)
    await _setup(hass)
    _label(hass, "binary_sensor.lavastoviglie_in_esecuzione")
    await hass.async_block_till_done()
    for state in ("on", "off", "on"):
        freezer.tick(timedelta(seconds=1))
        hass.states.async_set("binary_sensor.lavastoviglie_in_esecuzione", state, attrs)
        await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=5))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert calls.telegram == []


async def test_appliance_uses_device_name(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The message names the device, not the running sensor."""
    from homeassistant.helpers import device_registry as dr
    from pytest_homeassistant_custom_component.common import MockConfigEntry as MCE

    freezer.move_to(NOON)
    calls = Calls(hass)
    owner = MCE(domain="test")
    owner.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=owner.entry_id,
        identifiers={("test", "dw")},
        name="Lavastoviglie",
    )
    er.async_get(hass).async_get_or_create(
        "binary_sensor",
        "test",
        "dw_running",
        suggested_object_id="lavastoviglie_in_esecuzione",
        device_id=device.id,
    )
    attrs = {"device_class": "running", "friendly_name": "Lavastoviglie In esecuzione"}
    hass.states.async_set("binary_sensor.lavastoviglie_in_esecuzione", "on", attrs)
    await _setup(hass)
    _label(hass, "binary_sensor.lavastoviglie_in_esecuzione")
    await hass.async_block_till_done()
    hass.states.async_set("binary_sensor.lavastoviglie_in_esecuzione", "off", attrs)
    await hass.async_block_till_done()
    freezer.tick(timedelta(seconds=61))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert calls.telegram_messages() == ["🔔 Ciclo terminato: Lavastoviglie."]


async def test_alarm_skips_transitional_states(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Arming is not reported, the final state is."""
    freezer.move_to(NOON)
    calls = Calls(hass)
    _register(hass, "alarm_control_panel.casa")
    attrs = {"friendly_name": "Allarme"}
    hass.states.async_set("alarm_control_panel.casa", "disarmed", attrs)
    await _setup(hass)
    _label(hass, "alarm_control_panel.casa")
    await hass.async_block_till_done()
    for state in ("arming", "armed_away"):
        hass.states.async_set("alarm_control_panel.casa", state, attrs)
        await hass.async_block_till_done()
    assert calls.telegram_messages() == ["🔔 Allarme: inserito (fuori casa)."]


def _appliance(hass: HomeAssistant, key: str, device_name: str, user_name: str):
    """A device with a model-code name and a user name; returns a helper to add entities."""
    from homeassistant.helpers import device_registry as dr
    from pytest_homeassistant_custom_component.common import MockConfigEntry as MCE

    owner = MCE(domain="test")
    owner.add_to_hass(hass)
    registry = dr.async_get(hass)
    device = registry.async_get_or_create(
        config_entry_id=owner.entry_id, identifiers={("test", key)}, name=device_name
    )
    registry.async_update_device(device.id, name_by_user=user_name)

    def add(entity_id: str, state: str, attrs: dict) -> None:
        domain, object_id = entity_id.split(".")
        er.async_get(hass).async_get_or_create(
            domain,
            "test",
            f"{key}_{object_id}",
            suggested_object_id=object_id,
            device_id=device.id,
        )
        hass.states.async_set(entity_id, state, attrs)

    return add


async def _start_cycle(hass, freezer, entity_id, attrs, sequence=("on",)):
    for state in sequence:
        freezer.tick(timedelta(seconds=1))
        hass.states.async_set(entity_id, state, attrs)
        await hass.async_block_till_done()
    freezer.tick(timedelta(seconds=31))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_appliance_start_glitch_and_flicker(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The start is announced once per cycle; glitches and flickers are ignored."""
    freezer.move_to(NOON)
    calls = Calls(hass)
    add = _appliance(hass, "dw", "Samsung Dishwasher (DA_DW)", "Lavastoviglie")
    running = {
        "device_class": "running",
        "friendly_name": "Lavastoviglie In esecuzione",
    }
    add("binary_sensor.lavastoviglie_in_esecuzione", "off", running)
    await _setup(hass, notify_appliance_start=True)
    _label(hass, "binary_sensor.lavastoviglie_in_esecuzione")
    await hass.async_block_till_done()

    await _start_cycle(
        hass,
        freezer,
        "binary_sensor.lavastoviglie_in_esecuzione",
        running,
        sequence=("on", "off", "on"),
    )
    assert calls.telegram_messages() == ["🔔 Avvio: Lavastoviglie."]

    await _start_cycle(
        hass,
        freezer,
        "binary_sensor.lavastoviglie_in_esecuzione",
        running,
        sequence=("off", "on"),
    )
    hass.states.async_set("binary_sensor.lavastoviglie_in_esecuzione", "off", running)
    await hass.async_block_till_done()
    freezer.tick(timedelta(seconds=61))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert calls.telegram_messages()[1:] == ["🔔 Ciclo terminato: Lavastoviglie."]


async def test_start_notice_is_off_by_default(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Without the option, starting an appliance says nothing."""
    freezer.move_to(NOON)
    calls = Calls(hass)
    _register(hass, "binary_sensor.lavatrice_in_funzione")
    attrs = {"device_class": "running", "friendly_name": "Lavatrice in funzione"}
    hass.states.async_set("binary_sensor.lavatrice_in_funzione", "off", attrs)
    await _setup(hass)
    _label(hass, "binary_sensor.lavatrice_in_funzione")
    await hass.async_block_till_done()
    await _start_cycle(hass, freezer, "binary_sensor.lavatrice_in_funzione", attrs)
    assert calls.telegram == []


async def test_details_and_dictionary(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Detail entities and the value dictionary end up in the message."""
    freezer.move_to(NOON)
    calls = Calls(hass)
    for entity_id in ("binary_sensor.lavastoviglie_in_esecuzione", "select.ciclo"):
        _register(hass, entity_id)
    hass.states.async_set(
        "binary_sensor.lavastoviglie_in_esecuzione",
        "on",
        {"device_class": "running", "friendly_name": "Lavastoviglie In esecuzione"},
    )
    hass.states.async_set("select.ciclo", "8a", {"friendly_name": "Ciclo"})
    entry = await _setup(hass)
    entry.runtime_data.watcher.async_set_rule(
        Rule(
            entity_id="binary_sensor.lavastoviglie_in_esecuzione",
            details=["select.ciclo"],
            values={"8a": "Eco"},
        )
    )
    await hass.async_block_till_done()
    hass.states.async_set(
        "binary_sensor.lavastoviglie_in_esecuzione",
        "off",
        {"device_class": "running", "friendly_name": "Lavastoviglie In esecuzione"},
    )
    await hass.async_block_till_done()
    freezer.tick(timedelta(seconds=61))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert calls.telegram_messages() == [
        "🔔 Ciclo terminato: Lavastoviglie — Ciclo: Eco."
    ]


async def test_websocket_rules_and_exclusions(
    hass: HomeAssistant, hass_ws_client
) -> None:
    """The panel lists entities, saves rules and exclusions."""
    _register(hass, "binary_sensor.porta")
    hass.states.async_set(
        "binary_sensor.porta", "off", {"device_class": "door", "friendly_name": "Porta"}
    )
    entry = await _setup(hass)
    client = await hass_ws_client(hass)

    await client.send_json_auto_id({"type": "footman/entities"})
    msg = await client.receive_json()
    assert msg["success"]
    row = next(
        e for e in msg["result"]["entities"] if e["entity_id"] == "binary_sensor.porta"
    )
    assert row["kind"] == "opening"
    assert row["categories"] == ["openings"]
    assert row["rule"] is None

    await client.send_json_auto_id(
        {"type": "footman/rule/get", "entity_id": "binary_sensor.porta"}
    )
    msg = await client.receive_json()
    assert msg["result"]["saved"] is False
    rule = msg["result"]["rule"]
    assert rule["open_minutes"] == 10
    assert msg["result"]["preview"][0]["message"] == "Porta è aperta da 10 minuti."

    rule["open_minutes"] = 3
    rule["priority"] = "critical"
    await client.send_json_auto_id({"type": "footman/rule/save", "rule": rule})
    msg = await client.receive_json()
    assert msg["success"]
    watch = entry.runtime_data.watcher.watches["binary_sensor.porta"]
    assert watch.critical
    assert watch.rule.open_minutes == 3

    await client.send_json_auto_id(
        {
            "type": "footman/exclude",
            "target": "integration",
            "item": "test",
            "excluded": True,
        }
    )
    msg = await client.receive_json()
    assert msg["result"]["excluded"]["integrations"] == ["test"]
    await client.send_json_auto_id({"type": "footman/entities"})
    msg = await client.receive_json()
    row = next(
        e for e in msg["result"]["entities"] if e["entity_id"] == "binary_sensor.porta"
    )
    assert row["excluded"] is True

    await client.send_json_auto_id(
        {"type": "footman/rule/delete", "entity_id": "binary_sensor.porta"}
    )
    msg = await client.receive_json()
    assert msg["success"]
    assert "binary_sensor.porta" not in entry.runtime_data.watcher.watches


async def test_rules_survive_restart(hass: HomeAssistant, hass_storage) -> None:
    """Rules are saved and read back."""
    hass_storage["footman.rules"] = {
        "version": 1,
        "key": "footman.rules",
        "data": {
            "rules": [{"entity_id": "switch.pompa", "priority": "critical"}],
            "excluded": {"devices": ["abc"], "entities": [], "integrations": []},
            "labels_imported": True,
        },
    }
    hass.states.async_set("switch.pompa", "off")
    entry = await _setup(hass)
    data = entry.runtime_data
    assert data.watcher.watches["switch.pompa"].critical
    assert data.store.exclusions.devices == {"abc"}
