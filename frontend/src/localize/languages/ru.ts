import type { TranslationSchema } from './en.js';

const ru: TranslationSchema = {
  card: {
    default_title: 'Загрузки GitHub',
    total_downloads: 'Всего загрузок',
    other: 'Прочие',
    no_entity: 'Выберите сенсор обзора аккаунта GitHub Stats для отображения диаграммы Санкей.',
    entity_unavailable: 'Выбранная сущность недоступна.',
    no_downloads: 'Загрузок релизов пока нет.',
    hover_hint: 'Наведите курсор на узел или поток для подробностей.',
    downloads_suffix: 'загрузок',
    column_total: 'Всего',
    column_repos: 'Репозитории',
    column_versions: 'Версии',
  },
  editor: {
    entity: 'Сенсор обзора аккаунта',
    entity_helper: 'Выберите сенсор Overview GitHub Stats для аккаунта.',
    title: 'Заголовок карточки',
    title_helper: 'Необязательный пользовательский заголовок.',
    show_versions: 'Показать столбец версий',
    hide_zero_downloads: 'Скрыть репозитории с 0 загрузок',
    max_repos: 'Максимум репозиториев',
    max_releases_per_repo: 'Максимум версий на репозиторий',
    color_scheme: 'Цветовая палитра',
    scheme_github: 'GitHub',
    scheme_ocean: 'Океан',
    scheme_vibrant: 'Яркая',
    scheme_monochrome: 'Монохромная',
    section_card_actions: 'Действия карточки',
    section_repo_actions: 'Действия узлов репозиториев',
    tap_action: 'Действие при нажатии',
    double_tap_action: 'Действие при двойном нажатии',
    hold_action: 'Действие при удержании',
    repo_tap_action: 'Нажатие по репозиторию',
    repo_double_tap_action: 'Двойное нажатие по репозиторию',
    repo_hold_action: 'Удержание по репозиторию',
  },
};

export default ru;
