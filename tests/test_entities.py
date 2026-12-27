"""Tests for Option B sensor structure, devices, and Sankey attributes."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from custom_components.github_stats.api import (
    AccountProfile,
    AccountTotals,
    ActionsHealth,
    CapabilitiesStatus,
    GitHubStatsData,
    ReleaseDownloadSummary,
    RepositoryStats,
    TrafficSummary,
)
from custom_components.github_stats.const import CONF_USERNAME, DOMAIN
from custom_components.github_stats.coordinator import GitHubStatsCoordinator
from custom_components.github_stats.sensor import (
    ACCOUNT_SENSOR_DESCRIPTIONS,
    REPO_SENSOR_DESCRIPTIONS,
    GitHubAccountSensor,
    GitHubRepoSensor,
    async_setup_entry,
)


def _sample_data() -> GitHubStatsData:
    repo = RepositoryStats(
        name="simple-clock",
        full_name="Lean724/simple-clock",
        description="Clock card",
        url="https://github.com/Lean724/simple-clock",
        is_private=False,
        is_fork=False,
        is_archived=False,
        created_at="2025-01-01T00:00:00Z",
        pushed_at="2026-12-01T00:00:00Z",
        updated_at="2026-12-01T00:00:00Z",
        disk_usage_kb=500,
        default_branch="main",
        total_commits=88,
        last_commit_at="2026-12-01T00:00:00Z",
        stars=15,
        forks=3,
        watchers=4,
        prs_open=1,
        prs_merged=5,
        prs_closed=2,
        issues_open=2,
        issues_closed=6,
        discussions_enabled=True,
        discussions_total=3,
        discussions_open=1,
        discussions_closed=2,
        discussions_answered=1,
        discussions_unanswered=2,
        releases_count=2,
        total_assets_count=2,
        total_downloads=250,
        latest_release_tag="v1.1.0",
        primary_language="TypeScript",
        releases_downloads=[
            ReleaseDownloadSummary(tag="v1.1.0", name="v1.1.0", downloads=180),
            ReleaseDownloadSummary(tag="v1.0.0", name="v1.0.0", downloads=70),
        ],
        actions=ActionsHealth(
            total_runs_count=15,
            recent_sample_count=10,
            success_count=9,
            failure_count=1,
            success_rate=90.0,
            last_run_status="success",
        ),
        traffic=TrafficSummary(
            available=True,
            views_14d=420,
            unique_visitors_14d=150,
            clones_14d=35,
            unique_cloners_14d=18,
        ),
    )
    return GitHubStatsData(
        username="Lean724",
        captured_at="2026-12-26T21:00:00+00:00",
        profile=AccountProfile(login="Lean724", followers=30, url="https://github.com/Lean724"),
        capabilities=CapabilitiesStatus(
            authenticated=True,
            graphql_available=True,
            actions_available=True,
            traffic_available=True,
            rate_limit_remaining=4900,
            rate_limit_limit=5000,
        ),
        repositories=[repo],
        totals=AccountTotals(
            total_repos=1,
            total_downloads=250,
            total_stars=15,
            total_forks=3,
            total_commits=88,
            open_prs=1,
            merged_prs=5,
            closed_prs=2,
            total_prs=8,
            open_issues=2,
            closed_issues=6,
            total_issues=8,
            total_releases=2,
        ),
    )


@pytest.mark.asyncio
async def test_option_b_entities_and_sankey_attributes():
    entry = MagicMock()
    entry.entry_id = "entry_1"
    entry.data = {CONF_USERNAME: "Lean724"}
    entry.options = {}
    entry.async_on_unload = MagicMock()

    hass = MagicMock()
    coordinator = GitHubStatsCoordinator(hass, entry)
    coordinator.data = _sample_data()
    hass.data = {DOMAIN: {"entry_1": coordinator}}

    added = []
    await async_setup_entry(hass, entry, added.extend)

    account_entities = [e for e in added if isinstance(e, GitHubAccountSensor)]
    repo_entities = [e for e in added if isinstance(e, GitHubRepoSensor)]

    assert len(account_entities) == len(ACCOUNT_SENSOR_DESCRIPTIONS)
    assert len(repo_entities) == len(REPO_SENSOR_DESCRIPTIONS)

    # Check disabled-by-default secondary sensors (Option B)
    disabled_keys = {
        e.entity_description.key
        for e in repo_entities
        if e.entity_description.entity_registry_enabled_default is False
    }
    assert "total_prs" in disabled_keys
    assert "merged_prs" in disabled_keys
    assert "closed_prs" in disabled_keys
    assert "total_issues" in disabled_keys
    assert "unique_visitors_14d" in disabled_keys

    # Check via_device links repo device to account device
    account_overview = next(e for e in account_entities if e.entity_description.key == "overview")
    repo_overview = next(e for e in repo_entities if e.entity_description.key == "overview")
    assert repo_overview._attr_device_info["via_device"] == next(
        iter(account_overview._attr_device_info["identifiers"])
    )

    # Verify Sankey-ready attributes
    assert account_overview.native_value == 250
    acc_attrs = account_overview.extra_state_attributes
    assert acc_attrs["username"] == "Lean724"
    assert acc_attrs["repositories_downloads"][0]["name"] == "simple-clock"

    assert repo_overview.native_value == 250
    repo_attrs = repo_overview.extra_state_attributes
    assert repo_attrs["username"] == "Lean724"
    assert repo_attrs["repository"] == "simple-clock"
    assert repo_attrs["prs_total"] == 8
    assert repo_attrs["releases_downloads"] == [
        {"tag": "v1.1.0", "name": "v1.1.0", "downloads": 180},
        {"tag": "v1.0.0", "name": "v1.0.0", "downloads": 70},
    ]
