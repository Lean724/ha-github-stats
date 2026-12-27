"""Tests for GitHub Stats ConfigFlow and OptionsFlow."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.github_stats.api import AccountProfile, GitHubAuthError
from custom_components.github_stats.config_flow import (
    GitHubStatsConfigFlow,
    GitHubStatsOptionsFlow,
)
from custom_components.github_stats.const import (
    CONF_EXCLUDE_ARCHIVED,
    CONF_EXCLUDE_FORKS,
    CONF_INCLUDE_ACTIONS,
    CONF_INCLUDE_PRIVATE,
    CONF_INCLUDE_TRAFFIC,
    CONF_REPOSITORIES,
    CONF_SCAN_INTERVAL,
    CONF_TOKEN,
    CONF_USERNAME,
    DEFAULT_SCAN_INTERVAL_HOURS,
)


@pytest.mark.asyncio
async def test_config_flow_creates_entry_with_url_username():
    flow = GitHubStatsConfigFlow()
    flow.hass = MagicMock()

    with patch(
        "custom_components.github_stats.config_flow.GitHubStatsClient"
    ) as mock_cls:
        mock_cls.return_value.async_validate_user = AsyncMock(
            return_value=AccountProfile(login="Lean724")
        )
        result = await flow.async_step_user(
            {
                CONF_USERNAME: "https://github.com/Lean724",
                CONF_TOKEN: "ghp_secret",
                CONF_INCLUDE_PRIVATE: True,
                CONF_INCLUDE_ACTIONS: True,
                CONF_INCLUDE_TRAFFIC: True,
                CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL_HOURS,
            }
        )

    assert result["type"] == "create_entry"
    assert result["title"] == "GitHub: Lean724"
    assert result["data"][CONF_USERNAME] == "Lean724"
    assert result["data"][CONF_SCAN_INTERVAL] == 24
    assert flow._unique_id == "lean724"


@pytest.mark.asyncio
async def test_config_flow_invalid_username_and_auth():
    flow = GitHubStatsConfigFlow()
    flow.hass = MagicMock()

    res_invalid = await flow.async_step_user({CONF_USERNAME: "https://gitlab.com/foo"})
    assert res_invalid["type"] == "form"
    assert res_invalid["errors"]["base"] == "invalid_username"

    with patch(
        "custom_components.github_stats.config_flow.GitHubStatsClient"
    ) as mock_cls:
        mock_cls.return_value.async_validate_user = AsyncMock(
            side_effect=GitHubAuthError("bad token")
        )
        res_auth = await flow.async_step_user(
            {CONF_USERNAME: "Lean724", CONF_TOKEN: "bad"}
        )
    assert res_auth["type"] == "form"
    assert res_auth["errors"]["base"] == "invalid_auth"


@pytest.mark.asyncio
async def test_options_flow_handles_readonly_config_entry_and_clearing():
    entry = MagicMock()
    entry.data = {
        CONF_USERNAME: "Lean724",
        CONF_SCAN_INTERVAL: 24,
        CONF_INCLUDE_PRIVATE: False,
        CONF_INCLUDE_ACTIONS: True,
        CONF_INCLUDE_TRAFFIC: True,
    }
    entry.options = {CONF_REPOSITORIES: "repo-a, repo-b"}

    options_flow = GitHubStatsOptionsFlow(entry)
    options_flow._mock_config_entry = entry

    form = await options_flow.async_step_init(None)
    assert form["type"] == "form"
    assert form["step_id"] == "init"

    saved = await options_flow.async_step_init(
        {
            CONF_SCAN_INTERVAL: 12,
            CONF_INCLUDE_PRIVATE: True,
            CONF_INCLUDE_ACTIONS: False,
            CONF_INCLUDE_TRAFFIC: True,
            CONF_EXCLUDE_FORKS: True,
            CONF_EXCLUDE_ARCHIVED: True,
            CONF_REPOSITORIES: "",
        }
    )
    assert saved["type"] == "create_entry"
    assert saved["data"][CONF_SCAN_INTERVAL] == 12
    assert saved["data"][CONF_REPOSITORIES] == ""
    assert saved["data"][CONF_EXCLUDE_FORKS] is True
