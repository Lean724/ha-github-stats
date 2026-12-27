# GitHub Stats for Home Assistant (`ha-github-stats`)

A configurable Home Assistant custom integration that collects rich repository analytics for any GitHub account — inspired by `Lean724Stats` — creating **one Account device**, **one Device per Repository**, and bundling a **GitHub Sankey** Lovelace card (`Total Downloads → Repositories → Release Versions`).

## Features

- **Flexible Account Setup (UI ConfigFlow):** Enter any GitHub username (e.g. `Lean724`, `@Lean724`) or full profile URL (`https://github.com/Lean724`) and an optional Personal Access Token (PAT).
- **Efficient GraphQL + REST Collector:**
  - **With a token:** Paginated GraphQL queries fetch profile, commits, stars, forks, watchers, PRs (open / merged / closed / total), issues (open / closed / total), discussions, releases, and per-asset download counts in minimal requests. Optionally enriches repositories with **GitHub Actions** health and **14-day Traffic** statistics (degrades gracefully if the token lacks push/admin permissions).
  - **Without a token:** Automatic public REST fallback (60 req/h limit; private repos, PR/Issue totals, Discussions, and Traffic require a token).
- **Device-per-Repository Model (Option B):**
  - **Account Device (`GitHub: <user>`):** `Overview`, `Repositories`, `Total downloads`, `Total stars`, `Total forks`, `Total commits`, `Open pull requests`, `Open issues`, `Followers`, `API rate limit remaining` (diagnostic), and a `Refresh` button.
  - **Repository Device (`<user>/<repo>`):**
    - Enabled by default: `Overview` (with all flat attributes + `releases_downloads`), `Commits`, `Downloads`, `Stars`, `Open pull requests`, `Open issues`, `Actions status` (when enabled), and `Views (14d)` (when enabled).
    - Disabled by default (enable individually for long-term statistics/graphs): `Merged PRs`, `Closed PRs`, `Total PRs`, `Closed issues`, `Total issues`, `Forks`, `Watchers`, `Releases`, `Open discussions`, `Actions success rate`, `Unique visitors (14d)`, `Clones (14d)`, `Unique cloners (14d)`.
- **Configurable Options (`OptionsFlow`):**
  - Polling interval in hours (**24 h default**, configurable 1–168 h) plus instant `github_stats.refresh` service and `Refresh` button.
  - Toggle private repositories, GitHub Actions, and 14-day Traffic.
  - Exclude forks, exclude archived repos, or track only a comma-separated allowlist of repositories.
  - Automatic cleanup of stale repository devices when excluded or removed.
- **Bundled Lovelace Card (`github-sankey-card`):**
  - Automatically registered at `/github_stats/github-sankey-card.js`.
  - Visualizes **Total Downloads → Repositories → Release Versions** (or 2-column mode).
  - Full `ha-form` visual editor, hover highlights, container-query responsiveness, Home Assistant Sections `getGridOptions()`, and standard `tap_action` / `double_tap_action` / `hold_action` support.
- **10 Languages Included:** `en`, `es`, `zh-Hans`, `de`, `it`, `fr`, `pt`, `ru`, `pl`, `nl`.

## Installation

### Via HACS (Custom Repository)

1. Open **HACS → Integrations → ⋮ → Custom repositories**.
2. Add this repository URL with category **Integration**.
3. Install **GitHub Stats** and restart Home Assistant.
4. Go to **Settings → Devices & Services → Add Integration → GitHub Stats**.

### Manual

Copy `custom_components/github_stats` into your Home Assistant `config/custom_components/` directory and restart Home Assistant.

## Bundled Card: GitHub Sankey

![GitHub Sankey Card](images/github-sankey-card.jpg)

Add it from the dashboard card picker (**GitHub Sankey**) or with YAML:

```yaml
type: custom:github-sankey-card
entity: sensor.github_lean724_overview
title: GitHub Downloads
levels: 3 # 2 = Total → Repositories, 3 = Total → Repositories → Versions
hide_zero_downloads: true
max_repos: 8
max_releases_per_repo: 4
color_scheme: github
# Optional repository filtering:
repositories: [] # Leave empty to include all repositories
exclude_repositories: []
```

### Card Options

- `levels`: `2` (**Total → Repositories**) or `3` (**Total → Repositories → Versions**, default). Also supports legacy `show_versions: false`.
- `repositories`: Optional allowlist of repository names (array or comma-separated string) to show only specific repositories.
- `exclude_repositories`: Optional blocklist of repository names to hide from the diagram.
- `hide_zero_downloads`: Hide repositories with `0` release downloads (default `true`).
- `max_repos` / `max_releases_per_repo`: Group remaining repositories or versions into **Other**.
- `color_scheme`: `github`, `ocean`, `vibrant`, or `monochrome`.

## Example Dashboards (No Custom Card Required)

### Native Markdown Table

```yaml
type: markdown
title: GitHub Repositories
content: |
  | Repo | Downloads | Stars | Commits | Open PRs | Open Issues |
  |---|---:|---:|---:|---:|---:|
  {% for s in states.sensor
     | selectattr('attributes.username', 'defined')
     | selectattr('attributes.repository', 'defined')
     | selectattr('attributes.downloads', 'defined')
     | sort(attribute='attributes.downloads', reverse=true) -%}
  | [{{ s.attributes.repository }}]({{ s.attributes.url }}) | {{ s.attributes.downloads }} | {{ s.attributes.stars }} | {{ s.attributes.commits }} | {{ s.attributes.prs_open }} | {{ s.attributes.issues_open }} |
  {% endfor %}
```

### `flex-table-card` + `auto-entities` (HACS)

```yaml
type: custom:auto-entities
filter:
  include:
    - attributes:
        username: Lean724
        repository: "*"
        downloads: "*"
card:
  type: custom:flex-table-card
  title: GitHub Repositories
  sort_by: downloads-
  columns:
    - name: Repo
      data: repository
    - name: Downloads
      data: downloads
    - name: Stars
      data: stars
    - name: Commits
      data: commits
    - name: Open PRs
      data: prs_open
    - name: Open Issues
      data: issues_open
    - name: Actions
      data: actions_status
```

## Service: `github_stats.refresh`

```yaml
service: github_stats.refresh
data: {} # Optional: entry_id to refresh a single account
```

## Development & Testing

```bash
# Backend tests
pip install -r requirements-test.txt
pytest -v

# Frontend card build & verification
cd frontend
npm install
npm run typecheck
npm run build
npm test
```

## License

MIT License
