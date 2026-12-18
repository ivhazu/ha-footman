"""Constants for Footman."""

from __future__ import annotations

from enum import StrEnum
from typing import Final

DOMAIN: Final = "footman"

# Config entry keys
CONF_LANGUAGE: Final = "language"
CONF_LABEL: Final = "label"
CONF_CRITICAL_LABEL: Final = "critical_label"
CONF_TELEGRAM_TARGETS: Final = "telegram_targets"
CONF_ALEXA_TARGETS: Final = "alexa_targets"
CONF_ALEXA_DND_ENABLED: Final = "alexa_dnd_enabled"
CONF_ALEXA_DND_START: Final = "alexa_dnd_start"
CONF_ALEXA_DND_END: Final = "alexa_dnd_end"
CONF_OPEN_MINUTES: Final = "open_minutes"
CONF_BATTERY_THRESHOLD: Final = "battery_threshold"
CONF_UNAVAILABLE_MINUTES: Final = "unavailable_minutes"
CONF_NOTIFY_UNAVAILABLE: Final = "notify_unavailable"
CONF_COOLDOWN_MINUTES: Final = "cooldown_minutes"
CONF_NOTIFY_APPLIANCE_START: Final = "notify_appliance_start"

DEFAULT_LANGUAGE: Final = "it"
DEFAULT_LABEL: Final = "footman"
DEFAULT_CRITICAL_LABEL: Final = "footman_critico"
DEFAULT_ALEXA_DND_START: Final = "22:30:00"
DEFAULT_ALEXA_DND_END: Final = "07:30:00"
DEFAULT_OPEN_MINUTES: Final = 10
DEFAULT_BATTERY_THRESHOLD: Final = 15
DEFAULT_UNAVAILABLE_MINUTES: Final = 10
DEFAULT_COOLDOWN_MINUTES: Final = 5

SUPPORTED_LANGUAGES: Final = ["it", "en"]

# Battery must rise this many points above the threshold before a new alert.
BATTERY_HYSTERESIS: Final = 5

SIGNAL_NOTIFICATION_SENT: Final = f"{DOMAIN}_notification_sent"
EVENT_NOTIFICATION_SENT: Final = f"{DOMAIN}_notification_sent"

SERVICE_SEND: Final = "send"
SERVICE_TEST: Final = "test"

ATTR_MESSAGE: Final = "message"
ATTR_TITLE: Final = "title"
ATTR_PRIORITY: Final = "priority"
ATTR_CHANNELS: Final = "channels"


class Priority(StrEnum):
    """Notification priority."""

    CRITICAL = "critical"
    NORMAL = "normal"


class Channel(StrEnum):
    """Delivery channels."""

    TELEGRAM = "telegram"
    ALEXA = "alexa"


# binary_sensor device classes, grouped by the preset they get.
OPENING_CLASSES: Final = frozenset({"door", "window", "garage_door", "opening"})
HAZARD_CLASSES: Final = frozenset(
    {"moisture", "smoke", "gas", "carbon_monoxide", "safety", "tamper", "heat"}
)
RUNNING_CLASSES: Final = frozenset({"running"})
MOTION_CLASSES: Final = frozenset({"motion", "occupancy", "presence", "vibration"})
# An appliance must stay off this long before its cycle counts as finished
# (some integrations flip running on/off/on within a second at start).
RUNNING_DEBOUNCE_SECONDS: Final = 60
# Wait after an appliance starts, so the glitch at start passes and the
# program, temperature and end time are already reported by the device.
RUNNING_START_DELAY_SECONDS: Final = 30
# A connection must stay down this long before it is reported (avoids flapping).
CONNECTIVITY_GRACE_MINUTES: Final = 2
TOGGLE_DOMAINS: Final = frozenset({"switch", "light", "fan", "input_boolean", "siren"})

UNAVAILABLE_STATES: Final = frozenset({"unavailable", "unknown"})
