"""Sensor platform for GitHub Stats (Account device + 1 Device per Repository)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, PERCENTAGE
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import GitHubStatsData, RepositoryStats
from .const import DOMAIN, MAX_REPOS_IN_ACCOUNT_ATTR
from .coordinator import (
    GitHubStatsCoordinator,
    account_device_identifier,
    repo_device_identifier,
)


@dataclass(frozen=True, kw_only=True)
class AccountSensorDescription(SensorEntityDescription):
    """Describe an account-level GitHub Stats sensor."""

    value_fn: Callable[[GitHubStatsData], Any]
    attr_fn: Callable[[GitHubStatsData], dict[str, Any]] | None = None


@dataclass(frozen=True, kw_only=True)
class RepoSensorDescription(SensorEntityDescription):
    """Describe a repository-level GitHub Stats sensor."""

    value_fn: Callable[[RepositoryStats], Any]
    attr_fn: Callable[[GitHubStatsData, RepositoryStats], dict[str, Any]] | None = None
    requires_actions: bool = False
    requires_traffic: bool = False


def _account_overview_attrs(data: GitHubStatsData) -> dict[str, Any]:
    repos_summary = [
        {
            "name": repo.name,
            "full_name": repo.full_name,
            "downloads": repo.total_downloads,
            "stars": repo.stars,
            "commits": repo.total_commits,
            "prs_open": repo.prs_open,
            "issues_open": repo.issues_open,
        }
        for repo in data.repositories[:MAX_REPOS_IN_ACCOUNT_ATTR]
    ]
    return {
        "username": data.username,
        "name": data.profile.name,
        "url": data.profile.url,
        "avatar_url": data.profile.avatar_url,
        "captured_at": data.captured_at,
        "total_repos": data.totals.total_repos,
        "total_downloads": data.totals.total_downloads,
        "total_stars": data.totals.total_stars,
        "total_forks": data.totals.total_forks,
        "total_watchers": data.totals.total_watchers,
        "total_commits": data.totals.total_commits,
        "open_prs": data.totals.open_prs,
        "merged_prs": data.totals.merged_prs,
        "closed_prs": data.totals.closed_prs,
        "total_prs": data.totals.total_prs,
        "open_issues": data.totals.open_issues,
        "closed_issues": data.totals.closed_issues,
        "total_issues": data.totals.total_issues,
        "open_discussions": data.totals.open_discussions,
        "total_discussions": data.totals.total_discussions,
        "total_releases": data.totals.total_releases,
        "views_14d": data.totals.views_14d,
        "clones_14d": data.totals.clones_14d,
        "followers": data.profile.followers,
        "following": data.profile.following,
        "authenticated": data.capabilities.authenticated,
        "graphql_available": data.capabilities.graphql_available,
        "traffic_available": data.capabilities.traffic_available,
        "actions_available": data.capabilities.actions_available,
        "rate_limit_remaining": data.capabilities.rate_limit_remaining,
        "rate_limit_limit": data.capabilities.rate_limit_limit,
        "rate_limit_reset_at": data.capabilities.rate_limit_reset_at,
        "warnings": data.capabilities.warnings,
        "repositories_downloads": repos_summary,
    }


def _repo_overview_attrs(data: GitHubStatsData, repo: RepositoryStats) -> dict[str, Any]:
    return {
        "username": data.username,
        "repository": repo.name,
        "full_name": repo.full_name,
        "description": repo.description,
        "url": repo.url,
        "is_private": repo.is_private,
        "is_fork": repo.is_fork,
        "is_archived": repo.is_archived,
        "default_branch": repo.default_branch,
        "primary_language": repo.primary_language,
        "commits": repo.total_commits,
        "last_commit_at": repo.last_commit_at,
        "prs_open": repo.prs_open,
        "prs_merged": repo.prs_merged,
        "prs_closed": repo.prs_closed,
        "prs_total": repo.prs_total,
        "issues_open": repo.issues_open,
        "issues_closed": repo.issues_closed,
        "issues_total": repo.issues_total,
        "discussions_enabled": repo.discussions_enabled,
        "discussions_open": repo.discussions_open,
        "discussions_closed": repo.discussions_closed,
        "discussions_total": repo.discussions_total,
        "discussions_answered": repo.discussions_answered,
        "downloads": repo.total_downloads,
        "releases_count": repo.releases_count,
        "total_assets_count": repo.total_assets_count,
        "latest_release_tag": repo.latest_release_tag,
        "releases_downloads": [r.to_dict() for r in repo.releases_downloads],
        "stars": repo.stars,
        "forks": repo.forks,
        "watchers": repo.watchers,
        "actions_status": repo.actions.last_run_status,
        "actions_success_rate": repo.actions.success_rate,
        "actions_total_runs": repo.actions.total_runs_count,
        "actions_last_run_at": repo.actions.last_run_at,
        "traffic_available": repo.traffic.available,
        "views_14d": repo.traffic.views_14d,
        "unique_visitors_14d": repo.traffic.unique_visitors_14d,
        "clones_14d": repo.traffic.clones_14d,
        "unique_cloners_14d": repo.traffic.unique_cloners_14d,
        "pushed_at": repo.pushed_at,
        "updated_at": repo.updated_at,
        "disk_usage_kb": repo.disk_usage_kb,
    }


def _repo_downloads_attrs(data: GitHubStatsData, repo: RepositoryStats) -> dict[str, Any]:
    return {
        "username": data.username,
        "repository": repo.name,
        "full_name": repo.full_name,
        "releases_count": repo.releases_count,
        "total_assets_count": repo.total_assets_count,
        "latest_release_tag": repo.latest_release_tag,
        "releases_downloads": [r.to_dict() for r in repo.releases_downloads],
    }


ACCOUNT_SENSOR_DESCRIPTIONS: tuple[AccountSensorDescription, ...] = (
    AccountSensorDescription(
        key="overview",
        translation_key="account_overview",
        icon="mdi:github",
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda d: d.totals.total_downloads,
        attr_fn=_account_overview_attrs,
    ),
    AccountSensorDescription(
        key="total_repos",
        translation_key="total_repos",
        icon="mdi:source-repository-multiple",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.totals.total_repos,
    ),
    AccountSensorDescription(
        key="total_downloads",
        translation_key="total_downloads",
        icon="mdi:download-multiple",
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda d: d.totals.total_downloads,
    ),
    AccountSensorDescription(
        key="total_stars",
        translation_key="total_stars",
        icon="mdi:star",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.totals.total_stars,
    ),
    AccountSensorDescription(
        key="total_forks",
        translation_key="total_forks",
        icon="mdi:source-fork",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.totals.total_forks,
    ),
    AccountSensorDescription(
        key="total_commits",
        translation_key="total_commits",
        icon="mdi:source-commit",
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda d: d.totals.total_commits,
    ),
    AccountSensorDescription(
        key="open_prs",
        translation_key="account_open_prs",
        icon="mdi:source-pull",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.totals.open_prs,
    ),
    AccountSensorDescription(
        key="open_issues",
        translation_key="account_open_issues",
        icon="mdi:alert-circle-outline",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.totals.open_issues,
    ),
    AccountSensorDescription(
        key="followers",
        translation_key="followers",
        icon="mdi:account-group",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.profile.followers,
    ),
    AccountSensorDescription(
        key="rate_limit_remaining",
        translation_key="rate_limit_remaining",
        icon="mdi:speedometer",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.capabilities.rate_limit_remaining,
        attr_fn=lambda d: {
            "limit": d.capabilities.rate_limit_limit,
            "reset_at": d.capabilities.rate_limit_reset_at,
        },
    ),
)

REPO_SENSOR_DESCRIPTIONS: tuple[RepoSensorDescription, ...] = (
    # Primary sensors (enabled by default)
    RepoSensorDescription(
        key="overview",
        translation_key="repo_overview",
        icon="mdi:source-repository",
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda r: r.total_downloads,
        attr_fn=_repo_overview_attrs,
    ),
    RepoSensorDescription(
        key="commits",
        translation_key="commits",
        icon="mdi:source-commit",
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda r: r.total_commits,
    ),
    RepoSensorDescription(
        key="downloads",
        translation_key="downloads",
        icon="mdi:download",
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda r: r.total_downloads,
        attr_fn=_repo_downloads_attrs,
    ),
    RepoSensorDescription(
        key="stars",
        translation_key="stars",
        icon="mdi:star",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda r: r.stars,
    ),
    RepoSensorDescription(
        key="open_prs",
        translation_key="open_prs",
        icon="mdi:source-pull",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda r: r.prs_open,
    ),
    RepoSensorDescription(
        key="open_issues",
        translation_key="open_issues",
        icon="mdi:alert-circle-outline",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda r: r.issues_open,
    ),
    RepoSensorDescription(
        key="actions_status",
        translation_key="actions_status",
        icon="mdi:check-decagram",
        requires_actions=True,
        value_fn=lambda r: r.actions.last_run_status,
        attr_fn=lambda _d, r: {
            "total_runs": r.actions.total_runs_count,
            "success_count": r.actions.success_count,
            "failure_count": r.actions.failure_count,
            "success_rate": r.actions.success_rate,
            "last_run_at": r.actions.last_run_at,
        },
    ),
    RepoSensorDescription(
        key="views_14d",
        translation_key="views_14d",
        icon="mdi:eye",
        state_class=SensorStateClass.MEASUREMENT,
        requires_traffic=True,
        value_fn=lambda r: r.traffic.views_14d if r.traffic.available else None,
    ),
    # Secondary sensors (disabled by default — Option B)
    RepoSensorDescription(
        key="merged_prs",
        translation_key="merged_prs",
        icon="mdi:source-merge",
        state_class=SensorStateClass.TOTAL,
        entity_registry_enabled_default=False,
        value_fn=lambda r: r.prs_merged,
    ),
    RepoSensorDescription(
        key="closed_prs",
        translation_key="closed_prs",
        icon="mdi:source-pull",
        state_class=SensorStateClass.TOTAL,
        entity_registry_enabled_default=False,
        value_fn=lambda r: r.prs_closed,
    ),
    RepoSensorDescription(
        key="total_prs",
        translation_key="total_prs",
        icon="mdi:source-branch",
        state_class=SensorStateClass.TOTAL,
        entity_registry_enabled_default=False,
        value_fn=lambda r: r.prs_total,
    ),
    RepoSensorDescription(
        key="closed_issues",
        translation_key="closed_issues",
        icon="mdi:check-circle-outline",
        state_class=SensorStateClass.TOTAL,
        entity_registry_enabled_default=False,
        value_fn=lambda r: r.issues_closed,
    ),
    RepoSensorDescription(
        key="total_issues",
        translation_key="total_issues",
        icon="mdi:format-list-bulleted",
        state_class=SensorStateClass.TOTAL,
        entity_registry_enabled_default=False,
        value_fn=lambda r: r.issues_total,
    ),
    RepoSensorDescription(
        key="forks",
        translation_key="forks",
        icon="mdi:source-fork",
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        value_fn=lambda r: r.forks,
    ),
    RepoSensorDescription(
        key="watchers",
        translation_key="watchers",
        icon="mdi:binoculars",
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        value_fn=lambda r: r.watchers,
    ),
    RepoSensorDescription(
        key="releases_count",
        translation_key="releases_count",
        icon="mdi:tag-multiple",
        state_class=SensorStateClass.TOTAL,
        entity_registry_enabled_default=False,
        value_fn=lambda r: r.releases_count,
    ),
    RepoSensorDescription(
        key="open_discussions",
        translation_key="open_discussions",
        icon="mdi:forum-outline",
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        value_fn=lambda r: r.discussions_open,
    ),
    RepoSensorDescription(
        key="actions_success_rate",
        translation_key="actions_success_rate",
        icon="mdi:percent",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        requires_actions=True,
        value_fn=lambda r: r.actions.success_rate,
    ),
    RepoSensorDescription(
        key="unique_visitors_14d",
        translation_key="unique_visitors_14d",
        icon="mdi:account-eye",
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        requires_traffic=True,
        value_fn=lambda r: r.traffic.unique_visitors_14d if r.traffic.available else None,
    ),
    RepoSensorDescription(
        key="clones_14d",
        translation_key="clones_14d",
        icon="mdi:content-copy",
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        requires_traffic=True,
        value_fn=lambda r: r.traffic.clones_14d if r.traffic.available else None,
    ),
    RepoSensorDescription(
        key="unique_cloners_14d",
        translation_key="unique_cloners_14d",
        icon="mdi:account-multiple-outline",
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        requires_traffic=True,
        value_fn=lambda r: r.traffic.unique_cloners_14d if r.traffic.available else None,
    ),
)


def _iter_active_repo_descriptions(
    coordinator: GitHubStatsCoordinator,
) -> list[RepoSensorDescription]:
    return [
        desc
        for desc in REPO_SENSOR_DESCRIPTIONS
        if (not desc.requires_actions or coordinator.include_actions)
        and (not desc.requires_traffic or coordinator.include_traffic)
    ]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up GitHub Stats sensors from a config entry."""
    coordinator: GitHubStatsCoordinator = hass.data[DOMAIN][entry.entry_id]
    active_repo_descs = _iter_active_repo_descriptions(coordinator)

    entities: list[SensorEntity] = [
        GitHubAccountSensor(coordinator, desc) for desc in ACCOUNT_SENSOR_DESCRIPTIONS
    ]

    known_repos: set[str] = set()
    if coordinator.data:
        for repo in coordinator.data.repositories:
            known_repos.add(repo.name.lower())
            for desc in active_repo_descs:
                entities.append(GitHubRepoSensor(coordinator, repo.name, desc))

    async_add_entities(entities)

    @callback
    def _handle_coordinator_update() -> None:
        if not coordinator.data:
            return
        new_entities: list[SensorEntity] = []
        for repo in coordinator.data.repositories:
            key = repo.name.lower()
            if key in known_repos:
                continue
            known_repos.add(key)
            for desc in active_repo_descs:
                new_entities.append(GitHubRepoSensor(coordinator, repo.name, desc))
        if new_entities:
            async_add_entities(new_entities)

    entry.async_on_unload(coordinator.async_add_listener(_handle_coordinator_update))


