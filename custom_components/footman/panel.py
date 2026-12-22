"""The Footman page in the sidebar."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN

PANEL_URL_PATH = DOMAIN
STATIC_URL = f"/{DOMAIN}_static"
FRONTEND_DIR = Path(__file__).parent / "frontend"
PANEL_FILE = "footman-panel.js"
_STATIC_REGISTERED = f"{DOMAIN}_static_registered"


def _version() -> str:
    """Cache-busting token: changes whenever the file changes."""
    return str(int((FRONTEND_DIR / PANEL_FILE).stat().st_mtime))


async def async_register_panel(hass: HomeAssistant) -> None:
    """Add the panel to the sidebar (admins only)."""
    if "frontend" not in hass.config.components or "http" not in hass.config.components:
        return
    # Imported here: the frontend is not loaded in every environment.
    from homeassistant.components import panel_custom  # noqa: PLC0415

    if not hass.data.get(_STATIC_REGISTERED):
        await hass.http.async_register_static_paths(
            [StaticPathConfig(STATIC_URL, str(FRONTEND_DIR), cache_headers=False)]
        )
        hass.data[_STATIC_REGISTERED] = True

    version = await hass.async_add_executor_job(_version)
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL_PATH,
        webcomponent_name="footman-panel",
        sidebar_title="Footman",
        sidebar_icon="mdi:bell-ring-outline",
        module_url=f"{STATIC_URL}/{PANEL_FILE}?v={version}",
        require_admin=True,
    )


@callback
def async_remove_panel(hass: HomeAssistant) -> None:
    """Take the panel out of the sidebar."""
    if "frontend" not in hass.config.components:
        return
    from homeassistant.components import frontend  # noqa: PLC0415

    frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
