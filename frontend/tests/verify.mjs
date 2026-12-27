import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:path';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { pathToFileURL } from 'node:url';

const ROOT = path.resolve(import.meta.dirname, '..');
const DIST_BUNDLE = path.join(ROOT, 'dist', 'github-sankey-card.js');
const INTEGRATION_BUNDLE = path.resolve(
  ROOT,
  '..',
  'custom_components',
  'github_stats',
  'frontend',
  'github-sankey-card.js'
);

// 1. Verify bundle exists and matches the integration copy byte-for-byte
assert.ok(fs.existsSync(DIST_BUNDLE), `Missing dist bundle: ${DIST_BUNDLE}`);
assert.ok(
  fs.existsSync(INTEGRATION_BUNDLE),
  `Missing integration bundle: ${INTEGRATION_BUNDLE}`
);
const distBytes = fs.readFileSync(DIST_BUNDLE);
const intBytes = fs.readFileSync(INTEGRATION_BUNDLE);
assert.ok(distBytes.length > 0, 'Bundle is empty');
assert.ok(
  distBytes.equals(intBytes),
  'Integration bundle does not match dist/github-sankey-card.js'
);

// 2. Compile pure TS modules into temp dir for Node assertions
const TMP_DIR = path.join(ROOT, '.verify-tmp');
fs.rmSync(TMP_DIR, { recursive: true, force: true });
fs.mkdirSync(TMP_DIR, { recursive: true });

