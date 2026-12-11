"""Delivery channels: Telegram and Alexa."""

from __future__ import annotations

import logging
import re

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from .const import Priority
from .models import Notification

_LOGGER = logging.getLogger(__name__)

TELEGRAM_PREFIX = {Priority.CRITICAL: "🚨 ", Priority.NORMAL: "🔔 "}

# Emoji and pictographs read badly when spoken.
_EMOJI_RE = re.compile(
    "[\U0001f300-\U0001faff\U00002600-\U000027bf\U0001f1e6-\U0001f1ff️]"
)


def spoken_text(text: str) -> str:
    """Make a message suitable for text-to-speech."""
    text = _EMOJI_RE.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


class TelegramChannel:
    """Send messages to Telegram through its notify entities."""

    def __init__(self, hass: HomeAssistant, targets: list[str]) -> None:
        """Initialize with a list of notify entity ids."""
        self._hass = hass
        self.targets = targets

    async def async_send(self, notification: Notification) -> None:
        """Send a notification to every target."""
        if not self.targets:
            raise HomeAssistantError("No Telegram targets configured")
        message = TELEGRAM_PREFIX[notification.priority] + notification.message
        data: dict[str, object] = {"entity_id": self.targets, "message": message}
        if notification.title:
            data["title"] = notification.title
        await self._hass.services.async_call(
            "notify", "send_message", data, blocking=True
        )


class AlexaChannel:
    """Announce messages on Echo devices.

    Works with the Alexa Media Player custom integration (preferred, it plays
    the announcement chime) and falls back to the core Alexa Devices
    integration's notify entities.
    """

    def __init__(self, hass: HomeAssistant, targets: list[str]) -> None:
        """Initialize with a list of media_player entity ids."""
        self._hass = hass
        self.targets = targets

    def _split_targets(self) -> tuple[list[str], list[str], list[str]]:
        """Group targets by the integration that can speak on them."""
        registry = er.async_get(self._hass)
        alexa_media: list[str] = []
        alexa_devices_notify: list[str] = []
        unsupported: list[str] = []
        for entity_id in self.targets:
            entry = registry.async_get(entity_id)
            platform = entry.platform if entry else None
            if platform == "alexa_media":
                alexa_media.append(entity_id)
                continue
            if platform == "alexa_devices" and entry and entry.device_id:
                announce = [
                    item.entity_id
                    for item in er.async_entries_for_device(registry, entry.device_id)
                    if item.domain == "notify" and item.entity_id.endswith("_announce")
                ]
                if announce:
                    alexa_devices_notify.extend(announce)
                    continue
            unsupported.append(entity_id)
        return alexa_media, alexa_devices_notify, unsupported

    async def async_send(self, notification: Notification) -> None:
        """Announce a notification on every target."""
        if not self.targets:
            raise HomeAssistantError("No Alexa targets configured")
        message = spoken_text(notification.message)
        alexa_media, alexa_devices_notify, unsupported = self._split_targets()

        if unsupported:
            _LOGGER.warning(
                "These Alexa targets are not handled by Alexa Media Player or "
                "Alexa Devices and were skipped: %s",
                ", ".join(unsupported),
            )

        sent = False
        if alexa_media and self._hass.services.has_service("notify", "alexa_media"):
            await self._hass.services.async_call(
                "notify",
                "alexa_media",
                {
                    "message": message,
                    "target": alexa_media,
                    "data": {"type": "announce"},
                },
                blocking=True,
            )
            sent = True
        elif alexa_media:
            _LOGGER.warning("notify.alexa_media is not available yet")

        if alexa_devices_notify:
            await self._hass.services.async_call(
                "notify",
                "send_message",
                {"entity_id": alexa_devices_notify, "message": message},
                blocking=True,
            )
            sent = True

        if not sent:
            raise HomeAssistantError("No Alexa target could be reached")
