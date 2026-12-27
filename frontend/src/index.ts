import { GitHubSankeyCard } from './github-sankey-card.js';
import { GitHubSankeyCardEditor } from './github-sankey-card-editor.js';

if (!customElements.get('github-sankey-card')) {
  customElements.define('github-sankey-card', GitHubSankeyCard);
}
if (!customElements.get('github-sankey-card-editor')) {
  customElements.define('github-sankey-card-editor', GitHubSankeyCardEditor);
}

declare global {
  interface Window {
    customCards?: Array<{
      type: string;
      name: string;
      description: string;
      preview?: boolean;
    }>;
  }
}

window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === 'github-sankey-card')) {
  window.customCards.push({
    type: 'github-sankey-card',
    name: 'GitHub Sankey',
    description:
      'Sankey diagram flowing from total downloads to repositories and release versions.',
    preview: true,
  });
}
