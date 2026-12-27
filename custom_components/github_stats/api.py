"""GitHub GraphQL and REST API client for GitHub Stats."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
import logging
import re
from typing import Any

import aiohttp

from .const import (
    GITHUB_API_BASE,
    GITHUB_API_VERSION,
    GITHUB_GRAPHQL_URL,
    MAX_RELEASES_IN_ATTR,
    REQUEST_TIMEOUT_SECONDS,
    REST_CONCURRENCY_LIMIT,
    USER_AGENT,
)

_LOGGER = logging.getLogger(__name__)

_LINK_LAST_PAGE_RE = re.compile(r'[&?]page=(\d+)[^>]*>;\s*rel="last"')

REPOS_GRAPHQL_QUERY = """
query GetUserAnalytics($login: String!, $cursor: String) {
  user(login: $login) {
    login
    name
    avatarUrl
    bio
    url
    followers { totalCount }
    following { totalCount }
    repositories(
      ownerAffiliations: [OWNER]
      __PRIVACY_FILTER__
      first: 30
      after: $cursor
      orderBy: { field: UPDATED_AT, direction: DESC }
    ) {
      totalCount
      pageInfo {
        hasNextPage
        endCursor
      }
      nodes {
        name
        nameWithOwner
        description
        url
        isPrivate
        isFork
        isArchived
        createdAt
        pushedAt
        updatedAt
        diskUsage
        stargazerCount
        forkCount
        watchers { totalCount }
        hasDiscussionsEnabled
        primaryLanguage { name }
        openPRs: pullRequests(states: [OPEN]) { totalCount }
        closedPRs: pullRequests(states: [CLOSED]) { totalCount }
        mergedPRs: pullRequests(states: [MERGED]) { totalCount }
        openIssues: issues(states: [OPEN]) { totalCount }
        closedIssues: issues(states: [CLOSED]) { totalCount }
        totalDiscussions: discussions { totalCount }
        openDiscussions: discussions(states: [OPEN]) { totalCount }
        closedDiscussions: discussions(states: [CLOSED]) { totalCount }
        answeredDiscussions: discussions(answered: true) { totalCount }
        unansweredDiscussions: discussions(answered: false) { totalCount }
        defaultBranchRef {
          name
          target {
            ... on Commit {
              committedDate
              history(first: 0) {
                totalCount
              }
            }
          }
        }
        releases(first: 50, orderBy: { field: CREATED_AT, direction: DESC }) {
          totalCount
          pageInfo {
            hasNextPage
            endCursor
          }
          nodes {
            name
            tagName
            url
            createdAt
            publishedAt
            isPrerelease
            isDraft
            releaseAssets(first: 50) {
              nodes {
                name
                size
                downloadCount
              }
            }
          }
        }
      }
    }
  }
  rateLimit {
    limit
    remaining
    resetAt
  }
}
"""

RELEASES_PAGINATION_QUERY = """
query GetRepoReleases($owner: String!, $name: String!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    releases(first: 50, after: $cursor, orderBy: { field: CREATED_AT, direction: DESC }) {
      totalCount
      pageInfo {
        hasNextPage
        endCursor
      }
      nodes {
        name
        tagName
        url
        createdAt
        publishedAt
        isPrerelease
        isDraft
        releaseAssets(first: 50) {
          nodes {
            name
            size
            downloadCount
          }
        }
      }
    }
  }
}
"""

VALIDATE_USER_QUERY = """
query ValidateUser($login: String!) {
  user(login: $login) {
    login
    name
    avatarUrl
    bio
    url
    followers { totalCount }
    following { totalCount }
    repositories(privacy: PUBLIC, ownerAffiliations: [OWNER]) {
      totalCount
    }
  }
  rateLimit {
    limit
    remaining
    resetAt
  }
}
"""


class GitHubApiError(Exception):
    """Base error for GitHub API failures."""


class GitHubAuthError(GitHubApiError):
    """Raised when GitHub authentication fails (401)."""


class GitHubUserNotFoundError(GitHubApiError):
    """Raised when the requested GitHub user does not exist."""


class GitHubRateLimitError(GitHubApiError):
    """Raised when the GitHub API rate limit is exceeded."""


@dataclass(slots=True)
class AccountProfile:
    """GitHub user profile information."""

    login: str
    name: str | None = None
    avatar_url: str | None = None
    bio: str | None = None
    url: str = ""
    followers: int = 0
    following: int = 0
    public_repos_count: int = 0


@dataclass(slots=True)
class CapabilitiesStatus:
    """Availability metadata for the latest fetch."""

    authenticated: bool = False
    graphql_available: bool = False
    discussions_available: bool = False
    traffic_available: bool = False
    actions_available: bool = False
    rate_limit_remaining: int | None = None
    rate_limit_limit: int | None = None
    rate_limit_reset_at: str | None = None
    warnings: list[str] = field(default_factory=list)


@dataclass(slots=True)
class ReleaseDownloadSummary:
    """Compact download metric for a single release tag."""

    tag: str
    name: str
    downloads: int
    published_at: str | None = None
    is_prerelease: bool = False
    is_other: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Serialize for Home Assistant entity attributes."""
        data: dict[str, Any] = {
            "tag": self.tag,
            "name": self.name,
            "downloads": self.downloads,
        }
        if self.published_at:
            data["published_at"] = self.published_at
        if self.is_prerelease:
            data["is_prerelease"] = True
        if self.is_other:
            data["is_other"] = True
        return data


