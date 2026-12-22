"""Websocket commands used by the Footman panel."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.components import websocket_api
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, State, callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.loader import async_get_integrations
import voluptuous as vol

from .const import DOMAIN, Priority
from .models import DeliveryResult, Notification
from .rules import Rule, categories, classify
from .watcher import preview_messages

if TYPE_CHECKING:
    from . import FootmanData

RULE_SCHEMA = vol.Schema(
    {
        vol.Required("entity_id"): str,
        vol.Optional("enabled"): bool,
        vol.Optional("priority"): vol.In([p.value for p in Priority]),
        vol.Optional("open_minutes"): vol.All(int, vol.Range(min=1, max=1440)),
        vol.Optional("finish_seconds"): vol.All(int, vol.Range(min=0, max=3600)),
        vol.Optional("notify_start"): bool,
        vol.Optional("connectivity_minutes"): vol.All(int, vol.Range(min=0, max=1440)),
        vol.Optional("battery_threshold"): vol.All(int, vol.Range(min=1, max=99)),
        vol.Optional("notify_unavailable"): bool,
        vol.Optional("unavailable_minutes"): vol.All(int, vol.Range(min=1, max=1440)),
        vol.Optional("details"): [str],
        vol.Optional("values"): {str: str},
    },
    extra=vol.REMOVE_EXTRA,
)


@callback
def async_register_commands(hass: HomeAssistant) -> None:
    """Register the panel's commands."""
    for command in (
        ws_entities,
        ws_rule_get,
        ws_rule_save,
        ws_rule_delete,
        ws_exclude,
        ws_preview,
        ws_test_rule,
    ):
        websocket_api.async_register_command(hass, command)


def _data(hass: HomeAssistant) -> FootmanData | None:
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    return entries[0].runtime_data if entries else None


def _not_loaded(connection: websocket_api.ActiveConnection, msg_id: int) -> None:
    connection.send_error(msg_id, "not_loaded", "Footman is not loaded")


def _device_name(device: dr.DeviceEntry | None) -> str | None:
    if device is None:
        return None
    return device.name_by_user or device.name


def _entity_name(
    entry: er.RegistryEntry | None, state: State | None, device: dr.DeviceEntry | None
) -> str:
    """Friendly name as shown in Home Assistant."""
    if state is not None and state.name:
        return state.name
    if entry is not None:
        own = entry.name or entry.original_name
        device_name = _device_name(device)
        if own and device_name and entry.has_entity_name:
            return f"{device_name} {own}"
        if own:
            return own
        if device_name:
            return device_name
    return state.entity_id if state else (entry.entity_id if entry else "")


