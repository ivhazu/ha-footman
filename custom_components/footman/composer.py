"""Turn events into human-readable messages using built-in phrases."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant

from .const import DEFAULT_LANGUAGE, SUPPORTED_LANGUAGES

PHRASES_DIR = Path(__file__).parent / "phrases"


def _load_phrases(language: str) -> dict[str, Any]:
    """Load the phrase file for a language (blocking)."""
    if language not in SUPPORTED_LANGUAGES:
        language = DEFAULT_LANGUAGE
    with (PHRASES_DIR / f"{language}.json").open(encoding="utf-8") as file:
        return json.load(file)


class _SafeDict(dict):
    """Leave unknown placeholders untouched instead of raising."""

    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


class Composer:
    """Build message text from phrase keys."""

    def __init__(self, phrases: dict[str, Any]) -> None:
        """Initialize with already-loaded phrases."""
        self._phrases = phrases

    @classmethod
    async def async_create(cls, hass: HomeAssistant, language: str) -> Composer:
        """Load phrases without blocking the event loop."""
        phrases = await hass.async_add_executor_job(_load_phrases, language)
        return cls(phrases)

    def text(self, key: str, sub_key: str | None = None, **values: Any) -> str:
        """Return the phrase for key (and optional sub-key) filled with values."""
        phrase: Any = self._phrases.get(key, key)
        if isinstance(phrase, dict):
            phrase = phrase.get(sub_key or "default") or phrase.get("default", key)
        return str(phrase).format_map(_SafeDict(values))

    def value_label(self, value: str) -> str:
        """Human label for a raw option value (program codes, oven modes)."""
        labels: dict[str, str] = self._phrases.get("values", {})
        if value in labels:
            return labels[value]
        # Raw identifiers such as "eco_50" become "Eco 50".
        return value.replace("_", " ").strip().capitalize()

    def alarm_state(self, state: str) -> str:
        """Return the localized label of an alarm panel state."""
        states: dict[str, str] = self._phrases.get("alarm_states", {})
        return states.get(state, state)