@dataclass(slots=True)
class ActionsHealth:
    """Summary of recent GitHub Actions workflow runs."""

    total_runs_count: int = 0
    recent_sample_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    other_count: int = 0
    success_rate: float | None = None
    last_run_status: str = "none"
    last_run_at: str | None = None


@dataclass(slots=True)
class TrafficSummary:
    """14-day GitHub repository traffic summary."""

    available: bool = False
    views_14d: int = 0
    unique_visitors_14d: int = 0
    clones_14d: int = 0
    unique_cloners_14d: int = 0


@dataclass(slots=True)
class RepositoryStats:
    """Aggregated statistics for a single GitHub repository."""

    name: str
    full_name: str
    description: str | None
    url: str
    is_private: bool
    is_fork: bool
    is_archived: bool
    created_at: str | None
    pushed_at: str | None
    updated_at: str | None
    disk_usage_kb: int
    default_branch: str | None
    total_commits: int
    last_commit_at: str | None
    stars: int
    forks: int
    watchers: int
    prs_open: int
    prs_merged: int
    prs_closed: int
    issues_open: int
    issues_closed: int
    discussions_enabled: bool
    discussions_total: int
    discussions_open: int
    discussions_closed: int
    discussions_answered: int
    discussions_unanswered: int
    releases_count: int
    total_assets_count: int
    total_downloads: int
    latest_release_tag: str | None
    primary_language: str | None
    releases_downloads: list[ReleaseDownloadSummary] = field(default_factory=list)
    actions: ActionsHealth = field(default_factory=ActionsHealth)
    traffic: TrafficSummary = field(default_factory=TrafficSummary)

    @property
    def prs_total(self) -> int:
        """Total pull requests across all states."""
        return self.prs_open + self.prs_merged + self.prs_closed

    @property
    def issues_total(self) -> int:
        """Total issues across all states."""
        return self.issues_open + self.issues_closed


@dataclass(slots=True)
class AccountTotals:
    """Rolled-up statistics across all tracked repositories."""

    total_repos: int = 0
    total_downloads: int = 0
    total_stars: int = 0
    total_forks: int = 0
    total_watchers: int = 0
    total_commits: int = 0
    open_prs: int = 0
    merged_prs: int = 0
    closed_prs: int = 0
    total_prs: int = 0
    open_issues: int = 0
    closed_issues: int = 0
    total_issues: int = 0
    open_discussions: int = 0
    total_discussions: int = 0
    total_releases: int = 0
    views_14d: int = 0
    clones_14d: int = 0


@dataclass(slots=True)
class GitHubStatsData:
    """Complete dataset returned by the coordinator."""

    username: str
    captured_at: str
    profile: AccountProfile
    capabilities: CapabilitiesStatus
    repositories: list[RepositoryStats]
    totals: AccountTotals


def _round_percentage(numerator: int, denominator: int) -> float | None:
    if denominator <= 0:
        return None
    return round((numerator / denominator) * 100, 1)


def build_releases_downloads_summary(
    releases: list[ReleaseDownloadSummary],
    max_items: int = MAX_RELEASES_IN_ATTR,
) -> list[ReleaseDownloadSummary]:
    """Return a compact, bounded list of release download summaries."""
    if not releases:
        return []

    positive = [r for r in releases if r.downloads > 0]
    if not positive:
        return sorted(
            releases,
            key=lambda r: r.published_at or "",
            reverse=True,
        )[: min(3, max_items)]

    positive.sort(key=lambda r: (-r.downloads, r.tag))
    if len(positive) <= max_items:
        return positive

    head = positive[: max_items - 1]
    overflow = sum(r.downloads for r in positive[max_items - 1 :])
    if overflow > 0:
        head.append(
            ReleaseDownloadSummary(
                tag="Other",
                name="Other",
                downloads=overflow,
                is_other=True,
            )
        )
    return head


