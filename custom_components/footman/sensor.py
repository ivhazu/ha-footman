"""Sensors: last notification, today's count, watched entities."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_change

from . import FootmanConfigEntry, FootmanData
from .const import SIGNAL_NOTIFICATION_SENT
from .entity import FootmanEntity

MAX_STATE_LENGTH = 255


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FootmanConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    data = entry.runtime_data
    async_add_entities(
        [
            LastNotificationSensor(entry, data),
            TodayCountSensor(entry, data),
            WatchedSensor(entry, data),
        ]
    )


class _FootmanSensor(FootmanEntity, SensorEntity):
    def __init__(self, entry: FootmanConfigEntry, data: FootmanData, key: str) -> None:
        super().__init__(entry, key)
        self._data = data

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                f"{SIGNAL_NOTIFICATION_SENT}_{self._entry.entry_id}",
                self.async_write_ha_state,
            )
        )


class LastNotificationSensor(_FootmanSensor):
    """The last message delivered."""

    _attr_icon = "mdi:message-text-outline"

    def __init__(self, entry: FootmanConfigEntry, data: FootmanData) -> None:
        """Initialize."""
        super().__init__(entry, data, "last_notification")

    @property
    def native_value(self) -> str | None:
        """Return the message."""
        if (last := self._data.router.last) is None:
            return None
        return last.notification.message[:MAX_STATE_LENGTH]

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return details of the last delivery."""
        if (last := self._data.router.last) is None:
            return None
        return {
            "priority": last.notification.priority.value,
            "entity_id": last.notification.entity_id,
            "channels": [c.value for c in last.delivered],
            "skipped": {c.value: reason for c, reason in last.skipped.items()},
            "time": last.notification.created.isoformat(),
        }


class TodayCountSensor(_FootmanSensor):
    """How many notifications were delivered today."""

    _attr_icon = "mdi:counter"
    _attr_state_class = SensorStateClass.TOTAL

    def __init__(self, entry: FootmanConfigEntry, data: FootmanData) -> None:
        """Initialize."""
        super().__init__(entry, data, "notifications_today")

    async def async_added_to_hass(self) -> None:
        """Reset at midnight."""
        await super().async_added_to_hass()

        @callback
        def _midnight(_now: object) -> None:
            self._data.router.reset_daily_count_if_needed()
            self.async_write_ha_state()

        self.async_on_remove(
            async_track_time_change(self.hass, _midnight, hour=0, minute=0, second=1)
        )

    @property
    def native_value(self) -> int:
        """Return the count."""
        return self._data.router.sent_today


class WatchedSensor(_FootmanSensor):
    """How many entities Footman is watching, and which."""

    _attr_icon = "mdi:eye-outline"

    def __init__(self, entry: FootmanConfigEntry, data: FootmanData) -> None:
        """Initialize."""
        super().__init__(entry, data, "watched_entities")

    async def async_added_to_hass(self) -> None:
        """Follow changes of the watched set."""
        await super().async_added_to_hass()
        self.async_on_remove(self._data.watcher.add_listener(self.async_write_ha_state))

    @property
    def native_value(self) -> int:
        """Return the number of watched entities."""
        return len(self._data.watcher.watches)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the watched entities."""
        return {
            "entities": sorted(self._data.watcher.watches),
            "critical": sorted(
                entity_id
                for entity_id, watch in self._data.watcher.watches.items()
                if watch.critical
            ),
        }