def _short_name(entry: er.RegistryEntry | None, state: State | None) -> str:
    if entry is not None and (own := entry.name or entry.original_name):
        return own
    if state is not None:
        return state.name or state.entity_id
    return entry.entity_id if entry else ""


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "footman/entities"})
@websocket_api.async_response
async def ws_entities(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """All entities the panel can offer, with their rule and exclusion."""
    data = _data(hass)
    if data is None:
        _not_loaded(connection, msg["id"])
        return
    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    store = data.store
    excluded = store.exclusions

    rows: list[dict[str, Any]] = []
    platforms: set[str] = set()
    seen: set[str] = set()

    def add(entry: er.RegistryEntry | None, state: State | None) -> None:
        entity_id = entry.entity_id if entry else state.entity_id  # type: ignore[union-attr]
        seen.add(entity_id)
        device = (
            devices.async_get(entry.device_id) if entry and entry.device_id else None
        )
        domain = entity_id.split(".", 1)[0]
        device_class = None
        if state is not None:
            device_class = state.attributes.get("device_class")
        if device_class is None and entry is not None:
            device_class = entry.device_class or entry.original_device_class
        platform = entry.platform if entry else None
        if platform:
            platforms.add(platform)
        rule = store.rules.get(entity_id)
        rows.append(
            {
                "entity_id": entity_id,
                "name": _entity_name(entry, state, device),
                "short_name": _short_name(entry, state),
                "device_id": device.id if device else None,
                "device_name": _device_name(device),
                "integration": platform,
                "domain": domain,
                "device_class": device_class,
                "kind": classify(domain, device_class).value,
                "categories": [
                    c.value for c in categories(domain, device_class, platform)
                ],
                "state": state.state if state else None,
                "unit": state.attributes.get("unit_of_measurement") if state else None,
                "icon": (entry.icon or entry.original_icon) if entry else None,
                "rule": rule.as_dict() if rule else None,
                "excluded": (
                    entity_id in excluded.entities
                    or (device is not None and device.id in excluded.devices)
                    or (platform is not None and platform in excluded.integrations)
                ),
            }
        )

    for entry in entities.entities.values():
        if entry.disabled_by or entry.hidden_by:
            continue
        if entry.entity_category is EntityCategory.CONFIG:
            continue
        if entry.platform == DOMAIN:
            continue
        add(entry, hass.states.get(entry.entity_id))
    # Entities without a unique id (YAML) exist only in the state machine.
    for state in hass.states.async_all():
        if state.entity_id not in seen and state.domain not in ("zone", "sun"):
            add(None, state)

    integrations = await async_get_integrations(hass, platforms)
    names = {
        domain: (item.name if not isinstance(item, Exception) else domain)
        for domain, item in integrations.items()
    }
    connection.send_result(
        msg["id"],
        {
            "entities": rows,
            "integrations": names,
            "excluded": excluded.as_dict(),
            "defaults": {
                "open_minutes": data.watcher.defaults.open_minutes,
                "battery_threshold": data.watcher.defaults.battery_threshold,
                "notify_unavailable": data.watcher.defaults.notify_unavailable,
                "unavailable_minutes": data.watcher.defaults.unavailable_minutes,
                "notify_start": data.watcher.defaults.notify_start,
            },
        },
    )


def _siblings(hass: HomeAssistant, entity_id: str) -> list[dict[str, Any]]:
    """Other entities of the same device, offered as message details."""
    entities = er.async_get(hass)
    entry = entities.async_get(entity_id)
    if entry is None or entry.device_id is None:
        return []
    result = []
    for sibling in er.async_entries_for_device(entities, entry.device_id):
        if sibling.entity_id == entity_id or sibling.disabled_by:
            continue
        state = hass.states.get(sibling.entity_id)
        result.append(
            {
                "entity_id": sibling.entity_id,
                "name": _short_name(sibling, state),
                "state": state.state if state else None,
                "unit": state.attributes.get("unit_of_measurement") if state else None,
                "device_class": (
                    state.attributes.get("device_class") if state else None
                ),
                "options": (state.attributes.get("options") if state else None) or [],
                "category": sibling.entity_category.value
                if sibling.entity_category
                else None,
            }
        )
    result.sort(key=lambda item: (item["category"] is not None, item["name"].lower()))
    return result


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "footman/rule/get", vol.Required("entity_id"): str}
)
@callback
def ws_rule_get(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """The saved rule of an entity, or the one Footman proposes."""
    data = _data(hass)
    if data is None:
        _not_loaded(connection, msg["id"])
        return
    entity_id = msg["entity_id"]
    state = hass.states.get(entity_id)
    domain = entity_id.split(".", 1)[0]
    device_class = state.attributes.get("device_class") if state else None
    kind = classify(domain, device_class)
    rule = data.store.rules.get(entity_id)
    saved = rule is not None
    if rule is None:
        rule = Rule.proposal(entity_id, kind, data.watcher.defaults)
    connection.send_result(
        msg["id"],
        {
            "rule": rule.as_dict(),
            "saved": saved,
            "kind": kind.value,
            "state": state.state if state else None,
            "options": (state.attributes.get("options") if state else None) or [],
            "siblings": _siblings(hass, entity_id),
            "preview": preview_messages(hass, data.composer, rule),
        },
    )


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "footman/rule/save", vol.Required("rule"): RULE_SCHEMA}
)
@callback
def ws_rule_save(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """Save a rule and start watching its entity."""
    data = _data(hass)
    if data is None:
        _not_loaded(connection, msg["id"])
        return
    rule = Rule.from_dict(msg["rule"])
    data.watcher.async_set_rule(rule)
    connection.send_result(msg["id"], {"rule": rule.as_dict()})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "footman/rule/delete", vol.Required("entity_id"): str}
)
@callback
def ws_rule_delete(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """Stop watching an entity and forget its rule."""
    data = _data(hass)
    if data is None:
        _not_loaded(connection, msg["id"])
        return
    data.watcher.async_delete_rule(msg["entity_id"])
    connection.send_result(msg["id"])


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "footman/exclude",
        vol.Required("target"): vol.In(["device", "entity", "integration"]),
        vol.Required("item"): str,
        vol.Required("excluded"): bool,
    }
)
@callback
def ws_exclude(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """Hide (or show again) a device, entity or integration."""
    data = _data(hass)
    if data is None:
        _not_loaded(connection, msg["id"])
        return
    target = data.store.exclusions.target(msg["target"])
    if msg["excluded"]:
        target.add(msg["item"])
    else:
        target.discard(msg["item"])
    data.store.async_schedule_save()
    connection.send_result(msg["id"], {"excluded": data.store.exclusions.as_dict()})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "footman/preview", vol.Required("rule"): RULE_SCHEMA}
)
@callback
def ws_preview(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """Example messages for a rule that is being edited."""
    data = _data(hass)
    if data is None:
        _not_loaded(connection, msg["id"])
        return
    rule = Rule.from_dict(msg["rule"])
    connection.send_result(
        msg["id"], {"preview": preview_messages(hass, data.composer, rule)}
    )


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "footman/test_rule", vol.Required("rule"): RULE_SCHEMA}
)
@websocket_api.async_response
async def ws_test_rule(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """Send the rule's example message through the configured channels."""
    data = _data(hass)
    if data is None:
        _not_loaded(connection, msg["id"])
        return
    rule = Rule.from_dict(msg["rule"])
    preview = preview_messages(hass, data.composer, rule)
    if not preview:
        connection.send_error(msg["id"], "no_state", "The entity has no state")
        return
    results = await data.router.async_dispatch(
        Notification(
            message=preview[-1]["message"],
            priority=rule.priority,
            entity_id=rule.entity_id,
        )
    )
    connection.send_result(
        msg["id"], {"message": preview[-1]["message"], "results": _plain(results)}
    )


def _plain(result: DeliveryResult) -> dict[str, Any]:
    """Delivery result in a JSON-friendly form."""
    return {
        "delivered": [channel.value for channel in result.delivered],
        "skipped": {channel.value: why for channel, why in result.skipped.items()},
    }
