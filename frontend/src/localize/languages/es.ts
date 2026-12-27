import type { TranslationSchema } from './en.js';

const es: TranslationSchema = {
  card: {
    default_title: 'Descargas de GitHub',
    total_downloads: 'Descargas totales',
    other: 'Otros',
    no_entity: 'Selecciona un sensor Overview de GitHub Stats para mostrar el gráfico Sankey.',
    entity_unavailable: 'La entidad seleccionada no está disponible.',
    no_downloads: 'Aún no hay descargas de releases registradas.',
    hover_hint: 'Pasa el cursor sobre un nodo o flujo para ver detalles.',
    downloads_suffix: 'descargas',
    column_total: 'Total',
    column_repos: 'Repositorios',
    column_versions: 'Versiones',
  },
  editor: {
    entity: 'Sensor resumen de la cuenta',
    entity_helper: 'Selecciona el sensor Overview de GitHub Stats de la cuenta.',
    title: 'Título de la tarjeta',
    title_helper: 'Título personalizado opcional.',
    show_versions: 'Mostrar columna de versiones',
    hide_zero_downloads: 'Ocultar repositorios con 0 descargas',
    max_repos: 'Máximo de repositorios visibles',
    max_releases_per_repo: 'Máximo de versiones por repositorio',
    color_scheme: 'Paleta de colores',
    scheme_github: 'GitHub',
    scheme_ocean: 'Océano',
    scheme_vibrant: 'Vibrante',
    scheme_monochrome: 'Monocromo',
    section_card_actions: 'Acciones de la tarjeta',
    section_repo_actions: 'Acciones de nodos de repositorio',
    tap_action: 'Acción al tocar',
    double_tap_action: 'Acción al tocar dos veces',
    hold_action: 'Acción al mantener presionado',
    repo_tap_action: 'Acción al tocar repositorio',
    repo_double_tap_action: 'Acción al tocar dos veces repositorio',
    repo_hold_action: 'Acción al mantener repositorio',
  },
};

export default es;