def compute_account_totals(repositories: list[RepositoryStats]) -> AccountTotals:
    """Compute rolled-up account metrics from filtered repositories."""
    totals = AccountTotals(total_repos=len(repositories))
    for repo in repositories:
        totals.total_downloads += repo.total_downloads
        totals.total_stars += repo.stars
        totals.total_forks += repo.forks
        totals.total_watchers += repo.watchers
        totals.total_commits += repo.total_commits
        totals.open_prs += repo.prs_open
        totals.merged_prs += repo.prs_merged
        totals.closed_prs += repo.prs_closed
        totals.total_prs += repo.prs_total
        totals.open_issues += repo.issues_open
        totals.closed_issues += repo.issues_closed
        totals.total_issues += repo.issues_total
        totals.open_discussions += repo.discussions_open
        totals.total_discussions += repo.discussions_total
        totals.total_releases += repo.releases_count
        totals.views_14d += repo.traffic.views_14d
        totals.clones_14d += repo.traffic.clones_14d
    return totals


def filter_repositories(
    repositories: list[RepositoryStats],
    *,
    exclude_forks: bool = False,
    exclude_archived: bool = False,
    allowlist: list[str] | None = None,
) -> list[RepositoryStats]:
    """Filter repositories according to user options."""
    allowed = {name.lower() for name in (allowlist or []) if name}
    filtered: list[RepositoryStats] = []
    for repo in repositories:
        if exclude_forks and repo.is_fork:
            continue
        if exclude_archived and repo.is_archived:
            continue
        if allowed and repo.name.lower() not in allowed:
            continue
        filtered.append(repo)
    return filtered


