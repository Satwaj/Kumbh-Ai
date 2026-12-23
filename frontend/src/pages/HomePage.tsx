import { LanguageSwitch } from "../components/ui/LanguageSwitch";
import { StatusLine } from "../components/ui/StatusLine";
import { useHealth } from "../hooks/useHealth";
import { useLanguage } from "../i18n/useLanguage";

export function HomePage() {
  const health = useHealth();
  const { t } = useLanguage();
  return (
    <main className="mx-auto max-w-2xl px-5 py-10">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold">Kumbh Suraksha AI</h1>
        <LanguageSwitch />
      </div>
      <h2 className="mt-10 text-soft">{t.statusTitle}</h2>
      <dl className="mt-3" aria-live="polite">
        <StatusLine name="API" state={health.api} help={t.apiHelp} />
        <StatusLine
          name={t.database}
          state={health.database}
          help={health.database === "unknown" ? t.databaseUnknown : t.databaseHelp}
        />
      </dl>
    </main>
  );
}
