"""Decide where and whether a notification is delivered."""

from __future__ import annotations

from datetime import datetime, time, timedelta
import logging

from homeassistant.core import HomeAssistant
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.util import dt as dt_util

from .channels import AlexaChannel, TelegramChannel
from .const import (
    EVENT_NOTIFICATION_SENT,
    SIGNAL_NOTIFICATION_SENT,
    Channel,
    Priority,
)
from .models import DeliveryResult, Notification

_LOGGER = logging.getLogger(__name__)


def in_window(now: time, start: time, end: time) -> bool:
    """Return True if now falls in [start, end), also across midnight."""
    if start == end:
        return False
    if start < end:
        return start <= now < end
    return now >= start or now < end


class Router:
    """Apply priority, do-not-disturb and cooldown, then deliver."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        telegram: TelegramChannel,
        alexa: AlexaChannel,
        *,
        alexa_dnd_start: time,
        alexa_dnd_end: time,
        cooldown: timedelta,
    ) -> None:
        """Initialize the router."""
        self._hass = hass
        self._entry_id = entry_id
        self.telegram = telegram
        self.alexa = alexa
        self.alexa_dnd_start = alexa_dnd_start
        self.alexa_dnd_end = alexa_dnd_end
        self.cooldown = cooldown
        # Runtime switches (restored by the switch platform).
        self.enabled: dict[Channel, bool] = {
            Channel.TELEGRAM: True,
            Channel.ALEXA: True,
        }
        self.alexa_dnd_enabled = True
        self._last_sent: dict[str, datetime] = {}
        self.last: DeliveryResult | None = None
        self.sent_today = 0
        self._today = dt_util.now().date()

    def alexa_dnd_active(self, now: datetime | None = None) -> bool:
        """Return True if Alexa is in its quiet window right now."""
        if not self.alexa_dnd_enabled:
            return False
        now = now or dt_util.now()
        return in_window(now.time(), self.alexa_dnd_start, self.alexa_dnd_end)

    def _in_cooldown(self, notification: Notification) -> bool:
        if notification.priority is Priority.CRITICAL or not notification.key:
            return False
        last = self._last_sent.get(notification.key)
        return last is not None and notification.created - last < self.cooldown

    async def async_dispatch(self, notification: Notification) -> DeliveryResult:
        """Deliver a notification on the channels that apply."""
        result = DeliveryResult(notification)
        if self._in_cooldown(notification):
            _LOGGER.debug("Cooldown, dropped: %s", notification.message)
            for channel in Channel:
                result.skipped[channel] = "cooldown"
            return result

        wanted = notification.channels or set(Channel)
        for channel in Channel:
            if channel not in wanted:
                continue
            if not self.enabled[channel]:
                result.skipped[channel] = "disabled"
                continue
            if channel is Channel.ALEXA:
                if not self.alexa.targets:
                    result.skipped[channel] = "no_targets"
                    continue
                if (
                    notification.priority is not Priority.CRITICAL
                    and self.alexa_dnd_active()
                ):
                    result.skipped[channel] = "do_not_disturb"
                    continue
                sender = self.alexa
            else:
                if not self.telegram.targets:
                    result.skipped[channel] = "no_targets"
                    continue
                sender = self.telegram
            try:
                await sender.async_send(notification)
            except Exception as err:  # noqa: BLE001 - one channel must not break the other
                _LOGGER.error("Footman could not deliver on %s: %s", channel, err)
                result.skipped[channel] = "error"
            else:
                result.delivered.append(channel)

        if result.delivered:
            if notification.key:
                self._last_sent[notification.key] = notification.created
            self._count()
            self.last = result
            self._hass.bus.async_fire(
                EVENT_NOTIFICATION_SENT,
                {
                    "message": notification.message,
                    "priority": notification.priority.value,
                    "entity_id": notification.entity_id,
                    "channels": [c.value for c in result.delivered],
                },
            )
            async_dispatcher_send(
                self._hass, f"{SIGNAL_NOTIFICATION_SENT}_{self._entry_id}"
            )
        return result

    def _count(self) -> None:
        today = dt_util.now().date()
        if today != self._today:
            self._today = today
            self.sent_today = 0
        self.sent_today += 1

    def reset_daily_count_if_needed(self) -> None:
        """Reset the daily counter after midnight."""
        if dt_util.now().date() != self._today:
            self._today = dt_util.now().date()
            self.sent_today = 0
