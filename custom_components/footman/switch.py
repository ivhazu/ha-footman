"""Switches to enable channels and Alexa's do-not-disturb window."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import FootmanConfigEntry
from .const import Channel
from .entity import FootmanEntity
from .router import Router


@dataclass(frozen=True, kw_only=True)
class FootmanSwitchDescription(SwitchEntityDescription):
    """Describe a Footman switch."""

    get: Callable[[Router], bool]
    set: Callable[[Router, bool], None]


def _set_channel(channel: Channel) -> Callable[[Router, bool], None]:
    def _set(router: Router, value: bool) -> None:
        router.enabled[channel] = value

    return _set


def _set_dnd(router: Router, value: bool) -> None:
    router.alexa_dnd_enabled = value


SWITCHES: tuple[FootmanSwitchDescription, ...] = (
    FootmanSwitchDescription(
        key="telegram",
        icon="mdi:send",
        get=lambda router: router.enabled[Channel.TELEGRAM],
        set=_set_channel(Channel.TELEGRAM),
    ),
    FootmanSwitchDescription(
        key="alexa",
        icon="mdi:account-voice",
        get=lambda router: router.enabled[Channel.ALEXA],
        set=_set_channel(Channel.ALEXA),
    ),
    FootmanSwitchDescription(
        key="alexa_dnd",
        icon="mdi:sleep",
        entity_category=EntityCategory.CONFIG,
        get=lambda router: router.alexa_dnd_enabled,
        set=_set_dnd,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FootmanConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the switches."""
    router = entry.runtime_data.router
    async_add_entities(FootmanSwitch(entry, router, desc) for desc in SWITCHES)


class FootmanSwitch(FootmanEntity, SwitchEntity, RestoreEntity):
    """A Footman runtime switch."""

    entity_description: FootmanSwitchDescription

    def __init__(
        self,
        entry: FootmanConfigEntry,
        router: Router,
        description: FootmanSwitchDescription,
    ) -> None:
        """Initialize."""
        super().__init__(entry, description.key)
        self.entity_description = description
        self._router = router

    async def async_added_to_hass(self) -> None:
        """Restore the previous state."""
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None:
            self.entity_description.set(self._router, last.state == "on")

    @property
    def is_on(self) -> bool:
        """Return the switch state."""
        return self.entity_description.get(self._router)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on."""
        self.entity_description.set(self._router, True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off."""
        self.entity_description.set(self._router, False)
        self.async_write_ha_state()
