# GitHub Stats for Home Assistant

[![HACS](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)
[![GitHub Release](https://img.shields.io/github/v/release/Lean724/ha-github-stats)](https://github.com/Lean724/ha-github-stats/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Turn your Home Assistant dashboard into a live command center for your GitHub repositories. Track downloads, stars, commits, pull requests, issues, Actions health, and 14-day traffic — all automatically discovered from a single GitHub username.

![GitHub Sankey Card](images/github-sankey-card.jpg)

## Why GitHub Stats?

- **Zero manual repo-by-repo setup:** Enter your GitHub username (or profile URL) once and every repository is automatically added as its own device.
- **Built for open-source maintainers & creators:** Track release downloads per version, stars, forks, commits, open PRs & issues, GitHub Actions status, and 14-day views/clones in one place.
- **Includes the GitHub Sankey card:** Visualize where your downloads come from — from **Account Total → Repositories → Release Versions** — right out of the box, with a full visual editor.
- **Clean by default, deep when you need it:** Essential sensors are ready immediately, while extra historical metrics stay tucked away until you enable them.
- **Automation-ready:** Trigger notifications when you get a new star, a workflow fails, a PR opens, or a release hits a download milestone.
- **10 languages supported:** English, Español, 简体中文, Deutsch, Italiano, Français, Português, Русский, Polski, and Nederlands.

---

## Included Dashboard Card: GitHub Sankey

No separate install required — **GitHub Sankey** is automatically added to your Home Assistant card picker.

- **Choose your depth:** Switch between **2 levels** (*Total → Repositories*) or **3 levels** (*Total → Repositories → Versions*).
- **Filter what matters:** Focus on specific repositories or hide ones you don't want to display directly from the visual editor.
- **Interactive:** Hover any flow for exact download counts and percentages, or tap a repository to open its details.

```yaml
type: custom:github-sankey-card
entity: sensor.github_lean724_overview
title: GitHub Downloads
levels: 3 # 2 = Total → Repositories | 3 = Total → Repositories → Versions
color_scheme: github # github, ocean, vibrant, monochrome
max_repos: 8
max_releases_per_repo: 4
```

---

## What You Get in Home Assistant

### Account Summary Device
Track your overall GitHub footprint at a glance:
- **Totals:** Repositories, Downloads, Stars, Forks, Commits, Open PRs, Open Issues, Followers
- **Instant Refresh button** (plus `github_stats.refresh` action for automations)

### One Device per Repository
Every repository gets its own organized device with:
- **Ready out of the box:** Overview, Downloads (with per-release breakdown), Commits, Stars, Open PRs, Open Issues, GitHub Actions status, and 14-day Views.
- **Optional extra sensors** (enable any time in Home Assistant): Merged/Closed/Total PRs, Closed/Total Issues, Forks, Watchers, Releases, Open Discussions, Actions success rate, Unique visitors, Clones, and Unique cloners.

---

## Quick Setup

### 1. Install via HACS
1. Open **HACS → Integrations**.
2. Search for **GitHub Stats** *(or add `https://github.com/Lean724/ha-github-stats` as a custom repository while pending inclusion)*.
3. Install and restart Home Assistant.

### 2. Connect Your Account
1. Go to **Settings → Devices & Services → Add Integration**.
2. Search for **GitHub Stats**.
3. Enter your **GitHub username or profile URL** (e.g. `Lean724` or `https://github.com/Lean724`).
4. *(Recommended)* Paste a **GitHub Personal Access Token** to unlock higher API limits, full PR/issue totals, private repositories, and 14-day traffic stats.

### 3. Customize Anytime
From the integration's **Configure** menu you can adjust:
- Refresh interval (**24 hours** by default, customizable from 1 to 168 hours)
- Private repositories, GitHub Actions, and 14-day Traffic toggles
- Exclude forks, exclude archived repos, or track only specific repositories

---

## Automation Ideas

- **Workflow failure alert:** Notify your phone when a repository's `Actions status` changes to `failure`.
- **Release milestone:** Celebrate when `Total downloads` crosses 500, 1,000, or 10,000.
- **Community pulse:** Send a daily summary of `Open pull requests` and `Open issues` across all your projects.

---

## Bonus Dashboard Snippets

<details>
<summary>Native Markdown Repository Table (no extra cards needed)</summary>

```yaml
type: markdown
title: GitHub Repositories
content: |
  | Repository | Downloads | Stars | Commits | Open PRs | Open Issues |
  |---|---:|---:|---:|---:|---:|
  {% for s in states.sensor
     | selectattr('attributes.username', 'defined')
     | selectattr('attributes.repository', 'defined')
     | selectattr('attributes.downloads', 'defined')
     | sort(attribute='attributes.downloads', reverse=true) -%}
  | [{{ s.attributes.repository }}]({{ s.attributes.url }}) | {{ s.attributes.downloads }} | {{ s.attributes.stars }} | {{ s.attributes.commits }} | {{ s.attributes.prs_open }} | {{ s.attributes.issues_open }} |
  {% endfor %}
```

</details>

<details>
<summary>Sortable Table with flex-table-card + auto-entities (HACS)</summary>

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

</details>

## License

MIT License — see [LICENSE](LICENSE).
