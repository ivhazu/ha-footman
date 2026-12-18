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
    CONF_CRITICAL_LABEL,
    CONF_LABEL,
    CONF_LANGUAGE,
    CONF_NOTIFY_UNAVAILABLE,
    CONF_OPEN_MINUTES,
    CONF_TELEGRAM_TARGETS,
    CONF_UNAVAILABLE_MINUTES,
    DOMAIN,
)
from custom_components.footman.router import in_window

TELEGRAM = "notify.telegram_andrea"
ECHO = "media_player.echo_dot"

BASE = {
    CONF_LANGUAGE: "it",
    CONF_TELEGRAM_TARGETS: [TELEGRAM],
    CONF_ALEXA_TARGETS: [ECHO],
    CONF_ALEXA_DND_START: "22:30:00",
    CONF_ALEXA_DND_END: "07:30:00",
    CONF_LABEL: "footman",
    CONF_CRITICAL_LABEL: "footman_critico",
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
    """Give an entity a Footman label."""
    label_id = lr.async_get(hass).async_get_label_by_name(label).label_id
    er.async_get(hass).async_update_entity(entity_id, labels={label_id})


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
                CONF_LABEL: "footman",
                CONF_CRITICAL_LABEL: "footman_critico",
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


async def test_labels_are_created(hass: HomeAssistant) -> None:
    """Setting up creates both labels."""
    await _setup(hass)
    labels = lr.async_get(hass)
    assert labels.async_get_label_by_name("footman")
    assert labels.async_get_label_by_name("footman_critico")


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


async def test_unlabelled_entity_is_ignored(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Removing the label stops notifications."""
    freezer.move_to(NOON)
    calls = Calls(hass)
    _register(hass, "switch.luce")
    hass.states.async_set("switch.luce", "off", {"friendly_name": "Luce"})
    await _setup(hass)
    _label(hass, "switch.luce")
    await hass.async_block_till_done()
    er.async_get(hass).async_update_entity("switch.luce", labels=set())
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


async def test_oven_start_with_details(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The oven start names the mode, the temperature and the cooking time."""
    freezer.move_to(NOON)
    calls = Calls(hass)
    add = _appliance(hass, "oven", "Samsung Oven (TP1X) Main oven", "Forno")
    running = {"device_class": "running", "friendly_name": "Forno In esecuzione"}
    add("binary_sensor.forno_in_esecuzione", "off", running)
    add(
        "select.forno_modalita_di_cottura",
        "Upper Convection",
        {"options": ["no_operation", "Upper Convection"]},
    )
    add(
        "number.forno_valore_impostato",
        "180",
        {"device_class": "temperature", "unit_of_measurement": "°C"},
    )
    add("number.forno_tempo_di_cottura", "45", {"unit_of_measurement": "min"})
    add("sensor.forno_temperatura", "25", {"device_class": "temperature"})
    await _setup(hass, notify_appliance_start=True)
    _label(hass, "binary_sensor.forno_in_esecuzione")
    await hass.async_block_till_done()

    await _start_cycle(hass, freezer, "binary_sensor.forno_in_esecuzione", running)
    assert calls.telegram_messages() == [
        "🔔 Avvio: Forno — Ventilato · 180 °C · 45 min."
    ]


async def test_dishwasher_start_glitch_and_end_time(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The start glitch is ignored, the start is announced once, then the end."""
    freezer.move_to(NOON)
    calls = Calls(hass)
    add = _appliance(hass, "dw", "Samsung Dishwasher (DA_DW)", "Lavastoviglie")
    running = {
        "device_class": "running",
        "friendly_name": "Lavastoviglie In esecuzione",
    }
    add("binary_sensor.lavastoviglie_in_esecuzione", "off", running)
    add("select.lavastoviglie_ciclo", "8a", {"options": ["82", "8a"]})
    add("number.lavastoviglie_ritardo_di_avvio", "0.0", {"device_class": "duration"})
    add(
        "sensor.lavastoviglie_fine_stimata",
        "2026-12-11T13:36:00+00:00",
        {"device_class": "timestamp"},
    )
    add(
        "sensor.lavastoviglie_tempo_di_completamento",
        "156",
        {"device_class": "duration", "unit_of_measurement": "min"},
    )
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
    assert calls.telegram_messages() == [
        "🔔 Avvio: Lavastoviglie — Eco · fine prevista alle 14:36."
    ]

    # A brief flicker in the middle of the cycle announces nothing.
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
