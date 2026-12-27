import { LitElement, css, html, svg, nothing, type TemplateResult } from 'lit';
import { property, state } from 'lit/decorators.js';
import {
  ActionGestureController,
  fireHassAction,
  hasAnyAction,
} from './action-gesture-controller.js';
import {
  buildSankeyLayout,
  discoverRepoEntries,
  type SankeyLink,
  type SankeyNode,
} from './sankey-layout.js';
import { localize, resolveLanguage, toIntlLocale } from './localize/localize.js';
import {
  normalizeConfig,
  resolveLevels,
  type ActionTargetConfig,
  type GitHubSankeyCardConfig,
  type HomeAssistant,
  type NormalizedConfig,
} from './types.js';

export function computeGridOptions(config?: Partial<GitHubSankeyCardConfig>) {
  const showVersions = resolveLevels(config ?? {}) === 3;
  return {
    columns: 12,
    min_columns: showVersions ? 6 : 4,
    max_columns: 12,
    rows: showVersions ? 5 : 4,
    min_rows: 3,
  };
}

function truncateLabel(label: string, maxLen: number): string {
  if (label.length <= maxLen) return label;
  return `${label.slice(0, Math.max(1, maxLen - 1))}…`;
}

function isFromInteractiveSlot(ev: Event): boolean {
  const path = ev.composedPath ? ev.composedPath() : [];
  for (const el of path) {
    if (
      el instanceof Element &&
      el.getAttribute &&
      el.getAttribute('data-interactive-slot') === 'true'
    ) {
      return true;
    }
  }
  return false;
}

export class GitHubSankeyCard extends LitElement {
  @property({ attribute: false }) public hass?: HomeAssistant;
  @state() private _config?: NormalizedConfig;
  @state() private _hoveredNodeId: string | null = null;
  @state() private _hoveredLinkId: string | null = null;

  private _gestures = new ActionGestureController();

  public static getConfigElement(): HTMLElement {
    return document.createElement('github-sankey-card-editor');
  }

  public static getStubConfig(hass?: HomeAssistant): GitHubSankeyCardConfig {
    let stubEntity = '';
    if (hass?.states) {
      const candidate = Object.entries(hass.states).find(
        ([id, st]) =>
          id.startsWith('sensor.') &&
          typeof st.attributes?.username === 'string' &&
          'repositories_downloads' in (st.attributes || {})
      );
      if (candidate) stubEntity = candidate[0];
    }
    return {
      type: 'custom:github-sankey-card',
      entity: stubEntity,
      levels: 3,
      show_versions: true,
      hide_zero_downloads: true,
      max_repos: 8,
      max_releases_per_repo: 4,
      color_scheme: 'github',
    };
  }

  public setConfig(config: GitHubSankeyCardConfig): void {
    if (!config) {
      throw new Error('Invalid configuration');
    }
    this._config = normalizeConfig(config);
  }

  public getCardSize(): number {
    return this._config?.levels === 2 ? 4 : 5;
  }

  public getGridOptions() {
    return computeGridOptions(this._config);
  }

  public disconnectedCallback(): void {
    super.disconnectedCallback();
    this._gestures.destroy();
  }

  private get _lang(): string {
    return this.hass?.locale?.language ?? this.hass?.language ?? 'en';
  }

  private _formatNumber(value: number): string {
    const locale = toIntlLocale(resolveLanguage(this._lang));
    return new Intl.NumberFormat(locale).format(value);
  }

  private _getCardActionConfig(): ActionTargetConfig {
    const cfg = this._config!;
    return {
      entity: cfg.entity,
      tap_action: cfg.tap_action,
      double_tap_action: cfg.double_tap_action,
      hold_action: cfg.hold_action,
    };
  }

  private _getRepoActionConfig(node: SankeyNode): ActionTargetConfig {
    const cfg = this._config!;
    return {
      entity: node.entityId,
      tap_action: cfg.repo_tap_action,
      double_tap_action: cfg.repo_double_tap_action,
      hold_action: cfg.repo_hold_action,
    };
  }

  private _onCardPointerDown = (ev: PointerEvent): void => {
    if (!this._config || isFromInteractiveSlot(ev)) return;
    const actionCfg = this._getCardActionConfig();
    if (!hasAnyAction(actionCfg)) return;
    this._gestures.handlePointerDown(ev, 'card', actionCfg, (act) =>
      fireHassAction(this, actionCfg, act)
    );
  };

  private _onCardPointerMove = (ev: PointerEvent): void => {
    this._gestures.handlePointerMove(ev, 'card');
  };

