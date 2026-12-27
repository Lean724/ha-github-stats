import type { TranslationSchema } from './en.js';

const pt: TranslationSchema = {
  card: {
    default_title: 'Downloads do GitHub',
    total_downloads: 'Downloads totais',
    other: 'Outros',
    no_entity: 'Selecione um sensor de visão geral do GitHub Stats para exibir o diagrama Sankey.',
    entity_unavailable: 'A entidade selecionada não está disponível.',
    no_downloads: 'Nenhum download de release registrado ainda.',
    hover_hint: 'Passe o cursor sobre um nó ou fluxo para ver detalhes.',
    downloads_suffix: 'downloads',
    column_total: 'Total',
    column_repos: 'Repositórios',
    column_versions: 'Versões',
  },
  editor: {
    entity: 'Sensor de visão geral da conta',
    entity_helper: 'Selecione o sensor Overview do GitHub Stats da conta.',
    title: 'Título do cartão',
    title_helper: 'Título personalizado opcional.',
    show_versions: 'Exibir coluna de versões',
    hide_zero_downloads: 'Ocultar repositórios com 0 downloads',
    max_repos: 'Máximo de repositórios exibidos',
    max_releases_per_repo: 'Máximo de versões por repositório',
    color_scheme: 'Paleta de cores',
    scheme_github: 'GitHub',
    scheme_ocean: 'Oceano',
    scheme_vibrant: 'Vibrante',
    scheme_monochrome: 'Monocromático',
    section_card_actions: 'Ações do cartão',
    section_repo_actions: 'Ações dos nós de repositório',
    tap_action: 'Ação ao tocar',
    double_tap_action: 'Ação ao tocar duas vezes',
    hold_action: 'Ação ao segurar',
    repo_tap_action: 'Ação ao tocar no repositório',
    repo_double_tap_action: 'Ação ao tocar duas vezes no repositório',
    repo_hold_action: 'Ação ao segurar no repositório',
  },
};

export default pt;
