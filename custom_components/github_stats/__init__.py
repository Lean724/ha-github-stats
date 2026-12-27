"""The GitHub Stats integration."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import voluptuous as vol

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall

from .const import (
    ATTR_ENTRY_ID,
    CARD_STATIC_PATH,
    CARD_URL,
    DOMAIN,
    SERVICE_REFRESH,
    VERSION,
)
from .coordinator import GitHubStatsCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BUTTON]

SERVICE_REFRESH_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_ENTRY_ID): str,
    }
)

_FRONTEND_REGISTERED_KEY = f"{DOMAIN}_frontend_registered"


async def _async_register_frontend(hass: HomeAssistant) -> None:
    """Register the bundled GitHub Sankey Lovelace card once."""
    if hass.data.get(_FRONTEND_REGISTERED_KEY):
        return

    card_path = Path(__file__).parent / CARD_STATIC_PATH
    if not card_path.is_file():
        _LOGGER.debug("Bundled card not found at %s; skipping registration", card_path)
        return

    try:
        from homeassistant.components.http import StaticPathConfig

        await hass.http.async_register_static_paths(
            [StaticPathConfig(CARD_URL, str(card_path), cache_headers=False)]
        )
    except (ImportError, AttributeError):
        hass.http.register_static_path(CARD_URL, str(card_path), cache_headers=False)

    add_extra_js_url(hass, f"{CARD_URL}?v={VERSION}")
    hass.data[_FRONTEND_REGISTERED_KEY] = True
    _LOGGER.debug("Registered GitHub Sankey card at %s", CARD_URL)


def _async_register_services(hass: HomeAssistant) -> None:
    """Register integration services once."""
    if hass.services.has_service(DOMAIN, SERVICE_REFRESH):
        return

    async def _handle_refresh(call: ServiceCall) -> None:
        entry_id: str | None = call.data.get(ATTR_ENTRY_ID)
        entries_data: dict[str, Any] = hass.data.get(DOMAIN, {})
        if entry_id:
            coordinator = entries_data.get(entry_id)
            if isinstance(coordinator, GitHubStatsCoordinator):
                await coordinator.async_request_refresh()
            return
        for coordinator in entries_data.values():
            if isinstance(coordinator, GitHubStatsCoordinator):
                await coordinator.async_request_refresh()

    hass.services.async_register(
        DOMAIN,
        SERVICE_REFRESH,
        _handle_refresh,
        schema=SERVICE_REFRESH_SCHEMA,
    )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up GitHub Stats from a config entry."""
    await _async_register_frontend(hass)

    coordinator = GitHubStatsCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    _async_register_services(hass)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a GitHub Stats config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
        if not hass.data.get(DOMAIN) and hass.services.has_service(
            DOMAIN, SERVICE_REFRESH
        ):
            hass.services.async_remove(DOMAIN, SERVICE_REFRESH)
    return unload_ok


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload a config entry when options change."""
    await hass.config_entries.async_reload(entry.entry_id)
