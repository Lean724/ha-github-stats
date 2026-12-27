import type {
  ColorScheme,
  HomeAssistant,
  NormalizedConfig,
  ReleaseDownloadEntry,
  RepoDownloadEntry,
} from './types.js';

export type SankeyColumn = 0 | 1 | 2;

export interface SankeyNode {
  id: string;
  label: string;
  sublabel?: string;
  column: SankeyColumn;
  value: number;
  percentage: number;
  x: number;
  y: number;
  width: number;
  height: number;
  color: string;
  entityId?: string;
  isOther?: boolean;
}

export interface SankeyLink {
  id: string;
  sourceId: string;
  targetId: string;
  sourceLabel: string;
  targetLabel: string;
  value: number;
  percentage: number;
  path: string;
  color: string;
}

export interface SankeyLayoutResult {
  width: number;
  height: number;
  totalDownloads: number;
  columns: number;
  nodes: SankeyNode[];
  links: SankeyLink[];
}

const PALETTES: Record<ColorScheme, { root: string; series: string[]; other: string }> = {
  github: {
    root: '#2f81f7',
    series: [
      '#3fb950',
      '#a371f7',
      '#f78166',
      '#d29922',
      '#58a6ff',
      '#db61a2',
      '#39c5cf',
      '#8b949e',
    ],
    other: '#6e7681',
  },
  ocean: {
    root: '#0284c7',
    series: [
      '#06b6d4',
      '#14b8a6',
      '#0ea5e9',
      '#3b82f6',
      '#6366f1',
      '#22d3ee',
      '#2dd4bf',
      '#60a5fa',
    ],
    other: '#64748b',
  },
  vibrant: {
    root: '#6366f1',
    series: [
      '#ec4899',
      '#f59e0b',
      '#10b981',
      '#3b82f6',
      '#8b5cf6',
      '#ef4444',
      '#14b8a6',
      '#f97316',
    ],
    other: '#71717a',
  },
  monochrome: {
    root: '#374151',
    series: [
      '#4b5563',
      '#6b7280',
      '#1f2937',
      '#9ca3af',
      '#52525b',
      '#71717a',
      '#3f3f46',
      '#a1a1aa',
    ],
    other: '#9ca3af',
  },
};

export function toFiniteNumber(raw: unknown): number | null {
  if (raw === null || raw === undefined) return null;
  if (typeof raw === 'number') return Number.isFinite(raw) ? raw : null;
  const text = String(raw).trim();
  if (
    text === '' ||
    text.toLowerCase() === 'unavailable' ||
    text.toLowerCase() === 'unknown'
  ) {
    return null;
  }
  const num = Number(text);
  return Number.isFinite(num) ? num : null;
}

export function discoverRepoEntries(
  hass: HomeAssistant,
  accountEntityId: string
): { username: string | null; accountTotal: number; repos: RepoDownloadEntry[] } {
  const accountState = hass.states[accountEntityId];
  if (!accountState) {
    return { username: null, accountTotal: 0, repos: [] };
  }

  const attrs = accountState.attributes || {};
  const username =
    typeof attrs.username === 'string' && attrs.username.trim()
      ? attrs.username.trim()
      : null;

  const accountTotalAttr = toFiniteNumber(attrs.total_downloads);
  const accountStateVal = toFiniteNumber(accountState.state);
  const fallbackAccountTotal = accountTotalAttr ?? accountStateVal ?? 0;

  if (!username) {
    return { username: null, accountTotal: fallbackAccountTotal, repos: [] };
  }

  const targetUser = username.toLowerCase();
  const byRepo = new Map<string, RepoDownloadEntry>();

  for (const [entityId, stateObj] of Object.entries(hass.states)) {
    if (!entityId.startsWith('sensor.')) continue;
    const sAttrs = stateObj.attributes || {};
    const entityUser =
      typeof sAttrs.username === 'string' ? sAttrs.username.trim().toLowerCase() : '';
    const repoName =
      typeof sAttrs.repository === 'string' ? sAttrs.repository.trim() : '';
    if (!repoName || entityUser !== targetUser) continue;

    // Prefer the overview sensor (has 'downloads' attr) over downloads sensor if both exist
    const isOverview = 'downloads' in sAttrs;
    const key = repoName.toLowerCase();
    const existing = byRepo.get(key);
    if (existing && !isOverview) continue;

    const dl = isOverview
      ? toFiniteNumber(sAttrs.downloads) ?? toFiniteNumber(stateObj.state) ?? 0
      : toFiniteNumber(stateObj.state) ?? 0;

    const rawReleases = Array.isArray(sAttrs.releases_downloads)
      ? sAttrs.releases_downloads
      : [];
    const releases: ReleaseDownloadEntry[] = [];
    for (const item of rawReleases) {
      if (!item || typeof item !== 'object') continue;
      const obj = item as Record<string, unknown>;
      const tag = typeof obj.tag === 'string' ? obj.tag.trim() : '';
      const count = toFiniteNumber(obj.downloads) ?? 0;
      if (!tag || count < 0) continue;
      releases.push({
        tag,
        name: typeof obj.name === 'string' ? obj.name : tag,
        downloads: count,
        published_at: typeof obj.published_at === 'string' ? obj.published_at : undefined,
        is_prerelease: Boolean(obj.is_prerelease),
        is_other: Boolean(obj.is_other),
      });
    }

    byRepo.set(key, {
      repoName,
      fullName: typeof sAttrs.full_name === 'string' ? sAttrs.full_name : `${username}/${repoName}`,
      entityId,
      downloads: Math.max(0, dl),
      releases,
    });
  }

  const repos = Array.from(byRepo.values()).sort((a, b) => {
    if (b.downloads !== a.downloads) return b.downloads - a.downloads;
    return a.repoName.localeCompare(b.repoName);
  });

  const computedTotal = repos.reduce((sum, r) => sum + r.downloads, 0);
  return {
    username,
    accountTotal: computedTotal > 0 ? computedTotal : fallbackAccountTotal,
    repos,
  };
}