  private _onCardPointerUp = (ev: PointerEvent): void => {
    if (!this._config || isFromInteractiveSlot(ev)) return;
    const actionCfg = this._getCardActionConfig();
    if (!hasAnyAction(actionCfg)) return;
    this._gestures.handlePointerUp(ev, 'card', actionCfg, (act) =>
      fireHassAction(this, actionCfg, act)
    );
  };

  private _onCardPointerCancel = (): void => {
    this._gestures.handlePointerCancel('card');
  };

  private _onCardContextMenu = (ev: Event): void => {
    if (!this._config || isFromInteractiveSlot(ev)) return;
    this._gestures.handleContextMenu(ev, 'card', this._getCardActionConfig());
  };

  private _onCardKeyDown = (ev: KeyboardEvent): void => {
    if (!this._config || isFromInteractiveSlot(ev)) return;
    if (ev.key !== 'Enter' && ev.key !== ' ') return;
    const actionCfg = this._getCardActionConfig();
    if (!hasAnyAction(actionCfg)) return;
    ev.preventDefault();
    fireHassAction(this, actionCfg, 'tap');
  };

  private _onNodePointerDown(ev: PointerEvent, node: SankeyNode): void {
    const actionCfg = this._getRepoActionConfig(node);
    if (!node.entityId || !hasAnyAction(actionCfg)) return;
    ev.stopPropagation();
    this._gestures.handlePointerDown(ev, node.id, actionCfg, (act) =>
      fireHassAction(this, actionCfg, act)
    );
  }

  private _onNodePointerMove(ev: PointerEvent, node: SankeyNode): void {
    this._gestures.handlePointerMove(ev, node.id);
  }

  private _onNodePointerUp(ev: PointerEvent, node: SankeyNode): void {
    const actionCfg = this._getRepoActionConfig(node);
    if (!node.entityId || !hasAnyAction(actionCfg)) return;
    ev.stopPropagation();
    this._gestures.handlePointerUp(ev, node.id, actionCfg, (act) =>
      fireHassAction(this, actionCfg, act)
    );
  }

  private _onNodePointerCancel(node: SankeyNode): void {
    this._gestures.handlePointerCancel(node.id);
  }

  private _onNodeContextMenu(ev: Event, node: SankeyNode): void {
    const actionCfg = this._getRepoActionConfig(node);
    if (!node.entityId || !hasAnyAction(actionCfg)) return;
    ev.stopPropagation();
    this._gestures.handleContextMenu(ev, node.id, actionCfg);
  }

  private _onNodeKeyDown(ev: KeyboardEvent, node: SankeyNode): void {
    const actionCfg = this._getRepoActionConfig(node);
    if (!node.entityId || !hasAnyAction(actionCfg)) return;
    if (ev.key !== 'Enter' && ev.key !== ' ') return;
    ev.stopPropagation();
    ev.preventDefault();
    fireHassAction(this, actionCfg, 'tap');
  }

  private _isLinkHighlighted(link: SankeyLink): boolean {
    if (this._hoveredLinkId) return link.id === this._hoveredLinkId;
    if (this._hoveredNodeId) {
      return link.sourceId === this._hoveredNodeId || link.targetId === this._hoveredNodeId;
    }
    return false;
  }

  private _isNodeDimmed(node: SankeyNode, links: SankeyLink[]): boolean {
    if (!this._hoveredNodeId && !this._hoveredLinkId) return false;
    if (this._hoveredLinkId) {
      const link = links.find((l) => l.id === this._hoveredLinkId);
      if (!link) return false;
      return node.id !== link.sourceId && node.id !== link.targetId;
    }
    if (node.id === this._hoveredNodeId) return false;
    return !links.some(
      (l) =>
        (l.sourceId === this._hoveredNodeId && l.targetId === node.id) ||
        (l.targetId === this._hoveredNodeId && l.sourceId === node.id)
    );
  }

