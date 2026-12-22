"""Footman: smart notifications for Home Assistant."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import time, timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util
import voluptuous as vol

from .channels import AlexaChannel, TelegramChannel
from .composer import Composer
from .const import (
    ATTR_CHANNELS,
    ATTR_MESSAGE,
    ATTR_PRIORITY,
    ATTR_TITLE,
    CONF_ALEXA_DND_END,
    CONF_ALEXA_DND_START,
    CONF_ALEXA_TARGETS,
    CONF_BATTERY_THRESHOLD,
    CONF_COOLDOWN_MINUTES,
    CONF_LANGUAGE,
    CONF_NOTIFY_APPLIANCE_START,
    CONF_NOTIFY_UNAVAILABLE,
    CONF_OPEN_MINUTES,
    CONF_TELEGRAM_TARGETS,
    CONF_UNAVAILABLE_MINUTES,
    DEFAULT_ALEXA_DND_END,
    DEFAULT_ALEXA_DND_START,
    DEFAULT_BATTERY_THRESHOLD,
    DEFAULT_COOLDOWN_MINUTES,
    DEFAULT_LANGUAGE,
    DEFAULT_OPEN_MINUTES,
    DEFAULT_UNAVAILABLE_MINUTES,
    DOMAIN,
    SERVICE_SEND,
    SERVICE_TEST,
    Channel,
    Priority,
)
from .models import Notification
from .panel import async_register_panel, async_remove_panel
from .router import Router
from .rules import Defaults
from .store import FootmanStore
from .watcher import Watcher
from .websocket_api import async_register_commands

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.SWITCH]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

SEND_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_MESSAGE): cv.string,
        vol.Optional(ATTR_TITLE): cv.string,
        vol.Optional(ATTR_PRIORITY, default=Priority.NORMAL.value): vol.In(
            [p.value for p in Priority]
        ),
        vol.Optional(ATTR_CHANNELS): vol.All(
            cv.ensure_list, [vol.In([c.value for c in Channel])]
        ),
    }
)


@dataclass
class FootmanData:
    """Runtime objects of a Footman entry."""

    router: Router
    watcher: Watcher
    composer: Composer
    store: FootmanStore


type FootmanConfigEntry = ConfigEntry[FootmanData]


def _parse_time(value: str | None, default: str) -> time:
    parsed = dt_util.parse_time(value or default)
    return parsed or dt_util.parse_time(default)  # type: ignore[return-value]


def merged_config(entry: ConfigEntry) -> dict:
    """Entry data overridden by options."""
    return {**entry.data, **entry.options}


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register services once."""

    def _entry() -> FootmanConfigEntry:
        entries = hass.config_entries.async_loaded_entries(DOMAIN)
        if not entries:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="not_loaded"
            )
        return entries[0]

    async def _send(call: ServiceCall) -> None:
        data: FootmanData = _entry().runtime_data
        channels = call.data.get(ATTR_CHANNELS)
        await data.router.async_dispatch(
            Notification(
                message=call.data[ATTR_MESSAGE],
                title=call.data.get(ATTR_TITLE),
                priority=Priority(call.data[ATTR_PRIORITY]),
                channels={Channel(c) for c in channels} if channels else None,
            )
        )

    async def _test(call: ServiceCall) -> None:
        data: FootmanData = _entry().runtime_data
        await data.router.async_dispatch(
            Notification(message=data.composer.text("test"))
        )

    hass.services.async_register(DOMAIN, SERVICE_SEND, _send, schema=SEND_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_TEST, _test)
    async_register_commands(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: FootmanConfigEntry) -> bool:
    """Set up Footman from a config entry."""
    conf = merged_config(entry)
    composer = await Composer.async_create(
        hass, conf.get(CONF_LANGUAGE, DEFAULT_LANGUAGE)
    )
    router = Router(
        hass,
        entry.entry_id,
        TelegramChannel(hass, conf.get(CONF_TELEGRAM_TARGETS, [])),
        AlexaChannel(hass, conf.get(CONF_ALEXA_TARGETS, [])),
        alexa_dnd_start=_parse_time(
            conf.get(CONF_ALEXA_DND_START), DEFAULT_ALEXA_DND_START
        ),
        alexa_dnd_end=_parse_time(conf.get(CONF_ALEXA_DND_END), DEFAULT_ALEXA_DND_END),
        cooldown=timedelta(
            minutes=conf.get(CONF_COOLDOWN_MINUTES, DEFAULT_COOLDOWN_MINUTES)
        ),
    )
    store = FootmanStore(hass)
    await store.async_load()
    defaults = Defaults(
        open_minutes=conf.get(CONF_OPEN_MINUTES, DEFAULT_OPEN_MINUTES),
        battery_threshold=conf.get(CONF_BATTERY_THRESHOLD, DEFAULT_BATTERY_THRESHOLD),
        notify_unavailable=conf.get(CONF_NOTIFY_UNAVAILABLE, True),
        unavailable_minutes=conf.get(
            CONF_UNAVAILABLE_MINUTES, DEFAULT_UNAVAILABLE_MINUTES
        ),
        notify_start=conf.get(CONF_NOTIFY_APPLIANCE_START, False),
    )
    watcher = Watcher(hass, store, defaults, composer, router.async_dispatch)
    entry.runtime_data = FootmanData(
        router=router, watcher=watcher, composer=composer, store=store
    )

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    async def _start(_hass: HomeAssistant) -> None:
        await watcher.async_start()

    # The registries are complete once Home Assistant has started.
    entry.async_on_unload(async_at_started(hass, _start))
    await async_register_panel(hass)
    entry.async_on_unload(watcher.async_stop)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload after the options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: FootmanConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.store.async_save()
        async_remove_panel(hass)
    return unloaded