class GitHubStatsClient:
    """Async client for collecting GitHub repository analytics."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        token: str | None = None,
    ) -> None:
        self._session = session
        self._token = (token or "").strip() or None
        self._timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_SECONDS)

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": USER_AGENT,
            "X-GitHub-Api-Version": GITHUB_API_VERSION,
        }
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        return headers

    def _update_rate_limit_from_headers(
        self,
        headers: Any,
        capabilities: CapabilitiesStatus,
    ) -> None:
        rem = headers.get("X-RateLimit-Remaining")
        lim = headers.get("X-RateLimit-Limit")
        rst = headers.get("X-RateLimit-Reset")
        if rem is not None:
            try:
                capabilities.rate_limit_remaining = int(rem)
            except ValueError:
                pass
        if lim is not None:
            try:
                capabilities.rate_limit_limit = int(lim)
            except ValueError:
                pass
        if rst is not None:
            try:
                ts = int(rst)
                capabilities.rate_limit_reset_at = datetime.fromtimestamp(
                    ts, tz=timezone.utc
                ).isoformat()
            except (ValueError, OSError):
                pass

    async def _rest_get(
        self,
        url: str,
        *,
        allow_403_404: bool = False,
    ) -> tuple[int, Any, Any]:
        """Perform an authenticated or public REST GET request."""
        try:
            async with self._session.get(
                url, headers=self._headers(), timeout=self._timeout
            ) as resp:
                status = resp.status
                headers = resp.headers
                if status == 401:
                    if allow_403_404:
                        return status, None, headers
                    raise GitHubAuthError("Invalid or expired GitHub API token")
                if status == 429:
                    raise GitHubRateLimitError("GitHub API rate limit exceeded")
                if status == 403 and not allow_403_404:
                    if headers.get("X-RateLimit-Remaining") == "0":
                        raise GitHubRateLimitError("GitHub API rate limit exceeded")
                    raise GitHubApiError("GitHub API access forbidden (403)")
                if status == 404:
                    if allow_403_404:
                        return status, None, headers
                    raise GitHubUserNotFoundError("GitHub resource not found")
                if status >= 400:
                    if allow_403_404:
                        return status, None, headers
                    text = await resp.text()
                    raise GitHubApiError(f"GitHub API HTTP {status}: {text[:200]}")
                data = await resp.json()
                return status, data, headers
        except aiohttp.ClientError as err:
            raise GitHubApiError(f"Connection error communicating with GitHub: {err}") from err
        except asyncio.TimeoutError as err:
            raise GitHubApiError("Timeout communicating with GitHub API") from err

    async def _graphql_post(
        self,
        query: str,
        variables: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute a GraphQL query against GitHub's v4 API."""
        try:
            async with self._session.post(
                GITHUB_GRAPHQL_URL,
                headers=self._headers(),
                json={"query": query, "variables": variables},
                timeout=self._timeout,
            ) as resp:
                if resp.status == 401:
                    raise GitHubAuthError("Invalid or expired GitHub API token")
                if resp.status == 429:
                    raise GitHubRateLimitError("GitHub GraphQL API rate limit exceeded")
                if resp.status == 403:
                    if resp.headers.get("X-RateLimit-Remaining") == "0":
                        raise GitHubRateLimitError("GitHub GraphQL API rate limit exceeded")
                    raise GitHubApiError("GitHub GraphQL API access forbidden (403)")
                if resp.status >= 400:
                    text = await resp.text()
                    raise GitHubApiError(f"GitHub GraphQL HTTP {resp.status}: {text[:200]}")
                payload = await resp.json()
        except aiohttp.ClientError as err:
            raise GitHubApiError(f"Connection error communicating with GitHub: {err}") from err
        except asyncio.TimeoutError as err:
            raise GitHubApiError("Timeout communicating with GitHub GraphQL API") from err

        errors = payload.get("errors")
        if errors:
            first = errors[0] if isinstance(errors, list) and errors else {}
            err_type = first.get("type", "")
            msg = first.get("message", "Unknown GraphQL error")
            if err_type == "NOT_FOUND" or "Could not resolve to a User" in msg:
                raise GitHubUserNotFoundError(msg)
            if err_type == "RATE_LIMITED":
                raise GitHubRateLimitError(msg)
            raise GitHubApiError(f"GitHub GraphQL error: {msg}")

        return payload.get("data") or {}

    async def async_validate_user(self, username: str) -> AccountProfile:
        """Validate username and optional token with a lightweight request."""
        if self._token:
            data = await self._graphql_post(VALIDATE_USER_QUERY, {"login": username})
            user = data.get("user")
            if not user:
                raise GitHubUserNotFoundError(f"GitHub user '{username}' not found")
            return AccountProfile(
                login=user.get("login") or username,
                name=user.get("name"),
                avatar_url=user.get("avatarUrl"),
                bio=user.get("bio"),
                url=user.get("url") or f"https://github.com/{username}",
                followers=(user.get("followers") or {}).get("totalCount", 0),
                following=(user.get("following") or {}).get("totalCount", 0),
                public_repos_count=(user.get("repositories") or {}).get("totalCount", 0),
            )

        _, user_data, _ = await self._rest_get(f"{GITHUB_API_BASE}/users/{username}")
        if not isinstance(user_data, dict):
            raise GitHubUserNotFoundError(f"GitHub user '{username}' not found")
        return AccountProfile(
            login=user_data.get("login") or username,
            name=user_data.get("name"),
            avatar_url=user_data.get("avatar_url"),
            bio=user_data.get("bio"),
            url=user_data.get("html_url") or f"https://github.com/{username}",
            followers=user_data.get("followers") or 0,
            following=user_data.get("following") or 0,
            public_repos_count=user_data.get("public_repos") or 0,
        )

    async def async_collect(
        self,
        username: str,
        *,
        include_private: bool = False,
        include_actions: bool = True,
        include_traffic: bool = True,
        exclude_forks: bool = False,
        exclude_archived: bool = False,
        repositories_filter: list[str] | None = None,
    ) -> GitHubStatsData:
        """Collect complete GitHub stats for a user account."""
        if self._token:
            return await self._collect_graphql_and_rest(
                username=username,
                include_private=include_private,
                include_actions=include_actions,
                include_traffic=include_traffic,
                exclude_forks=exclude_forks,
                exclude_archived=exclude_archived,
                repositories_filter=repositories_filter,
            )

        return await self._collect_public_rest(
            username=username,
            include_actions=include_actions,
            exclude_forks=exclude_forks,
            exclude_archived=exclude_archived,
            repositories_filter=repositories_filter,
        )

    async def _collect_graphql_and_rest(
        self,
        *,
        username: str,
        include_private: bool,
        include_actions: bool,
        include_traffic: bool,
        exclude_forks: bool,
        exclude_archived: bool,
        repositories_filter: list[str] | None,
    ) -> GitHubStatsData:
        capabilities = CapabilitiesStatus(
            authenticated=True,
            graphql_available=True,
            discussions_available=True,
            actions_available=include_actions,
            traffic_available=False,
        )
        privacy_clause = "" if include_private else "privacy: PUBLIC"
        query = REPOS_GRAPHQL_QUERY.replace("__PRIVACY_FILTER__", privacy_clause)

        cursor: str | None = None
        profile: AccountProfile | None = None
        repo_nodes: list[dict[str, Any]] = []
        total_repos_reported = 0

        while True:
            data = await self._graphql_post(query, {"login": username, "cursor": cursor})
            rate_limit = data.get("rateLimit") or {}
            if rate_limit:
                capabilities.rate_limit_limit = rate_limit.get("limit")
                capabilities.rate_limit_remaining = rate_limit.get("remaining")
                capabilities.rate_limit_reset_at = rate_limit.get("resetAt")

            user = data.get("user")
            if not user:
                raise GitHubUserNotFoundError(f"GitHub user '{username}' not found")

            if profile is None:
                profile = AccountProfile(
                    login=user.get("login") or username,
                    name=user.get("name"),
                    avatar_url=user.get("avatarUrl"),
                    bio=user.get("bio"),
                    url=user.get("url") or f"https://github.com/{username}",
                    followers=(user.get("followers") or {}).get("totalCount", 0),
                    following=(user.get("following") or {}).get("totalCount", 0),
                )

            repos_conn = user.get("repositories") or {}
            total_repos_reported = repos_conn.get("totalCount", total_repos_reported)
            repo_nodes.extend(repos_conn.get("nodes") or [])

            page_info = repos_conn.get("pageInfo") or {}
            if page_info.get("hasNextPage") and page_info.get("endCursor"):
                cursor = page_info["endCursor"]
            else:
                break

        assert profile is not None
        profile.public_repos_count = total_repos_reported or len(repo_nodes)

        repositories: list[RepositoryStats] = []
        for node in repo_nodes:
            if not node:
                continue
            repo_stats = await self._parse_graphql_repo_node(profile.login, node)
            repositories.append(repo_stats)

        repositories = filter_repositories(
            repositories,
            exclude_forks=exclude_forks,
            exclude_archived=exclude_archived,
            allowlist=repositories_filter,
        )

        # Fetch optional REST enrichments only for filtered repos
        semaphore = asyncio.Semaphore(REST_CONCURRENCY_LIMIT)
        traffic_forbidden = False
        traffic_lock = asyncio.Lock()

        async def _enrich_repo(repo: RepositoryStats) -> None:
            nonlocal traffic_forbidden
            async with semaphore:
                if include_actions:
                    repo.actions = await self._fetch_repo_actions_health(
                        profile.login, repo.name
                    )
                if include_traffic:
                    async with traffic_lock:
                        skip = traffic_forbidden
                    if not skip:
                        summary, forbidden = await self._fetch_repo_traffic(
                            profile.login, repo.name
                        )
                        if forbidden:
                            async with traffic_lock:
                                traffic_forbidden = True
                        else:
                            repo.traffic = summary
                            if summary.available:
                                capabilities.traffic_available = True

        if repositories and (include_actions or include_traffic):
            await asyncio.gather(*(_enrich_repo(r) for r in repositories))

        if include_traffic and traffic_forbidden and not capabilities.traffic_available:
            capabilities.warnings.append(
                "Traffic metrics unavailable: token lacks push/admin permissions for traffic endpoints."
            )

        repositories.sort(key=lambda r: (-r.total_downloads, -r.stars, r.name.lower()))
        totals = compute_account_totals(repositories)

        return GitHubStatsData(
            username=profile.login,
            captured_at=datetime.now(timezone.utc).isoformat(),
            profile=profile,
            capabilities=capabilities,
            repositories=repositories,
            totals=totals,
        )

    async def _fetch_remaining_releases_graphql(
        self,
        owner: str,
        repo_name: str,
        initial_cursor: str,
    ) -> list[dict[str, Any]]:
        """Fetch additional release pages when a repo has > 50 releases."""
        extra_nodes: list[dict[str, Any]] = []
        cursor: str | None = initial_cursor
        for _ in range(10):  # Safety cap: up to 550 releases
            if not cursor:
                break
            try:
                data = await self._graphql_post(
                    RELEASES_PAGINATION_QUERY,
                    {"owner": owner, "name": repo_name, "cursor": cursor},
                )
            except GitHubApiError as err:
                _LOGGER.debug("Skipping extra releases for %s/%s: %s", owner, repo_name, err)
                break
            releases_conn = ((data.get("repository") or {}).get("releases")) or {}
            extra_nodes.extend(releases_conn.get("nodes") or [])
            page_info = releases_conn.get("pageInfo") or {}
            if page_info.get("hasNextPage") and page_info.get("endCursor"):
                cursor = page_info["endCursor"]
            else:
                break
        return extra_nodes

    async def _parse_graphql_repo_node(
        self,
        owner: str,
        node: dict[str, Any],
    ) -> RepositoryStats:
        repo_name = node.get("name") or ""
        releases_conn = node.get("releases") or {}
        release_nodes = list(releases_conn.get("nodes") or [])
        page_info = releases_conn.get("pageInfo") or {}
        if page_info.get("hasNextPage") and page_info.get("endCursor"):
            release_nodes.extend(
                await self._fetch_remaining_releases_graphql(
                    owner, repo_name, page_info["endCursor"]
                )
            )

        total_downloads = 0
        total_assets_count = 0
        latest_release_tag: str | None = None
        release_summaries: list[ReleaseDownloadSummary] = []

        for rel in release_nodes:
            if not rel or rel.get("isDraft"):
                continue
            tag = rel.get("tagName") or rel.get("name") or "unknown"
            rel_name = rel.get("name") or tag
            if latest_release_tag is None:
                latest_release_tag = tag
            assets = ((rel.get("releaseAssets") or {}).get("nodes")) or []
            rel_downloads = 0
            for asset in assets:
                if not asset:
                    continue
                total_assets_count += 1
                rel_downloads += int(asset.get("downloadCount") or 0)
            total_downloads += rel_downloads
            release_summaries.append(
                ReleaseDownloadSummary(
                    tag=tag,
                    name=rel_name,
                    downloads=rel_downloads,
                    published_at=rel.get("publishedAt") or rel.get("createdAt"),
                    is_prerelease=bool(rel.get("isPrerelease")),
                )
            )

        default_branch_ref = node.get("defaultBranchRef") or {}
        target = default_branch_ref.get("target") or {}
        total_commits = int(((target.get("history") or {}).get("totalCount")) or 0)
        last_commit_at = target.get("committedDate")

        return RepositoryStats(
            name=repo_name,
            full_name=node.get("nameWithOwner") or f"{owner}/{repo_name}",
            description=node.get("description"),
            url=node.get("url") or f"https://github.com/{owner}/{repo_name}",
            is_private=bool(node.get("isPrivate")),
            is_fork=bool(node.get("isFork")),
            is_archived=bool(node.get("isArchived")),
            created_at=node.get("createdAt"),
            pushed_at=node.get("pushedAt"),
            updated_at=node.get("updatedAt"),
            disk_usage_kb=int(node.get("diskUsage") or 0),
            default_branch=default_branch_ref.get("name"),
            total_commits=total_commits,
            last_commit_at=last_commit_at,
            stars=int(node.get("stargazerCount") or 0),
            forks=int(node.get("forkCount") or 0),
            watchers=int(((node.get("watchers") or {}).get("totalCount")) or 0),
            prs_open=int(((node.get("openPRs") or {}).get("totalCount")) or 0),
            prs_merged=int(((node.get("mergedPRs") or {}).get("totalCount")) or 0),
            prs_closed=int(((node.get("closedPRs") or {}).get("totalCount")) or 0),
            issues_open=int(((node.get("openIssues") or {}).get("totalCount")) or 0),
            issues_closed=int(((node.get("closedIssues") or {}).get("totalCount")) or 0),
            discussions_enabled=bool(node.get("hasDiscussionsEnabled")),
            discussions_total=int(((node.get("totalDiscussions") or {}).get("totalCount")) or 0),
            discussions_open=int(((node.get("openDiscussions") or {}).get("totalCount")) or 0),
            discussions_closed=int(((node.get("closedDiscussions") or {}).get("totalCount")) or 0),
            discussions_answered=int(
                ((node.get("answeredDiscussions") or {}).get("totalCount")) or 0
            ),
            discussions_unanswered=int(
                ((node.get("unansweredDiscussions") or {}).get("totalCount")) or 0
            ),
            releases_count=int(releases_conn.get("totalCount") or len(release_summaries)),
            total_assets_count=total_assets_count,
            total_downloads=total_downloads,
            latest_release_tag=latest_release_tag,
            primary_language=(node.get("primaryLanguage") or {}).get("name"),
            releases_downloads=build_releases_downloads_summary(release_summaries),
        )

    async def _collect_public_rest(
        self,
        *,
        username: str,
        include_actions: bool,
        exclude_forks: bool,
        exclude_archived: bool,
        repositories_filter: list[str] | None,
    ) -> GitHubStatsData:
        """Fallback collector using public REST endpoints when no token is provided."""
        capabilities = CapabilitiesStatus(
            authenticated=False,
            graphql_available=False,
            discussions_available=False,
            traffic_available=False,
            actions_available=include_actions,
            warnings=[
                "No GitHub API token configured: using public REST fallback (60 req/h limit; PR/Issue totals, Discussions, private repos and Traffic require a token)."
            ],
        )

        _, user_data, user_headers = await self._rest_get(f"{GITHUB_API_BASE}/users/{username}")
        self._update_rate_limit_from_headers(user_headers, capabilities)

        profile = AccountProfile(
            login=user_data.get("login") or username,
            name=user_data.get("name"),
            avatar_url=user_data.get("avatar_url"),
            bio=user_data.get("bio"),
            url=user_data.get("html_url") or f"https://github.com/{username}",
            followers=int(user_data.get("followers") or 0),
            following=int(user_data.get("following") or 0),
            public_repos_count=int(user_data.get("public_repos") or 0),
        )

        _, repos_raw, repos_headers = await self._rest_get(
            f"{GITHUB_API_BASE}/users/{profile.login}/repos?type=owner&per_page=100&sort=updated"
        )
        self._update_rate_limit_from_headers(repos_headers, capabilities)

        base_repos: list[RepositoryStats] = []
        for item in repos_raw if isinstance(repos_raw, list) else []:
            name = item.get("name") or ""
            base_repos.append(
                RepositoryStats(
                    name=name,
                    full_name=item.get("full_name") or f"{profile.login}/{name}",
                    description=item.get("description"),
                    url=item.get("html_url") or f"https://github.com/{profile.login}/{name}",
                    is_private=bool(item.get("private")),
                    is_fork=bool(item.get("fork")),
                    is_archived=bool(item.get("archived")),
                    created_at=item.get("created_at"),
                    pushed_at=item.get("pushed_at"),
                    updated_at=item.get("updated_at"),
                    disk_usage_kb=int(item.get("size") or 0),
                    default_branch=item.get("default_branch"),
                    total_commits=0,
                    last_commit_at=item.get("pushed_at"),
                    stars=int(item.get("stargazers_count") or 0),
                    forks=int(item.get("forks_count") or 0),
                    watchers=int(item.get("subscribers_count") or item.get("watchers_count") or 0),
                    prs_open=0,
                    prs_merged=0,
                    prs_closed=0,
                    issues_open=int(item.get("open_issues_count") or 0),
                    issues_closed=0,
                    discussions_enabled=bool(item.get("has_discussions")),
                    discussions_total=0,
                    discussions_open=0,
                    discussions_closed=0,
                    discussions_answered=0,
                    discussions_unanswered=0,
                    releases_count=0,
                    total_assets_count=0,
                    total_downloads=0,
                    latest_release_tag=None,
                    primary_language=item.get("language"),
                )
            )

        repositories = filter_repositories(
            base_repos,
            exclude_forks=exclude_forks,
            exclude_archived=exclude_archived,
            allowlist=repositories_filter,
        )

        semaphore = asyncio.Semaphore(REST_CONCURRENCY_LIMIT)

        async def _enrich_public(repo: RepositoryStats) -> None:
            async with semaphore:
                await self._fetch_repo_releases_rest(profile.login, repo, capabilities)
                commit_count, last_commit = await self._fetch_repo_commit_count_rest(
                    profile.login, repo.name, repo.default_branch
                )
                repo.total_commits = commit_count
                if last_commit:
                    repo.last_commit_at = last_commit
                if include_actions:
                    repo.actions = await self._fetch_repo_actions_health(
                        profile.login, repo.name
                    )

        if repositories:
            await asyncio.gather(*(_enrich_public(r) for r in repositories))

        repositories.sort(key=lambda r: (-r.total_downloads, -r.stars, r.name.lower()))
        totals = compute_account_totals(repositories)

        return GitHubStatsData(
            username=profile.login,
            captured_at=datetime.now(timezone.utc).isoformat(),
            profile=profile,
            capabilities=capabilities,
            repositories=repositories,
            totals=totals,
        )

    async def _fetch_repo_releases_rest(
        self,
        owner: str,
        repo: RepositoryStats,
        capabilities: CapabilitiesStatus,
    ) -> None:
        status, data, headers = await self._rest_get(
            f"{GITHUB_API_BASE}/repos/{owner}/{repo.name}/releases?per_page=50",
            allow_403_404=True,
        )
        self._update_rate_limit_from_headers(headers, capabilities)
        if status != 200 or not isinstance(data, list):
            return

        summaries: list[ReleaseDownloadSummary] = []
        total_downloads = 0
        total_assets = 0
        latest_tag: str | None = None

        for rel in data:
            if not isinstance(rel, dict) or rel.get("draft"):
                continue
            tag = rel.get("tag_name") or rel.get("name") or "unknown"
            rel_name = rel.get("name") or tag
            if latest_tag is None:
                latest_tag = tag
            rel_downloads = 0
            for asset in rel.get("assets") or []:
                total_assets += 1
                rel_downloads += int(asset.get("download_count") or 0)
            total_downloads += rel_downloads
            summaries.append(
                ReleaseDownloadSummary(
                    tag=tag,
                    name=rel_name,
                    downloads=rel_downloads,
                    published_at=rel.get("published_at") or rel.get("created_at"),
                    is_prerelease=bool(rel.get("prerelease")),
                )
            )

        repo.releases_count = len(summaries)
        repo.total_assets_count = total_assets
        repo.total_downloads = total_downloads
        repo.latest_release_tag = latest_tag
        repo.releases_downloads = build_releases_downloads_summary(summaries)

    async def _fetch_repo_commit_count_rest(
        self,
        owner: str,
        repo: str,
        default_branch: str | None,
    ) -> tuple[int, str | None]:
        branch_param = f"&sha={default_branch}" if default_branch else ""
        status, data, headers = await self._rest_get(
            f"{GITHUB_API_BASE}/repos/{owner}/{repo}/commits?per_page=1{branch_param}",
            allow_403_404=True,
        )
        if status != 200 or not isinstance(data, list):
            return 0, None

        last_commit_at: str | None = None
        if data:
            commit_obj = data[0].get("commit") or {}
            last_commit_at = (
                (commit_obj.get("committer") or {}).get("date")
                or (commit_obj.get("author") or {}).get("date")
            )

        link_header = headers.get("Link") or ""
        match = _LINK_LAST_PAGE_RE.search(link_header)
        if match:
            return int(match.group(1)), last_commit_at
        return len(data), last_commit_at

    async def _fetch_repo_actions_health(self, owner: str, repo: str) -> ActionsHealth:
        status, data, _ = await self._rest_get(
            f"{GITHUB_API_BASE}/repos/{owner}/{repo}/actions/runs?per_page=25",
            allow_403_404=True,
        )
        if status != 200 or not isinstance(data, dict):
            return ActionsHealth()

        runs = data.get("workflow_runs") or []
        total_runs = int(data.get("total_count") or len(runs))
        if not runs:
            return ActionsHealth(total_runs_count=total_runs)

        success_count = 0
        failure_count = 0
        other_count = 0

        for run in runs:
            conclusion = run.get("conclusion")
            if conclusion == "success":
                success_count += 1
            elif conclusion in ("failure", "timed_out", "startup_failure"):
                failure_count += 1
            else:
                other_count += 1

        latest = runs[0]
        if latest.get("status") != "completed":
            last_status = "in_progress"
        elif latest.get("conclusion") == "success":
            last_status = "success"
        elif latest.get("conclusion") in ("failure", "timed_out", "startup_failure"):
            last_status = "failure"
        else:
            last_status = "neutral"

        return ActionsHealth(
            total_runs_count=total_runs,
            recent_sample_count=len(runs),
            success_count=success_count,
            failure_count=failure_count,
            other_count=other_count,
            success_rate=_round_percentage(success_count, success_count + failure_count),
            last_run_status=last_status,
            last_run_at=latest.get("updated_at") or latest.get("created_at"),
        )

    async def _fetch_repo_traffic(
        self,
        owner: str,
        repo: str,
    ) -> tuple[TrafficSummary, bool]:
        views_res, clones_res = await asyncio.gather(
            self._rest_get(
                f"{GITHUB_API_BASE}/repos/{owner}/{repo}/traffic/views",
                allow_403_404=True,
            ),
            self._rest_get(
                f"{GITHUB_API_BASE}/repos/{owner}/{repo}/traffic/clones",
                allow_403_404=True,
            ),
        )
        v_status, v_data, _ = views_res
        c_status, c_data, _ = clones_res

        if v_status in (401, 403) or c_status in (401, 403):
            return TrafficSummary(available=False), True

        if v_status != 200 or c_status != 200:
            return TrafficSummary(available=False), False

        return (
            TrafficSummary(
                available=True,
                views_14d=int((v_data or {}).get("count") or 0),
                unique_visitors_14d=int((v_data or {}).get("uniques") or 0),
                clones_14d=int((c_data or {}).get("count") or 0),
                unique_cloners_14d=int((c_data or {}).get("uniques") or 0),
            ),
            False,
        )
