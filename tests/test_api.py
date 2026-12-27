"""Tests for username normalization, filtering, and GitHub API client."""

from __future__ import annotations

import pytest

from custom_components.github_stats.api import (
    GitHubAuthError,
    GitHubStatsClient,
    GitHubUserNotFoundError,
    ReleaseDownloadSummary,
    RepositoryStats,
    build_releases_downloads_summary,
    compute_account_totals,
    filter_repositories,
)
from custom_components.github_stats.const import (
    get_effective_option,
    normalize_github_username,
    parse_repositories_filter,
)


class _FakeResponse:
    def __init__(self, status: int, json_data=None, headers=None, text_data: str = ""):
        self.status = status
        self._json = json_data
        self.headers = headers or {}
        self._text = text_data

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def json(self):
        return self._json

    async def text(self):
        return self._text


class _FakeSession:
    def __init__(self, handler):
        self._handler = handler
        self.calls: list[tuple[str, str, dict | None]] = []

    def get(self, url, headers=None, timeout=None):
        self.calls.append(("GET", url, None))
        return self._handler("GET", url, None)

    def post(self, url, headers=None, json=None, timeout=None):
        self.calls.append(("POST", url, json))
        return self._handler("POST", url, json)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Lean724", "Lean724"),
        ("  @Lean724  ", "Lean724"),
        ("github.com/Lean724", "Lean724"),
        ("https://github.com/Lean724", "Lean724"),
        ("https://github.com/Lean724/ha-github-stats", "Lean724"),
        ("http://www.github.com/octo-cat/", "octo-cat"),
    ],
)
def test_normalize_github_username_valid(raw, expected):
    assert normalize_github_username(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "   ",
        "https://gitlab.com/someone",
        "https://github.com/",
        "-bad-start",
        "bad name with spaces",
    ],
)
def test_normalize_github_username_invalid(raw):
    with pytest.raises(ValueError):
        normalize_github_username(raw)


def test_parse_repositories_filter():
    assert parse_repositories_filter(None) == []
    assert parse_repositories_filter("") == []
    assert parse_repositories_filter("RepoA, repoB; Lean724/repoa\nRepoC") == [
        "repoa",
        "repob",
        "repoc",
    ]


def test_get_effective_option_preserves_empty_string():
    assert get_effective_option({"repositories": "foo"}, {"repositories": ""}, "repositories") == ""
    assert get_effective_option({"repositories": "foo"}, {}, "repositories") == "foo"
    assert get_effective_option({}, {}, "repositories", "default") == "default"


def test_build_releases_downloads_summary_caps_and_aggregates():
    releases = [
        ReleaseDownloadSummary(tag=f"v{i}", name=f"v{i}", downloads=100 - i)
        for i in range(1, 26)
    ]
    summary = build_releases_downloads_summary(releases, max_items=5)
    assert len(summary) == 5
    assert summary[0].tag == "v1"
    assert summary[0].downloads == 99
    assert summary[-1].is_other is True
    expected_other = sum(r.downloads for r in releases[4:])
    assert summary[-1].downloads == expected_other


def _make_repo(name: str, *, is_fork=False, is_archived=False, downloads=0, stars=0) -> RepositoryStats:
    return RepositoryStats(
        name=name,
        full_name=f"user/{name}",
        description=None,
        url=f"https://github.com/user/{name}",
        is_private=False,
        is_fork=is_fork,
        is_archived=is_archived,
        created_at=None,
        pushed_at=None,
        updated_at=None,
        disk_usage_kb=10,
        default_branch="main",
        total_commits=12,
        last_commit_at=None,
        stars=stars,
        forks=2,
        watchers=3,
        prs_open=1,
        prs_merged=4,
        prs_closed=1,
        issues_open=2,
        issues_closed=5,
        discussions_enabled=True,
        discussions_total=3,
        discussions_open=1,
        discussions_closed=2,
        discussions_answered=2,
        discussions_unanswered=1,
        releases_count=2,
        total_assets_count=2,
        total_downloads=downloads,
        latest_release_tag="v1.0.0",
        primary_language="Python",
    )