  protected render(): TemplateResult {
    if (!this._config) {
      return html``;
    }

    const cfg = this._config;
    const lang = this._lang;
    const headerTitle = cfg.title ?? localize('card.default_title', lang);
    const cardActionCfg = this._getCardActionConfig();
    const cardInteractive = hasAnyAction(cardActionCfg);

    if (!cfg.entity) {
      return html`
        <ha-card>
          <div class="card-header">
            <span class="title">${headerTitle}</span>
          </div>
          <div class="empty-state">${localize('card.no_entity', lang)}</div>
        </ha-card>
      `;
    }

    const stateObj = this.hass?.states?.[cfg.entity];
    if (!stateObj || stateObj.state === 'unavailable' || stateObj.state === 'unknown') {
      return html`
        <ha-card>
          <div class="card-header">
            <span class="title">${headerTitle}</span>
          </div>
          <div class="empty-state">${localize('card.entity_unavailable', lang)}</div>
        </ha-card>
      `;
    }

    const discovered = discoverRepoEntries(this.hass!, cfg.entity);
    const layout = buildSankeyLayout(discovered.repos, cfg, {
      totalLabel: localize('card.total_downloads', lang),
      otherLabel: localize('card.other', lang),
    });

    const hoveredLink = this._hoveredLinkId
      ? layout.links.find((l) => l.id === this._hoveredLinkId)
      : undefined;
    const hoveredNode = this._hoveredNodeId
      ? layout.nodes.find((n) => n.id === this._hoveredNodeId)
      : undefined;

    let footerText = localize('card.hover_hint', lang);
    if (hoveredLink) {
      footerText = `${hoveredLink.sourceLabel} → ${hoveredLink.targetLabel}: ${this._formatNumber(
        hoveredLink.value
      )} ${localize('card.downloads_suffix', lang)} (${hoveredLink.percentage}%)`;
    } else if (hoveredNode) {
      const prefix = hoveredNode.sublabel ? `${hoveredNode.sublabel} · ` : '';
      footerText = `${prefix}${hoveredNode.label}: ${this._formatNumber(
        hoveredNode.value
      )} ${localize('card.downloads_suffix', lang)} (${hoveredNode.percentage}%)`;
    }

    return html`
      <ha-card
        class=${cardInteractive ? 'interactive' : ''}
        tabindex=${cardInteractive ? '0' : nothing}
        role=${cardInteractive ? 'button' : nothing}
        @pointerdown=${this._onCardPointerDown}
        @pointermove=${this._onCardPointerMove}
        @pointerup=${this._onCardPointerUp}
        @pointercancel=${this._onCardPointerCancel}
        @contextmenu=${this._onCardContextMenu}
        @keydown=${this._onCardKeyDown}
      >
        <div class="card-header">
          <div class="title-group">
            <span class="title">${headerTitle}</span>
            ${discovered.username
              ? html`<span class="subtitle">@${discovered.username}</span>`
              : nothing}
          </div>
          <span class="total-badge">
            ${this._formatNumber(layout.totalDownloads)}
          </span>
        </div>

        ${layout.totalDownloads <= 0
          ? html`<div class="empty-state">${localize('card.no_downloads', lang)}</div>`
          : html`
              <div class="column-labels">
                <span>${localize('card.column_total', lang)}</span>
                <span>${localize('card.column_repos', lang)}</span>
                ${layout.columns === 3
                  ? html`<span>${localize('card.column_versions', lang)}</span>`
                  : nothing}
              </div>
              <div class="svg-wrapper">
                <svg
                  class="sankey-svg"
                  viewBox="0 0 ${layout.width} ${layout.height}"
                  preserveAspectRatio="xMidYMid meet"
                  role="img"
                  aria-label=${headerTitle}
                >
                  ${layout.links.map((link) => {
                    const hasHover = Boolean(this._hoveredNodeId || this._hoveredLinkId);
                    const highlighted = this._isLinkHighlighted(link);
                    const opacity = hasHover ? (highlighted ? 0.78 : 0.1) : 0.36;
                    return svg`
                      <path
                        class="sankey-link"
                        d=${link.path}
                        fill=${link.color}
                        fill-opacity=${opacity}
                        @mouseenter=${() => {
                          this._hoveredLinkId = link.id;
                          this._hoveredNodeId = null;
                        }}
                        @mouseleave=${() => {
                          if (this._hoveredLinkId === link.id) this._hoveredLinkId = null;
                        }}
                      />
                    `;
                  })}
                  ${layout.nodes.map((node) => {
                    const dimmed = this._isNodeDimmed(node, layout.links);
                    const nodeInteractive =
                      node.column === 1 &&
                      Boolean(node.entityId) &&
                      hasAnyAction(this._getRepoActionConfig(node));
                    const labelX =
                      node.column === 0
                        ? node.x + node.width + 8
                        : node.column === 2
                          ? node.x + node.width + 8
                          : node.x - 8;
                    const textAnchor = node.column === 1 ? 'end' : 'start';
                    const maxChars = node.column === 2 ? 18 : 20;
                    const displayLabel = truncateLabel(node.label, maxChars);
                    const centerY = node.y + node.height / 2;
                    const showCount = node.height >= 18;

                    return svg`
                      <g
                        class="sankey-node ${nodeInteractive ? 'clickable' : ''}"
                        opacity=${dimmed ? 0.25 : 1}
                        data-interactive-slot=${nodeInteractive ? 'true' : nothing}
                        tabindex=${nodeInteractive ? '0' : nothing}
                        role=${nodeInteractive ? 'button' : nothing}
                        @mouseenter=${() => {
                          this._hoveredNodeId = node.id;
                          this._hoveredLinkId = null;
                        }}
                        @mouseleave=${() => {
                          if (this._hoveredNodeId === node.id) this._hoveredNodeId = null;
                        }}
                        @pointerdown=${(ev: PointerEvent) => this._onNodePointerDown(ev, node)}
                        @pointermove=${(ev: PointerEvent) => this._onNodePointerMove(ev, node)}
                        @pointerup=${(ev: PointerEvent) => this._onNodePointerUp(ev, node)}
                        @pointercancel=${() => this._onNodePointerCancel(node)}
                        @contextmenu=${(ev: Event) => this._onNodeContextMenu(ev, node)}
                        @keydown=${(ev: KeyboardEvent) => this._onNodeKeyDown(ev, node)}
                      >
                        <rect
                          x=${node.x}
                          y=${node.y}
                          width=${node.width}
                          height=${node.height}
                          rx="3"
                          fill=${node.color}
                        />
                        ${
                          node.height >= 10
                            ? svg`
                                <text
                                  class="node-label"
                                  x=${labelX}
                                  y=${showCount ? centerY - 2 : centerY + 3.5}
                                  text-anchor=${textAnchor}
                                >
                                  ${displayLabel}
                                </text>
                                ${
                                  showCount
                                    ? svg`
                                        <text
                                          class="node-value"
                                          x=${labelX}
                                          y=${centerY + 11}
                                          text-anchor=${textAnchor}
                                        >
                                          ${this._formatNumber(node.value)} (${node.percentage}%)
                                        </text>
                                      `
                                    : nothing
                                }
                              `
                            : nothing
                        }
                      </g>
                    `;
                  })}
                </svg>
              </div>
              <div class="footer">${footerText}</div>
            `}
      </ha-card>
    `;
  }

