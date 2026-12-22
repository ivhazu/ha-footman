"""Persistent storage of rules and exclusions."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .rules import Rule

STORAGE_VERSION = 1
STORAGE_KEY = f"{DOMAIN}.rules"
SAVE_DELAY = 2


@dataclass
class Exclusions:
    """What the user never wants to see in the panel."""

    devices: set[str] = field(default_factory=set)
    entities: set[str] = field(default_factory=set)
    integrations: set[str] = field(default_factory=set)

    def as_dict(self) -> dict[str, list[str]]:
        """Serialisable form."""
        return {
            "devices": sorted(self.devices),
            "entities": sorted(self.entities),
            "integrations": sorted(self.integrations),
        }

    def target(self, kind: str) -> set[str]:
        """The set for 'device', 'entity' or 'integration'."""
        return {
            "device": self.devices,
            "entity": self.entities,
            "integration": self.integrations,
        }[kind]


class FootmanStore:
    """Rules by entity id and exclusions, saved in .storage."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize."""
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.rules: dict[str, Rule] = {}
        self.exclusions = Exclusions()
        # True once the labels of v0.1 have been imported (or there were none).
        self.labels_imported = False
        self.loaded_from_disk = False

    async def async_load(self) -> None:
        """Read the stored data."""
        data = await self._store.async_load()
        if data is None:
            return
        self.loaded_from_disk = True
        self.rules = {
            item["entity_id"]: Rule.from_dict(item) for item in data.get("rules", [])
        }
        excluded = data.get("excluded", {})
        self.exclusions = Exclusions(
            devices=set(excluded.get("devices", [])),
            entities=set(excluded.get("entities", [])),
            integrations=set(excluded.get("integrations", [])),
        )
        self.labels_imported = data.get("labels_imported", False)

    def _data(self) -> dict[str, Any]:
        return {
            "rules": [rule.as_dict() for rule in self.rules.values()],
            "excluded": self.exclusions.as_dict(),
            "labels_imported": self.labels_imported,
        }

    def async_schedule_save(self) -> None:
        """Save soon, batching rapid changes."""
        self._store.async_delay_save(self._data, SAVE_DELAY)

    async def async_save(self) -> None:
        """Save now."""
        await self._store.async_save(self._data())