def test_filter_and_totals():
    repos = [
        _make_repo("alpha", downloads=100, stars=10),
        _make_repo("beta", is_fork=True, downloads=50, stars=5),
        _make_repo("gamma", is_archived=True, downloads=20, stars=2),
    ]
    filtered = filter_repositories(repos, exclude_forks=True, exclude_archived=True)
    assert [r.name for r in filtered] == ["alpha"]

    by_name = filter_repositories(repos, allowlist=["beta"])
    assert [r.name for r in by_name] == ["beta"]

    totals = compute_account_totals(filtered)
    assert totals.total_repos == 1
    assert totals.total_downloads == 100
    assert totals.total_prs == 6
    assert totals.total_issues == 7


@pytest.mark.asyncio
async def test_collect_graphql_with_actions_and_traffic_forbidden():
    graphql_payload = {
        "data": {
            "rateLimit": {"limit": 5000, "remaining": 4990, "resetAt": "2026-12-27T00:00:00Z"},
            "user": {
                "login": "Lean724",
                "name": "Lean",
                "avatarUrl": "https://example.com/a.png",
                "bio": "Dev",
                "url": "https://github.com/Lean724",
                "followers": {"totalCount": 42},
                "following": {"totalCount": 5},
                "repositories": {
                    "totalCount": 2,
                    "pageInfo": {"hasNextPage": False, "endCursor": None},
                    "nodes": [
                        {
                            "name": "repo-a",
                            "nameWithOwner": "Lean724/repo-a",
                            "description": "Main repo",
                            "url": "https://github.com/Lean724/repo-a",
                            "isPrivate": False,
                            "isFork": False,
                            "isArchived": False,
                            "createdAt": "2025-01-01T00:00:00Z",
                            "pushedAt": "2026-12-01T00:00:00Z",
                            "updatedAt": "2026-12-01T00:00:00Z",
                            "diskUsage": 200,
                            "stargazerCount": 25,
                            "forkCount": 4,
                            "watchers": {"totalCount": 6},
                            "hasDiscussionsEnabled": True,
                            "primaryLanguage": {"name": "TypeScript"},
                            "openPRs": {"totalCount": 1},
                            "closedPRs": {"totalCount": 2},
                            "mergedPRs": {"totalCount": 7},
                            "openIssues": {"totalCount": 3},
                            "closedIssues": {"totalCount": 9},
                            "totalDiscussions": {"totalCount": 4},
                            "openDiscussions": {"totalCount": 1},
                            "closedDiscussions": {"totalCount": 3},
                            "answeredDiscussions": {"totalCount": 2},
                            "unansweredDiscussions": {"totalCount": 2},
                            "defaultBranchRef": {
                                "name": "main",
                                "target": {
                                    "committedDate": "2026-12-01T00:00:00Z",
                                    "history": {"totalCount": 120},
                                },
                            },
                            "releases": {
                                "totalCount": 2,
                                "pageInfo": {"hasNextPage": False, "endCursor": None},
                                "nodes": [
                                    {
                                        "name": "v2.0.0",
                                        "tagName": "v2.0.0",
                                        "url": "https://github.com/Lean724/repo-a/releases/tag/v2.0.0",
                                        "createdAt": "2026-11-01T00:00:00Z",
                                        "publishedAt": "2026-11-01T00:00:00Z",
                                        "isPrerelease": False,
                                        "isDraft": False,
                                        "releaseAssets": {
                                            "nodes": [
                                                {"name": "app.js", "size": 1000, "downloadCount": 300}
                                            ]
                                        },
                                    },
                                    {
                                        "name": "v1.0.0",
                                        "tagName": "v1.0.0",
                                        "url": "https://github.com/Lean724/repo-a/releases/tag/v1.0.0",
                                        "createdAt": "2026-01-01T00:00:00Z",
                                        "publishedAt": "2026-01-01T00:00:00Z",
                                        "isPrerelease": False,
                                        "isDraft": False,
                                        "releaseAssets": {
                                            "nodes": [
                                                {"name": "app.js", "size": 900, "downloadCount": 150}
                                            ]
                                        },
                                    },
                                ],
                            },
                        },
                        {
                            "name": "repo-fork",
                            "nameWithOwner": "Lean724/repo-fork",
                            "description": "Forked",
                            "url": "https://github.com/Lean724/repo-fork",
                            "isPrivate": False,
                            "isFork": True,
                            "isArchived": False,
                            "stargazerCount": 1,
                            "forkCount": 0,
                            "watchers": {"totalCount": 0},
                            "releases": {"totalCount": 0, "pageInfo": {"hasNextPage": False}, "nodes": []},
                        },
                    ],
                },
            },
        }
    }

    def handler(method, url, body):
        if method == "POST" and "graphql" in url:
            assert "privacy: PUBLIC" in body["query"]
            return _FakeResponse(200, json_data=graphql_payload)
        if "/actions/runs" in url:
            return _FakeResponse(
                200,
                json_data={
                    "total_count": 10,
                    "workflow_runs": [
                        {"status": "completed", "conclusion": "success", "updated_at": "2026-12-01T12:00:00Z"},
                        {"status": "completed", "conclusion": "failure", "updated_at": "2026-11-30T12:00:00Z"},
                    ],
                },
            )
        if "/traffic/" in url:
            return _FakeResponse(403, json_data={"message": "Must have push access"})
        raise AssertionError(f"Unexpected URL: {method} {url}")

    session = _FakeSession(handler)
    client = GitHubStatsClient(session, token="ghp_test")
    data = await client.async_collect(
        "Lean724",
        include_private=False,
        include_actions=True,
        include_traffic=True,
        exclude_forks=True,
    )

    assert data.username == "Lean724"
    assert len(data.repositories) == 1
    repo = data.repositories[0]
    assert repo.name == "repo-a"
    assert repo.total_commits == 120
    assert repo.total_downloads == 450
    assert repo.prs_total == 10
    assert repo.issues_total == 12
    assert repo.actions.last_run_status == "success"
    assert repo.actions.success_rate == 50.0
    assert repo.traffic.available is False
    assert data.capabilities.traffic_available is False
    assert data.capabilities.warnings


