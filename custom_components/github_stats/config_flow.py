"""Config flow and options flow for GitHub Stats."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import (
    GitHubApiError,
    GitHubAuthError,
    GitHubRateLimitError,
    GitHubStatsClient,
    GitHubUserNotFoundError,
)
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
    MAX_SCAN_INTERVAL_HOURS,
    MIN_SCAN_INTERVAL_HOURS,
    get_effective_option,
    normalize_github_username,
    parse_repositories_filter,
)

_LOGGER = logging.getLogger(__name__)


def _build_scan_interval_selector() -> NumberSelector:
    return NumberSelector(
        NumberSelectorConfig(
            min=MIN_SCAN_INTERVAL_HOURS,
            max=MAX_SCAN_INTERVAL_HOURS,
            step=1,
            mode=NumberSelectorMode.BOX,
            unit_of_measurement="h",
        )
    )


class GitHubStatsConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for GitHub Stats."""

    VERSION = 1

    def __init__(self) -> None:
        self._reauth_entry: config_entries.ConfigEntry | None = None

    async def _async_validate_credentials(
        self,
        raw_username: str,
        token: str | None,
    ) -> tuple[str | None, str | None]:
        """Validate username format and verify API connectivity.

        Returns ``(canonical_username, error_key)``.
        """
        try:
            username = normalize_github_username(raw_username)
        except ValueError:
            return None, "invalid_username"

        session = async_get_clientsession(self.hass)
        client = GitHubStatsClient(session, token=token)
        try:
            profile = await client.async_validate_user(username)
            return profile.login, None
        except GitHubAuthError:
            return None, "invalid_auth"
        except GitHubUserNotFoundError:
            return None, "user_not_found"
        except GitHubRateLimitError:
            return None, "rate_limit"
        except GitHubApiError as err:
            _LOGGER.warning("GitHub API error during validation: %s", err)
            return None, "cannot_connect"

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial configuration step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            raw_username = user_input.get(CONF_USERNAME, "")
            token = (user_input.get(CONF_TOKEN) or "").strip()

            canonical_username, error_key = await self._async_validate_credentials(
                raw_username, token or None
            )
            if error_key:
                errors["base"] = error_key
            elif canonical_username:
                await self.async_set_unique_id(canonical_username.lower())
                self._abort_if_unique_id_configured()

                data = {
                    CONF_USERNAME: canonical_username,
                    CONF_TOKEN: token,
                    CONF_INCLUDE_PRIVATE: bool(
                        user_input.get(CONF_INCLUDE_PRIVATE, DEFAULT_INCLUDE_PRIVATE)
                    ),
                    CONF_INCLUDE_ACTIONS: bool(
                        user_input.get(CONF_INCLUDE_ACTIONS, DEFAULT_INCLUDE_ACTIONS)
                    ),
                    CONF_INCLUDE_TRAFFIC: bool(
                        user_input.get(CONF_INCLUDE_TRAFFIC, DEFAULT_INCLUDE_TRAFFIC)
                    ),
                    CONF_SCAN_INTERVAL: int(
                        user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_HOURS)
                    ),
                }
                return self.async_create_entry(
                    title=f"GitHub: {canonical_username}",
                    data=data,
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_USERNAME): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.TEXT)
                ),
                vol.Optional(CONF_TOKEN): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
                vol.Optional(
                    CONF_INCLUDE_PRIVATE, default=DEFAULT_INCLUDE_PRIVATE
                ): BooleanSelector(),
                vol.Optional(
                    CONF_INCLUDE_ACTIONS, default=DEFAULT_INCLUDE_ACTIONS
                ): BooleanSelector(),
                vol.Optional(
                    CONF_INCLUDE_TRAFFIC, default=DEFAULT_INCLUDE_TRAFFIC
                ): BooleanSelector(),
                vol.Optional(
                    CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL_HOURS
                ): _build_scan_interval_selector(),
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> FlowResult:
        """Handle re-authentication when the GitHub token expires or is revoked."""
        self._reauth_entry = self.hass.config_entries.async_get_entry(
            self.context["entry_id"]
        )
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Confirm updated GitHub API token."""
        errors: dict[str, str] = {}
        entry = self._reauth_entry
        username = entry.data[CONF_USERNAME] if entry else ""

        if user_input is not None and entry is not None:
            token = (user_input.get(CONF_TOKEN) or "").strip()
            _, error_key = await self._async_validate_credentials(
                username, token or None
            )
            if error_key:
                errors["base"] = error_key
            else:
                new_data = dict(entry.data)
                new_data[CONF_TOKEN] = token
                self.hass.config_entries.async_update_entry(entry, data=new_data)
                await self.hass.config_entries.async_reload(entry.entry_id)
                return self.async_abort(reason="reauth_successful")

        schema = vol.Schema(
            {
                vol.Optional(CONF_TOKEN): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
            }
        )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=schema,
            errors=errors,
            description_placeholders={"username": username},
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> GitHubStatsOptionsFlow:
        """Create the options flow handler."""
        return GitHubStatsOptionsFlow(config_entry)


class GitHubStatsOptionsFlow(config_entries.OptionsFlow):
    """Handle options flow safely across Home Assistant 2024.1 - 2026+."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        if not hasattr(config_entries.OptionsFlow, "config_entry"):
            self.config_entry = config_entry
        self._entry = config_entry

    @property
    def _current_entry(self) -> config_entries.ConfigEntry:
        return getattr(self, "config_entry", self._entry)

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage GitHub Stats options."""
        entry = self._current_entry

        if user_input is not None:
            raw_repos = user_input.get(CONF_REPOSITORIES)
            normalized_repos = ", ".join(parse_repositories_filter(raw_repos))

            options = {
                CONF_SCAN_INTERVAL: int(
                    user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_HOURS)
                ),
                CONF_INCLUDE_PRIVATE: bool(
                    user_input.get(CONF_INCLUDE_PRIVATE, DEFAULT_INCLUDE_PRIVATE)
                ),
                CONF_INCLUDE_ACTIONS: bool(
                    user_input.get(CONF_INCLUDE_ACTIONS, DEFAULT_INCLUDE_ACTIONS)
                ),
                CONF_INCLUDE_TRAFFIC: bool(
                    user_input.get(CONF_INCLUDE_TRAFFIC, DEFAULT_INCLUDE_TRAFFIC)
                ),
                CONF_EXCLUDE_FORKS: bool(
                    user_input.get(CONF_EXCLUDE_FORKS, DEFAULT_EXCLUDE_FORKS)
                ),
                CONF_EXCLUDE_ARCHIVED: bool(
                    user_input.get(CONF_EXCLUDE_ARCHIVED, DEFAULT_EXCLUDE_ARCHIVED)
                ),
                CONF_REPOSITORIES: normalized_repos,
            }
            return self.async_create_entry(title="", data=options)

        current_interval = int(
            get_effective_option(
                entry.data, entry.options, CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_HOURS
            )
            or DEFAULT_SCAN_INTERVAL_HOURS
        )
        current_private = bool(
            get_effective_option(
                entry.data, entry.options, CONF_INCLUDE_PRIVATE, DEFAULT_INCLUDE_PRIVATE
            )
        )
        current_actions = bool(
            get_effective_option(
                entry.data, entry.options, CONF_INCLUDE_ACTIONS, DEFAULT_INCLUDE_ACTIONS
            )
        )
        current_traffic = bool(
            get_effective_option(
                entry.data, entry.options, CONF_INCLUDE_TRAFFIC, DEFAULT_INCLUDE_TRAFFIC
            )
        )
        current_exclude_forks = bool(
            get_effective_option(
                entry.data, entry.options, CONF_EXCLUDE_FORKS, DEFAULT_EXCLUDE_FORKS
            )
        )
        current_exclude_archived = bool(
            get_effective_option(
                entry.data, entry.options, CONF_EXCLUDE_ARCHIVED, DEFAULT_EXCLUDE_ARCHIVED
            )
        )
        current_repos = str(
            get_effective_option(entry.data, entry.options, CONF_REPOSITORIES, "") or ""
        )

        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_SCAN_INTERVAL,
                    description={"suggested_value": current_interval},
                ): _build_scan_interval_selector(),
                vol.Optional(
                    CONF_INCLUDE_PRIVATE,
                    description={"suggested_value": current_private},
                ): BooleanSelector(),
                vol.Optional(
                    CONF_INCLUDE_ACTIONS,
                    description={"suggested_value": current_actions},
                ): BooleanSelector(),
                vol.Optional(
                    CONF_INCLUDE_TRAFFIC,
                    description={"suggested_value": current_traffic},
                ): BooleanSelector(),
                vol.Optional(
                    CONF_EXCLUDE_FORKS,
                    description={"suggested_value": current_exclude_forks},
                ): BooleanSelector(),
                vol.Optional(
                    CONF_EXCLUDE_ARCHIVED,
                    description={"suggested_value": current_exclude_archived},
                ): BooleanSelector(),
                vol.Optional(
                    CONF_REPOSITORIES,
                    description={"suggested_value": current_repos},
                ): TextSelector(TextSelectorConfig(type=TextSelectorType.TEXT)),
            }
        )

        return self.async_show_form(step_id="init", data_schema=schema)
