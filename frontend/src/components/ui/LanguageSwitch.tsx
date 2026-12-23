import { languages, useLanguage } from "../../i18n/useLanguage";

export function LanguageSwitch() {
  const { language, setLanguage, t } = useLanguage();
  return (
    <div role="group" aria-label={t.language} className="flex">
      {languages.map(({ code, name }) => (
        <button
          key={code}
          type="button"
          lang={code}
          aria-pressed={code === language}
          onClick={() => setLanguage(code)}
          className="min-h-11 cursor-pointer rounded px-4 text-soft hover:text-ink aria-pressed:bg-accent aria-pressed:text-on-accent"
        >
          {name}
        </button>
      ))}
    </div>
  );
}
