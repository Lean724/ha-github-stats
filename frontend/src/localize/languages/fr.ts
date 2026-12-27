import type { TranslationSchema } from './en.js';

const fr: TranslationSchema = {
  card: {
    default_title: 'Téléchargements GitHub',
    total_downloads: 'Téléchargements totaux',
    other: 'Autres',
    no_entity: 'Sélectionnez un capteur de vue d’ensemble GitHub Stats pour afficher le diagramme Sankey.',
    entity_unavailable: "L'entité sélectionnée est indisponible.",
    no_downloads: 'Aucun téléchargement de release enregistré.',
    hover_hint: 'Survolez un nœud ou un flux pour voir les détails.',
    downloads_suffix: 'téléchargements',
    column_total: 'Total',
    column_repos: 'Dépôts',
    column_versions: 'Versions',
  },
  editor: {
    entity: 'Capteur de vue d’ensemble du compte',
    entity_helper: 'Sélectionnez le capteur Overview GitHub Stats du compte.',
    title: 'Titre de la carte',
    title_helper: 'Titre personnalisé optionnel.',
    show_versions: 'Afficher la colonne des versions',
    hide_zero_downloads: 'Masquer les dépôts sans téléchargement',
    max_repos: 'Nombre maximal de dépôts',
    max_releases_per_repo: 'Versions maximales par dépôt',
    color_scheme: 'Palette de couleurs',
    scheme_github: 'GitHub',
    scheme_ocean: 'Océan',
    scheme_vibrant: 'Vif',
    scheme_monochrome: 'Monochrome',
    section_card_actions: 'Actions de la carte',
    section_repo_actions: 'Actions des nœuds dépôt',
    tap_action: 'Action appui',
    double_tap_action: 'Action double appui',
    hold_action: 'Action appui long',
    repo_tap_action: 'Action appui dépôt',
    repo_double_tap_action: 'Action double appui dépôt',
    repo_hold_action: 'Action appui long dépôt',
  },
};

export default fr;