class GitHubAccountSensor(CoordinatorEntity[GitHubStatsCoordinator], SensorEntity):
    """Sensor representing an account-level GitHub statistic."""

    entity_description: AccountSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: GitHubStatsCoordinator,
        description: AccountSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        username = coordinator.username
        self._attr_unique_id = f"{username.lower()}_account_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={account_device_identifier(username)},
            name=f"GitHub: {username}",
            manufacturer="GitHub",
            model="Account",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=f"https://github.com/{username}",
        )

    @property
    def native_value(self) -> Any:
        if not self.coordinator.data:
            return None
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if not self.coordinator.data or not self.entity_description.attr_fn:
            return None
        return self.entity_description.attr_fn(self.coordinator.data)


class GitHubRepoSensor(CoordinatorEntity[GitHubStatsCoordinator], SensorEntity):
    """Sensor representing a single repository's GitHub statistic."""

    entity_description: RepoSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: GitHubStatsCoordinator,
        repo_name: str,
        description: RepoSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._repo_name = repo_name
        username = coordinator.username
        self._attr_unique_id = (
            f"{username.lower()}_{repo_name.lower()}_{description.key}"
        )
        self._attr_device_info = DeviceInfo(
            identifiers={repo_device_identifier(username, repo_name)},
            name=f"{username}/{repo_name}",
            manufacturer="GitHub",
            model="Repository",
            entry_type=DeviceEntryType.SERVICE,
            via_device=account_device_identifier(username),
            configuration_url=f"https://github.com/{username}/{repo_name}",
        )

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.get_repo(self._repo_name) is not None

    @property
    def native_value(self) -> Any:
        repo = self.coordinator.get_repo(self._repo_name)
        if repo is None:
            return None
        return self.entity_description.value_fn(repo)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if not self.coordinator.data or not self.entity_description.attr_fn:
            return None
        repo = self.coordinator.get_repo(self._repo_name)
        if repo is None:
            return None
        return self.entity_description.attr_fn(self.coordinator.data, repo)
