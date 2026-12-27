import en, { type TranslationSchema } from './languages/en.js';
import es from './languages/es.js';
import zhHans from './languages/zh-Hans.js';
import de from './languages/de.js';
import it from './languages/it.js';
import fr from './languages/fr.js';
import pt from './languages/pt.js';
import ru from './languages/ru.js';
import pl from './languages/pl.js';
import nl from './languages/nl.js';

export const SUPPORTED_LANGUAGES = [
  'en',
  'es',
  'zh-Hans',
  'de',
  'it',
  'fr',
  'pt',
  'ru',
  'pl',
  'nl',
] as const;

export type SupportedLanguage = (typeof SUPPORTED_LANGUAGES)[number];

export const TRANSLATIONS: Record<SupportedLanguage, TranslationSchema> = {
  en,
  es,
  'zh-Hans': zhHans,
  de,
  it,
  fr,
  pt,
  ru,
  pl,
  nl,
};

export function resolveLanguage(hassLang?: string): SupportedLanguage {
  if (!hassLang) return 'en';
  const normalized = hassLang.trim().replace(/_/g, '-').toLowerCase();

  if (
    normalized === 'zh-hans' ||
    normalized === 'zh-cn' ||
    normalized === 'zh-sg' ||
    normalized === 'zh'
  ) {
    return 'zh-Hans';
  }

  const direct = SUPPORTED_LANGUAGES.find((l) => l.toLowerCase() === normalized);
  if (direct) return direct;

  const base = normalized.split('-')[0];
  const baseMatch = SUPPORTED_LANGUAGES.find((l) => l.toLowerCase() === base);
  return baseMatch ?? 'en';
}

export function toIntlLocale(lang: SupportedLanguage): string {
  return lang === 'zh-Hans' ? 'zh-CN' : lang;
}

export function localize(key: string, lang?: string): string {
  const resolved = resolveLanguage(lang);
  const parts = key.split('.');
  const lookup = (obj: unknown): string | undefined => {
    let curr: unknown = obj;
    for (const part of parts) {
      if (curr && typeof curr === 'object' && part in (curr as Record<string, unknown>)) {
        curr = (curr as Record<string, unknown>)[part];
      } else {
        return undefined;
      }
    }
    return typeof curr === 'string' ? curr : undefined;
  };

  return lookup(TRANSLATIONS[resolved]) ?? lookup(TRANSLATIONS.en) ?? key;
}
