import type { TranslationSchema } from './en.js';

const de: TranslationSchema = {
  card: {
    default_title: 'GitHub-Downloads',
    total_downloads: 'Downloads gesamt',
    other: 'Sonstige',
    no_entity: 'Wähle einen GitHub-Stats-Konto-Übersichtssensor für das Sankey-Diagramm.',
    entity_unavailable: 'Die ausgewählte Entität ist nicht verfügbar.',
    no_downloads: 'Noch keine Release-Downloads erfasst.',
    hover_hint: 'Bewege den Mauszeiger über einen Knoten oder Fluss für Details.',
    downloads_suffix: 'Downloads',
    column_total: 'Gesamt',
    column_repos: 'Repositories',
    column_versions: 'Versionen',
  },
  editor: {
    entity: 'Konto-Übersichtssensor',
    entity_helper: 'Wähle den GitHub-Stats-Übersichtssensor für das Konto.',
    title: 'Kartentitel',
    title_helper: 'Optionaler benutzerdefinierter Titel.',
    show_versions: 'Versionsspalte anzeigen',
    hide_zero_downloads: 'Repositories mit 0 Downloads ausblenden',
    max_repos: 'Maximale Anzahl Repositories',
    max_releases_per_repo: 'Maximale Versionen pro Repository',
    color_scheme: 'Farbpalette',
    scheme_github: 'GitHub',
    scheme_ocean: 'Ozean',
    scheme_vibrant: 'Lebendig',
    scheme_monochrome: 'Monochrom',
    section_card_actions: 'Kartenaktionen',
    section_repo_actions: 'Repository-Knotenaktionen',
    tap_action: 'Tipp-Aktion',
    double_tap_action: 'Doppeltipp-Aktion',
    hold_action: 'Gedrückthalten-Aktion',
    repo_tap_action: 'Repository-Tipp-Aktion',
    repo_double_tap_action: 'Repository-Doppeltipp-Aktion',
    repo_hold_action: 'Repository-Halten-Aktion',
  },
};

export default de;
