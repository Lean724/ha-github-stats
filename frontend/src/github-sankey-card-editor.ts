import { LitElement, html, type TemplateResult } from 'lit';
import { property, state } from 'lit/decorators.js';
import { localize } from './localize/localize.js';
import { discoverRepoEntries } from './sankey-layout.js';
import {
  parseRepoList,
  resolveLevels,
  type GitHubSankeyCardConfig,
  type HomeAssistant,
} from './types.js';

interface HaFormSchemaItem {
  name: string;
  selector?: Record<string, unknown>;
  type?: string;
  title?: string;
  schema?: HaFormSchemaItem[];
}

export class GitHubSankeyCardEditor extends LitElement {
  @property({ attribute: false }) public hass?: HomeAssistant;
  @state() private _config?: GitHubSankeyCardConfig;

  public setConfig(config: GitHubSankeyCardConfig): void {
    this._config = { ...config };
  }

  private get _lang(): string {
    return this.hass?.locale?.language ?? this.hass?.language ?? 'en';
  }

  private _computeLabel = (schema: HaFormSchemaItem): string => {
    const lang = this._lang;
    const map: Record<string, string> = {
      entity: 'editor.entity',
      title: 'editor.title',
      levels: 'editor.levels',
      hide_zero_downloads: 'editor.hide_zero_downloads',
      max_repos: 'editor.max_repos',
      max_releases_per_repo: 'editor.max_releases_per_repo',
      color_scheme: 'editor.color_scheme',
      repositories: 'editor.repositories',
      exclude_repositories: 'editor.exclude_repositories',
      tap_action: 'editor.tap_action',
      double_tap_action: 'editor.double_tap_action',
      hold_action: 'editor.hold_action',
      repo_tap_action: 'editor.repo_tap_action',
      repo_double_tap_action: 'editor.repo_double_tap_action',
      repo_hold_action: 'editor.repo_hold_action',
    };
    const key = map[schema.name];
    return key ? localize(key, lang) : schema.title ?? schema.name;
  };

  private _computeHelper = (schema: HaFormSchemaItem): string | undefined => {
    const lang = this._lang;
    if (schema.name === 'entity') return localize('editor.entity_helper', lang);
    if (schema.name === 'title') return localize('editor.title_helper', lang);
    if (schema.name === 'repositories') return localize('editor.repositories_helper', lang);
    if (schema.name === 'exclude_repositories') {
      return localize('editor.exclude_repositories_helper', lang);
    }
    return undefined;
  };

  private _getRepoOptions(): Array<{ value: string; label: string }> {
    if (!this.hass || !this._config?.entity) return [];
    const discovered = discoverRepoEntries(this.hass, this._config.entity);
    const seen = new Set<string>();
    const options: Array<{ value: string; label: string }> = [];
    for (const repo of discovered.repos) {
      const value = repo.repoName.toLowerCase();
      if (seen.has(value)) continue;
      seen.add(value);
      options.push({ value, label: repo.repoName });
    }
    // Preserve any currently configured repo names even if temporarily unavailable
    for (const name of [
      ...parseRepoList(this._config.repositories),
      ...parseRepoList(this._config.exclude_repositories),
    ]) {
      if (!seen.has(name)) {
        seen.add(name);
        options.push({ value: name, label: name });
      }
    }
    return options.sort((a, b) => a.label.localeCompare(b.label));
  }

