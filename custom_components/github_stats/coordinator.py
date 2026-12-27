"""DataUpdateCoordinator for GitHub Stats."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import GitHubApiError, GitHubAuthError, GitHubStatsClient, GitHubStatsData
from .const import (
    CONF_EXCLUDE_ARCHIVED,
    CONF_EXCLUDE_FORKS,
    CONF_INCLUDE_ACTIONS,
    CONF_INCLUDE_PRIVATE,
    CONF_INCLUDE_TRAFFIC,
    CONF_REPOSITORIES,
    CONF_SCAN_INTERVAL,
    CONF_TOKEN,
    CONF_USERNAME,
    DEFAULT_EXCLUDE_ARCHIVED,
    DEFAULT_EXCLUDE_FORKS,
    DEFAULT_INCLUDE_ACTIONS,
    DEFAULT_INCLUDE_PRIVATE,
    DEFAULT_INCLUDE_TRAFFIC,
    DEFAULT_SCAN_INTERVAL_HOURS,
    DOMAIN,
    get_effective_option,
    parse_repositories_filter,
)

_LOGGER = logging.getLogger(__name__)


def account_device_identifier(username: str) -> tuple[str, str]:
    """Return the device registry identifier for a GitHub account."""
    return (DOMAIN, f"account_{username.lower()}")


def repo_device_identifier(username: str, repo_name: str) -> tuple[str, str]:
    """Return the device registry identifier for a GitHub repository."""
    return (DOMAIN, f"repo_{username.lower()}_{repo_name.lower()}")


class GitHubStatsCoordinator(DataUpdateCoordinator[GitHubStatsData]):
    """Coordinate fetching analytics from GitHub."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        self.username: str = entry.data[CONF_USERNAME]
        scan_hours = int(
            get_effective_option(
                entry.data, entry.options, CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_HOURS
            )
            or DEFAULT_SCAN_INTERVAL_HOURS
        )
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{self.username}",
            update_interval=timedelta(hours=scan_hours),
        )
        self._known_repo_identifiers: set[tuple[str, str]] = set()

    @property
    def token(self) -> str | None:
        raw = get_effective_option(self.entry.data, self.entry.options, CONF_TOKEN, "")
        return str(raw).strip() or None if raw else None

    @property
    def include_private(self) -> bool:
        return bool(
            get_effective_option(
                self.entry.data,
                self.entry.options,
                CONF_INCLUDE_PRIVATE,
                DEFAULT_INCLUDE_PRIVATE,
            )
        )

    @property
    def include_actions(self) -> bool:
        return bool(
            get_effective_option(
                self.entry.data,
                self.entry.options,
                CONF_INCLUDE_ACTIONS,
                DEFAULT_INCLUDE_ACTIONS,
            )
        )

    @property
    def include_traffic(self) -> bool:
        return bool(
            get_effective_option(
                self.entry.data,
                self.entry.options,
                CONF_INCLUDE_TRAFFIC,
                DEFAULT_INCLUDE_TRAFFIC,
            )
        )

    @property
    def exclude_forks(self) -> bool:
        return bool(
            get_effective_option(
                self.entry.data,
                self.entry.options,
                CONF_EXCLUDE_FORKS,
                DEFAULT_EXCLUDE_FORKS,
            )
        )

    @property
    def exclude_archived(self) -> bool:
        return bool(
            get_effective_option(
                self.entry.data,
                self.entry.options,
                CONF_EXCLUDE_ARCHIVED,
                DEFAULT_EXCLUDE_ARCHIVED,
            )
        )

    @property
    def repositories_filter(self) -> list[str]:
        raw = get_effective_option(
            self.entry.data, self.entry.options, CONF_REPOSITORIES, ""
        )
        return parse_repositories_filter(raw)

    async def _async_update_data(self) -> GitHubStatsData:
        """Fetch latest statistics from GitHub."""
        session = async_get_clientsession(self.hass)
        client = GitHubStatsClient(session, token=self.token)

        try:
            data = await client.async_collect(
                self.username,
                include_private=self.include_private,
                include_actions=self.include_actions,
                include_traffic=self.include_traffic,
                exclude_forks=self.exclude_forks,
                exclude_archived=self.exclude_archived,
                repositories_filter=self.repositories_filter,
            )
        except GitHubAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except GitHubApiError as err:
            raise UpdateFailed(str(err)) from err

        self._cleanup_stale_repo_devices(data)
        return data

    def _cleanup_stale_repo_devices(self, data: GitHubStatsData) -> None:
        """Remove repository devices that are no longer tracked."""
        active_identifiers = {
            repo_device_identifier(data.username, repo.name)
            for repo in data.repositories
        }
        account_id = account_device_identifier(data.username)

        try:
            device_reg = dr.async_get(self.hass)
            entries_for_config = dr.async_entries_for_config_entry(
                device_reg, self.entry.entry_id
            )
            for device in entries_for_config:
                if account_id in device.identifiers:
                    continue
                if not (device.identifiers & active_identifiers):
                    _LOGGER.debug(
                        "Removing stale GitHub repo device %s (%s)",
                        device.name,
                        device.id,
                    )
                    device_reg.async_remove_device(device.id)
        except Exception as err:  # pragma: no cover - defensive guard for HA registry APIs
            _LOGGER.debug("Skipping stale device cleanup: %s", err)

        self._known_repo_identifiers = active_identifiers

    def get_repo(self, repo_name: str) -> Any | None:
        """Return repository stats by name from current coordinator data."""
        if not self.data:
            return None
        target = repo_name.lower()
        for repo in self.data.repositories:
            if repo.name.lower() == target:
                return repo
        return None
