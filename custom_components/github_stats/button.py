"""Button platform for GitHub Stats."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import GitHubStatsCoordinator, account_device_identifier


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up GitHub Stats button entities."""
    coordinator: GitHubStatsCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([GitHubStatsRefreshButton(coordinator)])


class GitHubStatsRefreshButton(
    CoordinatorEntity[GitHubStatsCoordinator], ButtonEntity
):
    """Button to trigger an immediate refresh of GitHub statistics."""

    _attr_has_entity_name = True
    _attr_translation_key = "refresh"
    _attr_icon = "mdi:refresh"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: GitHubStatsCoordinator) -> None:
        super().__init__(coordinator)
        username = coordinator.username
        self._attr_unique_id = f"{username.lower()}_account_refresh"
        self._attr_device_info = DeviceInfo(
            identifiers={account_device_identifier(username)},
            name=f"GitHub: {username}",
            manufacturer="GitHub",
            model="Account",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=f"https://github.com/{username}",
        )

    async def async_press(self) -> None:
        """Handle button press."""
        await self.coordinator.async_request_refresh()