function buildRibbonPath(
  x0: number,
  y0Top: number,
  y0Bottom: number,
  x1: number,
  y1Top: number,
  y1Bottom: number
): string {
  const cpOffset = (x1 - x0) * 0.45;
  const cx0 = x0 + cpOffset;
  const cx1 = x1 - cpOffset;
  return [
    `M ${x0.toFixed(1)} ${y0Top.toFixed(1)}`,
    `C ${cx0.toFixed(1)} ${y0Top.toFixed(1)}, ${cx1.toFixed(1)} ${y1Top.toFixed(1)}, ${x1.toFixed(1)} ${y1Top.toFixed(1)}`,
    `L ${x1.toFixed(1)} ${y1Bottom.toFixed(1)}`,
    `C ${cx1.toFixed(1)} ${y1Bottom.toFixed(1)}, ${cx0.toFixed(1)} ${y0Bottom.toFixed(1)}, ${x0.toFixed(1)} ${y0Bottom.toFixed(1)}`,
    'Z',
  ].join(' ');
}

function roundPercent(value: number, total: number): number {
  if (total <= 0) return 0;
  return Math.round((value / total) * 1000) / 10;
}

export function buildSankeyLayout(
  reposInput: RepoDownloadEntry[],
  config: NormalizedConfig,
  labels: { totalLabel: string; otherLabel: string }
): SankeyLayoutResult {
  const width = 760;
  const nodeWidth = 16;
  const padTop = 18;
  const padBottom = 18;
  const nodeGap = 10;
  const palette = PALETTES[config.color_scheme] ?? PALETTES.github;

  const includeSet = new Set(config.repositories.map((r) => r.toLowerCase()));
  const excludeSet = new Set(config.exclude_repositories.map((r) => r.toLowerCase()));

  let scopedRepos = reposInput;
  if (includeSet.size > 0) {
    scopedRepos = scopedRepos.filter((r) => includeSet.has(r.repoName.toLowerCase()));
  }
  if (excludeSet.size > 0) {
    scopedRepos = scopedRepos.filter((r) => !excludeSet.has(r.repoName.toLowerCase()));
  }

  const filtered = config.hide_zero_downloads
    ? scopedRepos.filter((r) => r.downloads > 0)
    : scopedRepos.filter((r) => r.downloads >= 0);

  const positiveRepos = filtered.filter((r) => r.downloads > 0);
  const totalDownloads = positiveRepos.reduce((sum, r) => sum + r.downloads, 0);

  const wantsVersions = config.levels === 3;

  if (totalDownloads <= 0 || positiveRepos.length === 0) {
    return {
      width,
      height: 220,
      totalDownloads: 0,
      columns: wantsVersions ? 3 : 2,
      nodes: [],
      links: [],
    };
  }

  // Group repositories beyond max_repos into "Other"
  const sortedRepos = [...positiveRepos].sort((a, b) => b.downloads - a.downloads);
  interface GroupedRepo {
    id: string;
    label: string;
    entityId?: string;
    downloads: number;
    color: string;
    isOther: boolean;
    releases: { id: string; label: string; downloads: number; isOther: boolean }[];
  }

  const groupedRepos: GroupedRepo[] = [];
  const headRepos = sortedRepos.slice(0, config.max_repos);
  const tailRepos = sortedRepos.slice(config.max_repos);

  headRepos.forEach((repo, idx) => {
    const rels = repo.releases
      .filter((r) => r.downloads > 0 && !r.is_other)
      .sort((a, b) => b.downloads - a.downloads);
    const otherPreAggregated = repo.releases
      .filter((r) => r.is_other && r.downloads > 0)
      .reduce((sum, r) => sum + r.downloads, 0);

    const groupedRels: { id: string; label: string; downloads: number; isOther: boolean }[] = [];
    const relLimit = config.max_releases_per_repo;
    const headRels = rels.slice(0, relLimit);
    const tailRels = rels.slice(relLimit);

    headRels.forEach((rel, rIdx) => {
      groupedRels.push({
        id: `rel:${repo.repoName}:${rIdx}:${rel.tag}`,
        label: rel.tag,
        downloads: rel.downloads,
        isOther: false,
      });
    });

    const tailRelSum = tailRels.reduce((sum, r) => sum + r.downloads, 0) + otherPreAggregated;
    const assignedSum = groupedRels.reduce((sum, r) => sum + r.downloads, 0);
    const missingSum = Math.max(0, repo.downloads - assignedSum);
    const otherRelSum = Math.max(tailRelSum, missingSum);

    if (otherRelSum > 0) {
      groupedRels.push({
        id: `rel:${repo.repoName}:other`,
        label: labels.otherLabel,
        downloads: otherRelSum,
        isOther: true,
      });
    }

    groupedRepos.push({
      id: `repo:${repo.repoName}`,
      label: repo.repoName,
      entityId: repo.entityId,
      downloads: repo.downloads,
      color: palette.series[idx % palette.series.length],
      isOther: false,
      releases: groupedRels,
    });
  });

  if (tailRepos.length > 0) {
    const otherDl = tailRepos.reduce((sum, r) => sum + r.downloads, 0);
    if (otherDl > 0) {
      groupedRepos.push({
        id: 'repo:__other__',
        label: `${labels.otherLabel} (${tailRepos.length})`,
        downloads: otherDl,
        color: palette.other,
        isOther: true,
        releases: wantsVersions
          ? [
              {
                id: 'rel:__other__:other',
                label: labels.otherLabel,
                downloads: otherDl,
                isOther: true,
              },
            ]
          : [],
      });
    }
  }

  const showVersions =
    wantsVersions && groupedRepos.some((r) => r.releases.length > 0);
  const columns = showVersions ? 3 : 2;

  const totalReleaseCount = showVersions
    ? groupedRepos.reduce((sum, r) => sum + r.releases.length, 0)
    : 0;

  const maxNodesInCol = Math.max(groupedRepos.length, totalReleaseCount, 1);
  const minFlowHeight = Math.max(180, maxNodesInCol * 22);
  const height = Math.min(540, Math.max(240, minFlowHeight + padTop + padBottom));
  const usableHeight = height - padTop - padBottom;

  const col0X = 12;
  const col1X = showVersions ? Math.round(width * 0.42) : width - nodeWidth - 150;
  const col2X = width - nodeWidth - 140;

  // Compute vertical scale accounting for gaps in the tallest column
  const maxGaps = Math.max(
    groupedRepos.length - 1,
    totalReleaseCount - 1,
    0
  );
  const effectiveGap =
    maxGaps > 0 ? Math.min(nodeGap, Math.floor((usableHeight * 0.42) / maxGaps)) : 0;
  const releaseGap =
    totalReleaseCount > 1
      ? Math.min(6, Math.floor((usableHeight * 0.4) / (totalReleaseCount - 1)))
      : 0;

  const repoScale =
    (usableHeight - Math.max(0, groupedRepos.length - 1) * effectiveGap) / totalDownloads;
  const totalRelSumAll = groupedRepos.reduce(
    (s, r) => s + r.releases.reduce((rs, rel) => rs + rel.downloads, 0),
    0
  );
  const relScale =
    showVersions && totalRelSumAll > 0
      ? (usableHeight - Math.max(0, totalReleaseCount - 1) * releaseGap) / totalRelSumAll
      : 0;

  const rootHeight = Math.max(24, Math.min(usableHeight, totalDownloads * repoScale));
  const rootY = padTop + (usableHeight - rootHeight) / 2;

  const nodes: SankeyNode[] = [];
  const links: SankeyLink[] = [];

  const rootNode: SankeyNode = {
    id: 'root',
    label: labels.totalLabel,
    column: 0,
    value: totalDownloads,
    percentage: 100,
    x: col0X,
    y: rootY,
    width: nodeWidth,
    height: rootHeight,
    color: palette.root,
  };
  nodes.push(rootNode);

  // Place repository nodes (column 1)
  const repoTotalHeight =
    groupedRepos.reduce((sum, r) => sum + Math.max(4, r.downloads * repoScale), 0) +
    Math.max(0, groupedRepos.length - 1) * effectiveGap;
  let repoCursorY = padTop + Math.max(0, (usableHeight - repoTotalHeight) / 2);
  let rootCursorY = rootNode.y;

  // Place release nodes (column 2) if shown
  const relTotalHeight = showVersions
    ? groupedRepos.reduce(
        (sum, r) =>
          sum + r.releases.reduce((rs, rel) => rs + Math.max(3, rel.downloads * relScale), 0),
        0
      ) +
      Math.max(0, totalReleaseCount - 1) * releaseGap
    : 0;
  let relCursorY = padTop + Math.max(0, (usableHeight - relTotalHeight) / 2);

  for (const repo of groupedRepos) {
    const rHeight = Math.max(4, repo.downloads * repoScale);
    const repoNode: SankeyNode = {
      id: repo.id,
      label: repo.label,
      column: 1,
      value: repo.downloads,
      percentage: roundPercent(repo.downloads, totalDownloads),
      x: col1X,
      y: repoCursorY,
      width: nodeWidth,
      height: rHeight,
      color: repo.color,
      entityId: repo.entityId,
      isOther: repo.isOther,
    };
    nodes.push(repoNode);

    const rootSliceH = (repo.downloads / totalDownloads) * rootNode.height;
    links.push({
      id: `link:root->${repo.id}`,
      sourceId: 'root',
      targetId: repo.id,
      sourceLabel: rootNode.label,
      targetLabel: repoNode.label,
      value: repo.downloads,
      percentage: roundPercent(repo.downloads, totalDownloads),
      path: buildRibbonPath(
        rootNode.x + rootNode.width,
        rootCursorY,
        rootCursorY + rootSliceH,
        repoNode.x,
        repoNode.y,
        repoNode.y + repoNode.height
      ),
      color: repo.color,
    });
    rootCursorY += rootSliceH;

    if (showVersions && repo.releases.length > 0) {
      const repoRelSum = repo.releases.reduce((sum, rel) => sum + rel.downloads, 0);
      let repoOutCursorY = repoNode.y;

      for (const rel of repo.releases) {
        const relH = Math.max(3, rel.downloads * relScale);
        const relColor = rel.isOther ? palette.other : repo.color;
        const relNode: SankeyNode = {
          id: rel.id,
          label: rel.label,
          sublabel: repo.label,
          column: 2,
          value: rel.downloads,
          percentage: roundPercent(rel.downloads, totalDownloads),
          x: col2X,
          y: relCursorY,
          width: nodeWidth,
          height: relH,
          color: relColor,
          isOther: rel.isOther,
        };
        nodes.push(relNode);

        const repoSliceH =
          repoRelSum > 0 ? (rel.downloads / repoRelSum) * repoNode.height : 0;

        links.push({
          id: `link:${repo.id}->${rel.id}`,
          sourceId: repo.id,
          targetId: rel.id,
          sourceLabel: repoNode.label,
          targetLabel: relNode.label,
          value: rel.downloads,
          percentage: roundPercent(rel.downloads, totalDownloads),
          path: buildRibbonPath(
            repoNode.x + repoNode.width,
            repoOutCursorY,
            repoOutCursorY + repoSliceH,
            relNode.x,
            relNode.y,
            relNode.y + relNode.height
          ),
          color: relColor,
        });

        repoOutCursorY += repoSliceH;
        relCursorY += relH + releaseGap;
      }
    }

    repoCursorY += rHeight + effectiveGap;
  }

  return {
    width,
    height,
    totalDownloads,
    columns,
    nodes,
    links,
  };
}