try {
  const tscBin = path.join(ROOT, 'node_modules', 'typescript', 'bin', 'tsc');
  execFileSync(
    process.execPath,
    [
      tscBin,
      '--outDir',
      TMP_DIR,
      '--module',
      'ESNext',
      '--target',
      'ES2022',
      '--moduleResolution',
      'bundler',
      '--strict',
      '--skipLibCheck',
      '--esModuleInterop',
      path.join(ROOT, 'src', 'types.ts'),
      path.join(ROOT, 'src', 'sankey-layout.ts'),
      path.join(ROOT, 'src', 'action-gesture-controller.ts'),
      path.join(ROOT, 'src', 'localize', 'localize.ts'),
    ],
    { stdio: 'inherit' }
  );

  // Add minimal package.json so Node treats temp output as ESM
  fs.writeFileSync(path.join(TMP_DIR, 'package.json'), JSON.stringify({ type: 'module' }));

  const typesMod = await import(pathToFileURL(path.join(TMP_DIR, 'types.js')).href);
  const layoutMod = await import(pathToFileURL(path.join(TMP_DIR, 'sankey-layout.js')).href);
  const actionMod = await import(
    pathToFileURL(path.join(TMP_DIR, 'action-gesture-controller.js')).href
  );
  const i18nMod = await import(
    pathToFileURL(path.join(TMP_DIR, 'localize', 'localize.js')).href
  );

  // 3. Verify 10-language i18n parity
  function collectNestedKeys(obj, prefix = '') {
    const keys = [];
    for (const [k, v] of Object.entries(obj)) {
      const p = prefix ? `${prefix}.${k}` : k;
      if (v && typeof v === 'object' && !Array.isArray(v)) {
        keys.push(...collectNestedKeys(v, p));
      } else {
        keys.push(p);
      }
    }
    return keys.sort();
  }

  const expectedLangs = ['en', 'es', 'zh-Hans', 'de', 'it', 'fr', 'pt', 'ru', 'pl', 'nl'];
  assert.deepEqual([...i18nMod.SUPPORTED_LANGUAGES], expectedLangs);
  const baseKeys = collectNestedKeys(i18nMod.TRANSLATIONS.en);

  for (const lang of expectedLangs) {
    assert.deepEqual(
      collectNestedKeys(i18nMod.TRANSLATIONS[lang]),
      baseKeys,
      `Key mismatch in ${lang}`
    );
    for (const key of baseKeys) {
      const val = i18nMod.localize(key, lang);
      assert.ok(typeof val === 'string' && val.trim().length > 0, `Empty key ${lang}.${key}`);
    }
  }

  // Regional language resolution
  assert.equal(i18nMod.resolveLanguage('es-AR'), 'es');
  assert.equal(i18nMod.resolveLanguage('pt-BR'), 'pt');
  assert.equal(i18nMod.resolveLanguage('zh-CN'), 'zh-Hans');
  assert.equal(i18nMod.resolveLanguage('xx-UNKNOWN'), 'en');
  assert.equal(i18nMod.toIntlLocale('zh-Hans'), 'zh-CN');

  // 4. Verify action helpers
  assert.equal(
    actionMod.hasAnyAction({
      tap_action: { action: 'none' },
      double_tap_action: { action: 'none' },
      hold_action: { action: 'none' },
    }),
    false
  );
  assert.equal(
    actionMod.hasAnyAction({
      tap_action: { action: 'more-info' },
    }),
    true
  );

  // 5. Verify entity discovery & Sankey layout math (3 columns + Other grouping)
  const fakeHass = {
    states: {
      'sensor.github_lean724_overview': {
        entity_id: 'sensor.github_lean724_overview',
        state: '1000',
        attributes: {
          username: 'Lean724',
          total_downloads: 1000,
          repositories_downloads: [],
        },
      },
      'sensor.lean724_repo_a_overview': {
        entity_id: 'sensor.lean724_repo_a_overview',
        state: '600',
        attributes: {
          username: 'Lean724',
          repository: 'repo-a',
          downloads: 600,
          releases_downloads: [
            { tag: 'v2.0', downloads: 350 },
            { tag: 'v1.5', downloads: 150 },
            { tag: 'v1.0', downloads: 100 },
          ],
        },
      },
      'sensor.lean724_repo_b_overview': {
        entity_id: 'sensor.lean724_repo_b_overview',
        state: '300',
        attributes: {
          username: 'Lean724',
          repository: 'repo-b',
          downloads: 300,
          releases_downloads: [{ tag: 'v1.0', downloads: 300 }],
        },
      },
      'sensor.lean724_repo_c_overview': {
        entity_id: 'sensor.lean724_repo_c_overview',
        state: '100',
        attributes: {
          username: 'Lean724',
          repository: 'repo-c',
          downloads: 100,
          releases_downloads: [{ tag: 'v0.1', downloads: 100 }],
        },
      },
    },
  };

  const discovered = layoutMod.discoverRepoEntries(fakeHass, 'sensor.github_lean724_overview');
  assert.equal(discovered.username, 'Lean724');
  assert.equal(discovered.repos.length, 3);
  assert.equal(discovered.repos[0].repoName, 'repo-a');

  const cfg = typesMod.normalizeConfig({
    type: 'custom:github-sankey-card',
    entity: 'sensor.github_lean724_overview',
    show_versions: true,
    max_repos: 2,
    max_releases_per_repo: 2,
  });
  const layout = layoutMod.buildSankeyLayout(discovered.repos, cfg, {
    totalLabel: 'Total downloads',
    otherLabel: 'Other',
  });

  assert.equal(layout.columns, 3);
  assert.equal(layout.totalDownloads, 1000);
  const col1 = layout.nodes.filter((n) => n.column === 1);
  assert.equal(col1.length, 3); // repo-a, repo-b, Other (1)
  assert.ok(col1.some((n) => n.isOther && n.value === 100));

  const repoARels = layout.nodes.filter((n) => n.column === 2 && n.sublabel === 'repo-a');
  assert.equal(repoARels.length, 3); // v2.0, v1.5, Other (100)
  assert.equal(
    repoARels.reduce((s, n) => s + n.value, 0),
    600
  );

  // 2-column mode via legacy show_versions: false
  const cfg2 = typesMod.normalizeConfig({
    type: 'custom:github-sankey-card',
    show_versions: false,
  });
  assert.equal(cfg2.levels, 2);
  const layout2 = layoutMod.buildSankeyLayout(discovered.repos, cfg2, {
    totalLabel: 'Total downloads',
    otherLabel: 'Other',
  });
  assert.equal(layout2.columns, 2);
  assert.equal(layout2.nodes.filter((n) => n.column === 2).length, 0);

  // Explicit levels: '2' string (from ha-form select)
  const cfgLevelStr = typesMod.normalizeConfig({
    type: 'custom:github-sankey-card',
    levels: '2',
  });
  assert.equal(cfgLevelStr.levels, 2);
  assert.equal(cfgLevelStr.show_versions, false);

  // Repository allowlist (comma-separated string & array)
  const cfgInclude = typesMod.normalizeConfig({
    type: 'custom:github-sankey-card',
    levels: 3,
    repositories: 'repo-a, Lean724/repo-c',
  });
  const layoutInclude = layoutMod.buildSankeyLayout(discovered.repos, cfgInclude, {
    totalLabel: 'Total downloads',
    otherLabel: 'Other',
  });
  assert.equal(layoutInclude.totalDownloads, 700);
  assert.deepEqual(
    layoutInclude.nodes.filter((n) => n.column === 1).map((n) => n.label),
    ['repo-a', 'repo-c']
  );

  // Repository exclude blocklist
  const cfgExclude = typesMod.normalizeConfig({
    type: 'custom:github-sankey-card',
    levels: 2,
    exclude_repositories: ['repo-a'],
  });
  const layoutExclude = layoutMod.buildSankeyLayout(discovered.repos, cfgExclude, {
    totalLabel: 'Total downloads',
    otherLabel: 'Other',
  });
  assert.equal(layoutExclude.totalDownloads, 400);
  assert.deepEqual(
    layoutExclude.nodes.filter((n) => n.column === 1).map((n) => n.label),
    ['repo-b', 'repo-c']
  );

  // Unavailable string guard
  assert.equal(layoutMod.toFiniteNumber('unavailable'), null);
  assert.equal(layoutMod.toFiniteNumber('unknown'), null);
  assert.equal(layoutMod.toFiniteNumber(''), null);
  assert.equal(layoutMod.toFiniteNumber('42'), 42);

  console.log('ALL_FRONTEND_CHECKS_PASSED');
} finally {
  fs.rmSync(TMP_DIR, { recursive: true, force: true });
}
