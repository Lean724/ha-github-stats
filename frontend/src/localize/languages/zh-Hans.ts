import type { TranslationSchema } from './en.js';

const zhHans: TranslationSchema = {
  card: {
    default_title: 'GitHub 下载量',
    total_downloads: '总下载量',
    other: '其他',
    no_entity: '请选择 GitHub Stats 账户概览传感器以显示桑基图。',
    entity_unavailable: '所选实体不可用。',
    no_downloads: '暂无版本下载记录。',
    hover_hint: '将鼠标悬停在节点或流线上查看详情。',
    downloads_suffix: '次下载',
    column_total: '总计',
    column_repos: '仓库',
    column_versions: '版本',
  },
  editor: {
    entity: '账户概览传感器',
    entity_helper: '选择该账户的 GitHub Stats 概览传感器。',
    title: '卡片标题',
    title_helper: '可选的自定义标题。',
    show_versions: '显示版本列',
    hide_zero_downloads: '隐藏 0 下载量的仓库',
    max_repos: '最多显示的仓库数',
    max_releases_per_repo: '每个仓库最多显示的版本数',
    color_scheme: '配色方案',
    scheme_github: 'GitHub',
    scheme_ocean: '海洋',
    scheme_vibrant: '鲜明',
    scheme_monochrome: '单色',
    section_card_actions: '卡片操作',
    section_repo_actions: '仓库节点操作',
    tap_action: '轻点操作',
    double_tap_action: '双击操作',
    hold_action: '长按操作',
    repo_tap_action: '仓库轻点操作',
    repo_double_tap_action: '仓库双击操作',
    repo_hold_action: '仓库长按操作',
  },
};

export default zhHans;