  static styles = css`
    :host {
      display: block;
      height: 100%;
      box-sizing: border-box;
      container-type: inline-size;
    }

    ha-card {
      height: 100%;
      box-sizing: border-box;
      display: flex;
      flex-direction: column;
      overflow: hidden;
      padding: 14px 16px 12px;
      gap: 8px;
    }

    ha-card.interactive {
      cursor: pointer;
    }

    .card-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      flex-shrink: 0;
    }

    .title-group {
      display: flex;
      align-items: baseline;
      gap: 8px;
      min-width: 0;
    }

    .title {
      font-size: 1.05rem;
      font-weight: 600;
      color: var(--primary-text-color);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .subtitle {
      font-size: 0.82rem;
      color: var(--secondary-text-color);
      white-space: nowrap;
    }

    .total-badge {
      font-size: 0.9rem;
      font-weight: 600;
      color: var(--primary-color);
      background: var(--secondary-background-color);
      border-radius: 999px;
      padding: 3px 10px;
      flex-shrink: 0;
    }

    .column-labels {
      display: flex;
      justify-content: space-between;
      font-size: 0.72rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--secondary-text-color);
      padding: 0 8px;
      flex-shrink: 0;
    }

    .svg-wrapper {
      flex: 1 1 auto;
      min-height: 0;
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: hidden;
    }

    .sankey-svg {
      width: 100%;
      height: 100%;
      display: block;
    }

    .sankey-link {
      transition: fill-opacity 140ms ease;
    }

    .sankey-node {
      transition: opacity 140ms ease;
    }

    .sankey-node.clickable {
      cursor: pointer;
    }

    .node-label {
      font-size: 11px;
      font-weight: 600;
      fill: var(--primary-text-color);
      pointer-events: none;
    }

    .node-value {
      font-size: 9.5px;
      fill: var(--secondary-text-color);
      pointer-events: none;
    }

    .footer {
      font-size: 0.78rem;
      color: var(--secondary-text-color);
      text-align: center;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      min-height: 1.2em;
      flex-shrink: 0;
    }

    .empty-state {
      flex: 1 1 auto;
      display: flex;
      align-items: center;
      justify-content: center;
      text-align: center;
      color: var(--secondary-text-color);
      font-size: 0.9rem;
      padding: 16px;
    }

    @container (max-width: 420px) {
      ha-card {
        padding: 10px 12px;
      }

      .title {
        font-size: 0.95rem;
      }

      .node-label {
        font-size: 12px;
      }

      .node-value {
        display: none;
      }
    }
  `;
}
