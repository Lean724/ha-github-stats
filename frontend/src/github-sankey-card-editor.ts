import { LitElement, html, type TemplateResult } from 'lit';
import { property, state } from 'lit/decorators.js';
import { localize } from './localize/localize.js';
import type { GitHubSankeyCardConfig, HomeAssistant } from './types.js';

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
      show_versions: 'editor.show_versions',
      hide_zero_downloads: 'editor.hide_zero_downloads',
      max_repos: 'editor.max_repos',
      max_releases_per_repo: 'editor.max_releases_per_repo',
      color_scheme: 'editor.color_scheme',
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
    return undefined;
  };

  private _buildSchema(): HaFormSchemaItem[] {
    const lang = this._lang;
    return [
      {
        name: 'entity',
        selector: { entity: { domain: 'sensor' } },
      },
      {
        name: 'title',
        selector: { text: {} },
      },
      {
        name: 'show_versions',
        selector: { boolean: {} },
      },
      {
        name: 'hide_zero_downloads',
        selector: { boolean: {} },
      },
      {
        name: 'max_repos',
        selector: { number: { min: 1, max: 25, mode: 'box' } },
      },
      {
        name: 'max_releases_per_repo',
        selector: { number: { min: 1, max: 12, mode: 'box' } },
      },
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
      },
    ];
  }

  private _valueChanged(ev: CustomEvent): void {
    ev.stopPropagation();
    if (!this._config || !this.hass) return;

    const value = (ev.detail?.value ?? {}) as Record<string, unknown>;
    const updated: GitHubSankeyCardConfig = {
      ...this._config,
      ...value,
      type: this._config.type || 'custom:github-sankey-card',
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

    const formData: Record<string, unknown> = {
      entity: this._config.entity ?? '',
      title: this._config.title ?? '',
      show_versions: this._config.show_versions !== false,
      hide_zero_downloads: this._config.hide_zero_downloads !== false,
      max_repos: this._config.max_repos ?? 8,
      max_releases_per_repo: this._config.max_releases_per_repo ?? 4,
      color_scheme: this._config.color_scheme ?? 'github',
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
        .schema=${this._buildSchema()}
        .computeLabel=${this._computeLabel}
        .computeHelper=${this._computeHelper}
        @value-changed=${this._valueChanged}
      ></ha-form>
    `;
  }
}
