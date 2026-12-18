"""Config and options flow for Footman."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers import selector
import voluptuous as vol

from .const import (
    CONF_ALEXA_DND_END,
    CONF_ALEXA_DND_START,
    CONF_ALEXA_TARGETS,
    CONF_BATTERY_THRESHOLD,
    CONF_COOLDOWN_MINUTES,
    CONF_CRITICAL_LABEL,
    CONF_LABEL,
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
    DEFAULT_CRITICAL_LABEL,
    DEFAULT_LABEL,
    DEFAULT_LANGUAGE,
    DEFAULT_OPEN_MINUTES,
    DEFAULT_UNAVAILABLE_MINUTES,
    DOMAIN,
    SUPPORTED_LANGUAGES,
)


def _minutes(maximum: int) -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=1,
            max=maximum,
            step=1,
            unit_of_measurement="min",
            mode=selector.NumberSelectorMode.BOX,
        )
    )


def _channels_schema(values: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_LANGUAGE, default=values.get(CONF_LANGUAGE, DEFAULT_LANGUAGE)
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=SUPPORTED_LANGUAGES, translation_key="language"
                )
            ),
            vol.Optional(
                CONF_TELEGRAM_TARGETS,
                description={"suggested_value": values.get(CONF_TELEGRAM_TARGETS, [])},
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="notify", multiple=True)
            ),
            vol.Optional(
                CONF_ALEXA_TARGETS,
                description={"suggested_value": values.get(CONF_ALEXA_TARGETS, [])},
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="media_player", multiple=True)
            ),
            vol.Required(
                CONF_ALEXA_DND_START,
                default=values.get(CONF_ALEXA_DND_START, DEFAULT_ALEXA_DND_START),
            ): selector.TimeSelector(),
            vol.Required(
                CONF_ALEXA_DND_END,
                default=values.get(CONF_ALEXA_DND_END, DEFAULT_ALEXA_DND_END),
            ): selector.TimeSelector(),
        }
    )


def _rules_schema(values: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_LABEL, default=values.get(CONF_LABEL, DEFAULT_LABEL)
            ): selector.TextSelector(),
            vol.Required(
                CONF_CRITICAL_LABEL,
                default=values.get(CONF_CRITICAL_LABEL, DEFAULT_CRITICAL_LABEL),
            ): selector.TextSelector(),
            vol.Required(
                CONF_OPEN_MINUTES,
                default=values.get(CONF_OPEN_MINUTES, DEFAULT_OPEN_MINUTES),
            ): _minutes(240),
            vol.Required(
                CONF_BATTERY_THRESHOLD,
                default=values.get(CONF_BATTERY_THRESHOLD, DEFAULT_BATTERY_THRESHOLD),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1,
                    max=99,
                    step=1,
                    unit_of_measurement="%",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_NOTIFY_APPLIANCE_START,
                default=values.get(CONF_NOTIFY_APPLIANCE_START, False),
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_NOTIFY_UNAVAILABLE,
                default=values.get(CONF_NOTIFY_UNAVAILABLE, True),
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_UNAVAILABLE_MINUTES,
                default=values.get(
                    CONF_UNAVAILABLE_MINUTES, DEFAULT_UNAVAILABLE_MINUTES
                ),
            ): _minutes(1440),
            vol.Required(
                CONF_COOLDOWN_MINUTES,
                default=values.get(CONF_COOLDOWN_MINUTES, DEFAULT_COOLDOWN_MINUTES),
            ): _minutes(1440),
        }
    )


def _with_targets(data: dict[str, Any]) -> dict[str, Any]:
    """A cleared entity picker is left out of the form data: store it as empty."""
    return {CONF_TELEGRAM_TARGETS: [], CONF_ALEXA_TARGETS: [], **data}


def _as_ints(data: dict[str, Any]) -> dict[str, Any]:
    """Number selectors return floats; store whole numbers."""
    return {
        key: int(value) if isinstance(value, float) else value
        for key, value in data.items()
    }


class FootmanConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up Footman."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow."""
        self._data: dict[str, Any] = {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Channels and language."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            self._data.update(_with_targets(user_input))
            return await self.async_step_rules()
        return self.async_show_form(step_id="user", data_schema=_channels_schema({}))

    async def async_step_rules(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Labels and preset settings."""
        if user_input is not None:
            self._data.update(_as_ints(user_input))
            return self.async_create_entry(title="Footman", data=self._data)
        return self.async_show_form(step_id="rules", data_schema=_rules_schema({}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> FootmanOptionsFlow:
        """Return the options flow."""
        return FootmanOptionsFlow()


class FootmanOptionsFlow(OptionsFlow):
    """Change Footman settings."""

    def __init__(self) -> None:
        """Initialize the flow."""
        self._data: dict[str, Any] = {}

    @property
    def _current(self) -> dict[str, Any]:
        return {**self.config_entry.data, **self.config_entry.options}

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Channels and language."""
        if user_input is not None:
            self._data.update(_with_targets(user_input))
            return await self.async_step_rules()
        return self.async_show_form(
            step_id="init", data_schema=_channels_schema(self._current)
        )

    async def async_step_rules(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Labels and preset settings."""
        if user_input is not None:
            self._data.update(_as_ints(user_input))
            return self.async_create_entry(data=self._data)
        return self.async_show_form(
            step_id="rules", data_schema=_rules_schema(self._current)
        )