@pytest.mark.asyncio
async def test_collect_public_rest_fallback():
    def handler(method, url, _body):
        if url.endswith("/users/Lean724"):
            return _FakeResponse(
                200,
                json_data={"login": "Lean724", "followers": 10, "public_repos": 1},
                headers={"X-RateLimit-Remaining": "58", "X-RateLimit-Limit": "60"},
            )
        if "/users/Lean724/repos" in url:
            return _FakeResponse(
                200,
                json_data=[
                    {
                        "name": "demo",
                        "full_name": "Lean724/demo",
                        "html_url": "https://github.com/Lean724/demo",
                        "default_branch": "main",
                        "stargazers_count": 7,
                        "forks_count": 1,
                        "open_issues_count": 2,
                        "language": "Python",
                    }
                ],
                headers={"X-RateLimit-Remaining": "57", "X-RateLimit-Limit": "60"},
            )
        if "/releases" in url:
            return _FakeResponse(
                200,
                json_data=[
                    {
                        "tag_name": "v1.0.0",
                        "name": "v1.0.0",
                        "draft": False,
                        "assets": [{"download_count": 55}],
                    }
                ],
                headers={"X-RateLimit-Remaining": "56", "X-RateLimit-Limit": "60"},
            )
        if "/commits" in url:
            return _FakeResponse(
                200,
                json_data=[{"commit": {"committer": {"date": "2026-12-01T00:00:00Z"}}}],
                headers={
                    "Link": '<https://api.github.com/repos/Lean724/demo/commits?per_page=1&page=42>; rel="last"'
                },
            )
        raise AssertionError(f"Unexpected URL: {method} {url}")

    session = _FakeSession(handler)
    client = GitHubStatsClient(session, token=None)
    data = await client.async_collect("Lean724", include_actions=False, include_traffic=False)

    assert data.capabilities.authenticated is False
    assert data.capabilities.rate_limit_remaining == 56
    assert len(data.repositories) == 1
    assert data.repositories[0].total_downloads == 55
    assert data.repositories[0].total_commits == 42


@pytest.mark.asyncio
async def test_validate_auth_and_not_found_errors():
    def handler_401(_m, _u, _b):
        return _FakeResponse(401, json_data={"message": "Bad credentials"})

    client_401 = GitHubStatsClient(_FakeSession(handler_401), token="bad")
    with pytest.raises(GitHubAuthError):
        await client_401.async_validate_user("Lean724")

    def handler_404(_m, _u, _b):
        return _FakeResponse(404, json_data={"message": "Not Found"})

    client_404 = GitHubStatsClient(_FakeSession(handler_404), token=None)
    with pytest.raises(GitHubUserNotFoundError):
        await client_404.async_validate_user("no-such-user-xyz")
