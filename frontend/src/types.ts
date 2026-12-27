export type ActionTrigger = 'tap' | 'double_tap' | 'hold';

export interface ActionConfig {
  action:
    | 'none'
    | 'more-info'
    | 'toggle'
    | 'navigate'
    | 'url'
    | 'perform-action'
    | 'call-service'
    | 'assist';
  navigation_path?: string;
  navigation_replace?: boolean;
  url_path?: string;
  confirmation?: boolean | { text?: string };
  perform_action?: string;
  service?: string;
  target?: Record<string, unknown>;
  data?: Record<string, unknown>;
}

export interface ActionTargetConfig {
  entity?: string;
  tap_action?: ActionConfig;
  double_tap_action?: ActionConfig;
  hold_action?: ActionConfig;
}

export type ColorScheme = 'github' | 'ocean' | 'vibrant' | 'monochrome';
export type SankeyLevels = 2 | 3;

export interface GitHubSankeyCardConfig {
  type: string;
  entity?: string;
  title?: string;
  levels?: SankeyLevels | string;
  show_versions?: boolean;
  repositories?: string[] | string;
  exclude_repositories?: string[] | string;
  hide_zero_downloads?: boolean;
  max_repos?: number;
  max_releases_per_repo?: number;
  color_scheme?: ColorScheme;
  tap_action?: ActionConfig;
  double_tap_action?: ActionConfig;
  hold_action?: ActionConfig;
  repo_tap_action?: ActionConfig;
  repo_double_tap_action?: ActionConfig;
  repo_hold_action?: ActionConfig;
}

export interface HassEntityState {
  entity_id: string;
  state: string;
  attributes: Record<string, unknown>;
  last_changed?: string;
  last_updated?: string;
}

export interface HomeAssistant {
  states: Record<string, HassEntityState>;
  language?: string;
  locale?: {
    language?: string;
  };
}

export interface ReleaseDownloadEntry {
  tag: string;
  name?: string;
  downloads: number;
  published_at?: string;
  is_prerelease?: boolean;
  is_other?: boolean;
}

export interface RepoDownloadEntry {
  repoName: string;
  fullName: string;
  entityId: string;
  downloads: number;
  releases: ReleaseDownloadEntry[];
}

export interface NormalizedConfig {
  type: string;
  entity?: string;
  title?: string;
  levels: SankeyLevels;
  show_versions: boolean;
  repositories: string[];
  exclude_repositories: string[];
  hide_zero_downloads: boolean;
  max_repos: number;
  max_releases_per_repo: number;
  color_scheme: ColorScheme;
  tap_action: ActionConfig;
  double_tap_action: ActionConfig;
  hold_action: ActionConfig;
  repo_tap_action: ActionConfig;
  repo_double_tap_action: ActionConfig;
  repo_hold_action: ActionConfig;
}

export const DEFAULT_MAX_REPOS = 8;
export const DEFAULT_MAX_RELEASES_PER_REPO = 4;

export function parseRepoList(raw?: string[] | string): string[] {
  if (!raw) return [];
  const items = Array.isArray(raw) ? raw : String(raw).split(/[,;\n]+/);
  const seen = new Set<string>();
  const result: string[] = [];
  for (const item of items) {
    let name = String(item ?? '').trim().toLowerCase();
    if (!name) continue;
    if (name.includes('/')) {
      name = name.split('/').pop()?.trim() ?? '';
    }
    if (name && !seen.has(name)) {
      seen.add(name);
      result.push(name);
    }
  }
  return result;
}

export function resolveLevels(config: {
  levels?: SankeyLevels | string;
  show_versions?: boolean;
}): SankeyLevels {
  if (config.levels !== undefined && config.levels !== null && String(config.levels).trim() !== '') {
    const parsed = Number(config.levels);
    if (parsed === 2) return 2;
    if (parsed === 3) return 3;
  }
  if (config.show_versions === false) return 2;
  return 3;
}

export function normalizeConfig(raw: GitHubSankeyCardConfig): NormalizedConfig {
  const validSchemes: ColorScheme[] = ['github', 'ocean', 'vibrant', 'monochrome'];
  const scheme = validSchemes.includes(raw.color_scheme as ColorScheme)
    ? (raw.color_scheme as ColorScheme)
    : 'github';

  const maxRepos = Number(raw.max_repos);
  const maxReleases = Number(raw.max_releases_per_repo);
  const levels = resolveLevels(raw);

  return {
    type: raw.type || 'custom:github-sankey-card',
    entity: raw.entity ? String(raw.entity).trim() : undefined,
    title: raw.title !== undefined && raw.title !== '' ? String(raw.title) : undefined,
    levels,
    show_versions: levels === 3,
    repositories: parseRepoList(raw.repositories),
    exclude_repositories: parseRepoList(raw.exclude_repositories),
    hide_zero_downloads: raw.hide_zero_downloads !== false,
    max_repos:
      Number.isFinite(maxRepos) && maxRepos >= 1
        ? Math.min(25, Math.round(maxRepos))
        : DEFAULT_MAX_REPOS,
    max_releases_per_repo:
      Number.isFinite(maxReleases) && maxReleases >= 1
        ? Math.min(12, Math.round(maxReleases))
        : DEFAULT_MAX_RELEASES_PER_REPO,
    color_scheme: scheme,
    tap_action: raw.tap_action ?? { action: 'none' },
    double_tap_action: raw.double_tap_action ?? { action: 'none' },
    hold_action: raw.hold_action ?? { action: 'none' },
    repo_tap_action: raw.repo_tap_action ?? { action: 'more-info' },
    repo_double_tap_action: raw.repo_double_tap_action ?? { action: 'none' },
    repo_hold_action: raw.repo_hold_action ?? { action: 'none' },
  };
}
