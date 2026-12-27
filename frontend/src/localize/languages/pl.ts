import type { TranslationSchema } from './en.js';

const pl: TranslationSchema = {
  card: {
    default_title: 'Pobrania GitHub',
    total_downloads: 'Łączne pobrania',
    other: 'Inne',
    no_entity: 'Wybierz sensor przeglądu konta GitHub Stats, aby wyświetlić diagram Sankeya.',
    entity_unavailable: 'Wybrana encja jest niedostępna.',
    no_downloads: 'Brak zarejestrowanych pobrań wydań.',
    hover_hint: 'Najedź na węzeł lub przepływ, aby zobaczyć szczegóły.',
    downloads_suffix: 'pobrań',
    column_total: 'Łącznie',
    column_repos: 'Repozytoria',
    column_versions: 'Wersje',
  },
  editor: {
    entity: 'Sensor przeglądu konta',
    entity_helper: 'Wybierz sensor Overview GitHub Stats dla konta.',
    title: 'Tytuł karty',
    title_helper: 'Opcjonalny niestandardowy tytuł.',
    show_versions: 'Pokaż kolumnę wersji',
    hide_zero_downloads: 'Ukryj repozytoria z 0 pobrań',
    max_repos: 'Maksymalna liczba repozytoriów',
    max_releases_per_repo: 'Maksymalna liczba wersji na repozytorium',
    color_scheme: 'Paleta kolorów',
    scheme_github: 'GitHub',
    scheme_ocean: 'Ocean',
    scheme_vibrant: 'Wyrazista',
    scheme_monochrome: 'Monochromatyczna',
    section_card_actions: 'Akcje karty',
    section_repo_actions: 'Akcje węzłów repozytoriów',
    tap_action: 'Akcja dotknięcia',
    double_tap_action: 'Akcja podwójnego dotknięcia',
    hold_action: 'Akcja przytrzymania',
    repo_tap_action: 'Dotknięcie repozytorium',
    repo_double_tap_action: 'Podwójne dotknięcie repozytorium',
    repo_hold_action: 'Przytrzymanie repozytorium',
  },
};

export default pl;
