"""Constants and helpers for the GitHub Stats integration."""

from __future__ import annotations

import re
from urllib.parse import urlparse

DOMAIN = "github_stats"
VERSION = "0.1.0"
NAME = "GitHub Stats"

GITHUB_API_BASE = "https://api.github.com"
GITHUB_GRAPHQL_URL = "https://api.github.com/graphql"
GITHUB_API_VERSION = "2022-11-28"
USER_AGENT = f"ha-github-stats/{VERSION}"

CARD_URL = f"/{DOMAIN}/github-sankey-card.js"
CARD_STATIC_PATH = "frontend/github-sankey-card.js"

SERVICE_REFRESH = "refresh"
ATTR_ENTRY_ID = "entry_id"

CONF_USERNAME = "username"
CONF_TOKEN = "token"
CONF_INCLUDE_PRIVATE = "include_private"
CONF_INCLUDE_ACTIONS = "include_actions"
CONF_INCLUDE_TRAFFIC = "include_traffic"
CONF_EXCLUDE_FORKS = "exclude_forks"
CONF_EXCLUDE_ARCHIVED = "exclude_archived"
CONF_REPOSITORIES = "repositories"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_SCAN_INTERVAL_HOURS = 24
MIN_SCAN_INTERVAL_HOURS = 1
MAX_SCAN_INTERVAL_HOURS = 168

DEFAULT_INCLUDE_PRIVATE = False
DEFAULT_INCLUDE_ACTIONS = True
DEFAULT_INCLUDE_TRAFFIC = True
DEFAULT_EXCLUDE_FORKS = False
DEFAULT_EXCLUDE_ARCHIVED = False

MAX_RELEASES_IN_ATTR = 20
MAX_REPOS_IN_ACCOUNT_ATTR = 60
REST_CONCURRENCY_LIMIT = 5

REQUEST_TIMEOUT_SECONDS = 30

_USERNAME_RE = re.compile(r"^[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,37}[a-zA-Z0-9])?$")


def normalize_github_username(raw: str) -> str:
    """Normalize and validate a GitHub username or profile URL.

    Accepts formats such as:
    - ``Lean724``
    - ``@Lean724``
    - ``github.com/Lean724``
    - ``https://github.com/Lean724``
    - ``https://github.com/Lean724/some-repo``
    """
    if not isinstance(raw, str):
        raise ValueError("Invalid GitHub username")

    value = raw.strip()
    if not value:
        raise ValueError("GitHub username cannot be empty")

    if value.startswith("@"):
        value = value[1:].strip()

    lower = value.lower()
    if lower.startswith(("http://", "https://")):
        parsed = urlparse(value)
        host = (parsed.hostname or "").lower()
        if host not in ("github.com", "www.github.com"):
            raise ValueError(f"Unsupported host: {parsed.hostname}")
        path_parts = [p for p in parsed.path.split("/") if p]
        if not path_parts:
            raise ValueError("GitHub URL does not contain a username")
        value = path_parts[0]
    elif lower.startswith(("github.com/", "www.github.com/")):
        parts = [p for p in value.split("/") if p]
        if len(parts) < 2:
            raise ValueError("GitHub URL does not contain a username")
        value = parts[1]
    elif "/" in value:
        value = value.strip("/").split("/")[0]

    value = value.strip()
    if not _USERNAME_RE.match(value):
        raise ValueError(f"Invalid GitHub username: {value}")

    return value


def parse_repositories_filter(raw: str | list[str] | None) -> list[str]:
    """Parse an optional comma/newline-separated repository allowlist."""
    if raw is None:
        return []

    items: list[str]
    if isinstance(raw, str):
        items = re.split(r"[,;\n]+", raw)
    else:
        items = [str(item) for item in raw]

    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        name = item.strip().lower()
        if not name:
            continue
        if "/" in name:
            name = name.split("/")[-1].strip()
        if name and name not in seen:
            seen.add(name)
            result.append(name)
    return result


def get_effective_option(entry_data: dict, entry_options: dict, key: str, default=None):
    """Resolve an option checking key presence so cleared values win over data."""
    if key in entry_options:
        return entry_options[key]
    if key in entry_data:
        return entry_data[key]
    return default
