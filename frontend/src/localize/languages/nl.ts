import type { TranslationSchema } from './en.js';

const nl: TranslationSchema = {
  card: {
    default_title: 'GitHub-downloads',
    total_downloads: 'Totaal downloads',
    other: 'Overig',
    no_entity: 'Selecteer een GitHub Stats-accountoverzichtssensor om het Sankey-diagram te tonen.',
    entity_unavailable: 'De geselecteerde entiteit is niet beschikbaar.',
    no_downloads: 'Nog geen releasedownloads geregistreerd.',
    hover_hint: 'Beweeg over een knooppunt of stroom voor details.',
    downloads_suffix: 'downloads',
    column_total: 'Totaal',
    column_repos: "Repository's",
    column_versions: 'Versies',
  },
  editor: {
    entity: 'Accountoverzichtssensor',
    entity_helper: 'Selecteer de GitHub Stats Overview-sensor van het account.',
    title: 'Kaarttitel',
    title_helper: 'Optionele aangepaste titel.',
    show_versions: 'Kolom met versies tonen',
    hide_zero_downloads: "Repository's met 0 downloads verbergen",
    max_repos: "Maximaal aantal repository's",
    max_releases_per_repo: 'Maximaal aantal versies per repository',
    color_scheme: 'Kleurenpalet',
    scheme_github: 'GitHub',
    scheme_ocean: 'Oceaan',
    scheme_vibrant: 'Levendig',
    scheme_monochrome: 'Monochroom',
    section_card_actions: 'Kaartacties',
    section_repo_actions: 'Repository-knooppuntacties',
    tap_action: 'Tikactie',
    double_tap_action: 'Dubbeltikactie',
    hold_action: 'Ingedrukt houden-actie',
    repo_tap_action: 'Tikactie repository',
    repo_double_tap_action: 'Dubbeltikactie repository',
    repo_hold_action: 'Ingedrukt houden repository',
  },
};

export default nl;