  private _buildSchema(
    repoOptions: Array<{ value: string; label: string }>,
    currentLevels: '2' | '3'
  ): HaFormSchemaItem[] {
    const lang = this._lang;
    const filterSelector =
      repoOptions.length > 0
        ? { select: { multiple: true, mode: 'dropdown', options: repoOptions } }
        : { text: {} };

    const schema: HaFormSchemaItem[] = [
      {
        name: 'entity',
        selector: { entity: { domain: 'sensor' } },
      },
      {
        name: 'title',
        selector: { text: {} },
      },
      {
        name: 'levels',
        selector: {
          select: {
            mode: 'dropdown',
            options: [
              { value: '2', label: localize('editor.levels_2', lang) },
              { value: '3', label: localize('editor.levels_3', lang) },
            ],
          },
        },
      },
      {
        name: 'hide_zero_downloads',
        selector: { boolean: {} },
      },
      {
        name: 'max_repos',
        selector: { number: { min: 1, max: 25, mode: 'box' } },
      },
    ];

    if (currentLevels === '3') {
      schema.push({
        name: 'max_releases_per_repo',
        selector: { number: { min: 1, max: 12, mode: 'box' } },
      });
    }

    schema.push(
      {
        name: 'color_scheme',
        selector: {
          select: {
            mode: 'dropdown',
            options: [
              { value: 'github', label: localize('editor.scheme_github', lang) },
              { value: 'ocean', label: localize('editor.scheme_ocean', lang) },
              { value: 'vibrant', label: localize('editor.scheme_vibrant', lang) },
              { value: 'monochrome', label: localize('editor.scheme_monochrome', lang) },
            ],
          },
        },
      },
      {
        name: 'repo_filters',
        type: 'expandable',
        title: localize('editor.section_repo_filters', lang),
        schema: [
          { name: 'repositories', selector: filterSelector },
          { name: 'exclude_repositories', selector: filterSelector },
        ],
      },
      {
        name: 'card_actions',
        type: 'expandable',
        title: localize('editor.section_card_actions', lang),
        schema: [
          { name: 'tap_action', selector: { ui_action: { default_action: 'none' } } },
          { name: 'double_tap_action', selector: { ui_action: { default_action: 'none' } } },
          { name: 'hold_action', selector: { ui_action: { default_action: 'none' } } },
        ],
      },
      {
        name: 'repo_actions',
        type: 'expandable',
        title: localize('editor.section_repo_actions', lang),
        schema: [
          { name: 'repo_tap_action', selector: { ui_action: { default_action: 'more-info' } } },
          {
            name: 'repo_double_tap_action',
            selector: { ui_action: { default_action: 'none' } },
          },
          { name: 'repo_hold_action', selector: { ui_action: { default_action: 'none' } } },
        ],
      }
    );

    return schema;
  }

  private _valueChanged(ev: CustomEvent): void {
    ev.stopPropagation();
    if (!this._config || !this.hass) return;

    const value = (ev.detail?.value ?? {}) as Record<string, unknown>;
    const resolvedLevel = resolveLevels({
      levels: value.levels as 2 | 3 | string | undefined,
      show_versions: this._config.show_versions,
    });

    const updated: GitHubSankeyCardConfig = {
      ...this._config,
      ...value,
      type: this._config.type || 'custom:github-sankey-card',
      levels: resolvedLevel,
      show_versions: resolvedLevel === 3,
      repositories: parseRepoList(value.repositories as string[] | string | undefined),
      exclude_repositories: parseRepoList(
        value.exclude_repositories as string[] | string | undefined
      ),
    };

    if (value.max_repos !== undefined) {
      updated.max_repos = Number(value.max_repos);
    }
    if (value.max_releases_per_repo !== undefined) {
      updated.max_releases_per_repo = Number(value.max_releases_per_repo);
    }

    this._config = updated;
    this.dispatchEvent(
      new CustomEvent('config-changed', {
        detail: { config: updated },
        bubbles: true,
        composed: true,
      })
    );
  }

  protected render(): TemplateResult {
    if (!this.hass || !this._config) {
      return html``;
    }

    const repoOptions = this._getRepoOptions();
    const currentLevels: '2' | '3' = resolveLevels(this._config) === 2 ? '2' : '3';
    const hasRepoOptions = repoOptions.length > 0;
    const includeList = parseRepoList(this._config.repositories);
    const excludeList = parseRepoList(this._config.exclude_repositories);

    const formData: Record<string, unknown> = {
      entity: this._config.entity ?? '',
      title: this._config.title ?? '',
      levels: currentLevels,
      hide_zero_downloads: this._config.hide_zero_downloads !== false,
      max_repos: this._config.max_repos ?? 8,
      max_releases_per_repo: this._config.max_releases_per_repo ?? 4,
      color_scheme: this._config.color_scheme ?? 'github',
      repositories: hasRepoOptions ? includeList : includeList.join(', '),
      exclude_repositories: hasRepoOptions ? excludeList : excludeList.join(', '),
      tap_action: this._config.tap_action ?? { action: 'none' },
      double_tap_action: this._config.double_tap_action ?? { action: 'none' },
      hold_action: this._config.hold_action ?? { action: 'none' },
      repo_tap_action: this._config.repo_tap_action ?? { action: 'more-info' },
      repo_double_tap_action: this._config.repo_double_tap_action ?? { action: 'none' },
      repo_hold_action: this._config.repo_hold_action ?? { action: 'none' },
    };

    return html`
      <ha-form
        .hass=${this.hass}
        .data=${formData}
        .schema=${this._buildSchema(repoOptions, currentLevels)}
        .computeLabel=${this._computeLabel}
        .computeHelper=${this._computeHelper}
        @value-changed=${this._valueChanged}
      ></ha-form>
    `;
  }
}
