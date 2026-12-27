import type { TranslationSchema } from './en.js';

const it: TranslationSchema = {
  card: {
    default_title: 'Download GitHub',
    total_downloads: 'Download totali',
    other: 'Altro',
    no_entity: 'Seleziona un sensore panoramica account di GitHub Stats per il diagramma Sankey.',
    entity_unavailable: "L'entità selezionata non è disponibile.",
    no_downloads: 'Nessun download delle release registrato.',
    hover_hint: 'Passa sopra un nodo o un flusso per i dettagli.',
    downloads_suffix: 'download',
    column_total: 'Totale',
    column_repos: 'Repository',
    column_versions: 'Versioni',
  },
  editor: {
    entity: 'Sensore panoramica account',
    entity_helper: 'Seleziona il sensore Overview di GitHub Stats per l’account.',
    title: 'Titolo della scheda',
    title_helper: 'Titolo personalizzato opzionale.',
    show_versions: 'Mostra colonna versioni',
    hide_zero_downloads: 'Nascondi repository con 0 download',
    max_repos: 'Numero massimo di repository',
    max_releases_per_repo: 'Numero massimo di versioni per repository',
    color_scheme: 'Tavolozza colori',
    scheme_github: 'GitHub',
    scheme_ocean: 'Oceano',
    scheme_vibrant: 'Vivace',
    scheme_monochrome: 'Monocromatico',
    section_card_actions: 'Azioni scheda',
    section_repo_actions: 'Azioni nodo repository',
    tap_action: 'Azione tocco',
    double_tap_action: 'Azione doppio tocco',
    hold_action: 'Azione pressione prolungata',
    repo_tap_action: 'Azione tocco repository',
    repo_double_tap_action: 'Azione doppio tocco repository',
    repo_hold_action: 'Azione pressione repository',
  },
};

export default it;
