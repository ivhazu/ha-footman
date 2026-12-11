"""Data models for Footman."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from homeassistant.util import dt as dt_util

from .const import Channel, Priority


@dataclass(slots=True)
class Notification:
    """A message ready to be delivered."""

    message: str
    priority: Priority = Priority.NORMAL
    title: str | None = None
    entity_id: str | None = None
    # Identifies the kind of event, used for the per-event cooldown.
    key: str | None = None
    # None means "every enabled channel".
    channels: set[Channel] | None = None
    created: datetime = field(default_factory=dt_util.utcnow)


@dataclass(slots=True)
class DeliveryResult:
    """What happened to a notification."""

    notification: Notification
    delivered: list[Channel] = field(default_factory=list)
    skipped: dict[Channel, str] = field(default_factory=dict)
