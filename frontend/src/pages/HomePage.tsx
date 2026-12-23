import { LanguageSwitch } from "../components/ui/LanguageSwitch";
import { StatusLine } from "../components/ui/StatusLine";
import { CrowdScene } from "../features/home/CrowdScene";
import { useHealth } from "../hooks/useHealth";
import { useLanguage } from "../i18n/useLanguage";

export function HomePage() {
  const health = useHealth();
  const { t } = useLanguage();
  const audiences = [
    { who: t.pilgrims, what: t.pilgrimsHelp },
    { who: t.field, what: t.fieldHelp },
    { who: t.control, what: t.controlHelp },
  ];
  return (
    <>
      <header className="wrap flex flex-wrap items-center justify-between gap-x-6 gap-y-2 py-5">
        <span className="font-display text-2xl font-bold tracking-tight">Kumbh Suraksha</span>
        <LanguageSwitch />
      </header>

      <main>
        <section className="wrap pt-[clamp(1.5rem,6vh,5rem)]">
          <h1 className="display text-hero">
            <span className="rise"><span>{t.heroFirst}</span></span>{" "}
            <span className="rise [--delay:0.1s]"><span>{t.heroSecond}</span></span>
          </h1>
          <p className="mt-8 max-w-[46ch] text-lead text-soft">{t.intro}</p>
          <a href="#status" className="mt-4 inline-flex min-h-11 items-center underline decoration-accent decoration-2 underline-offset-8">
            {t.statusLink}
          </a>
        </section>

        <figure className="bg-sand">
          <div className="bg-paper">
            <CrowdScene label={t.drawingLabel} className="block h-[clamp(340px,62vh,640px)] w-full" />
          </div>
          <figcaption className="wrap pt-5 text-soft">{t.drawing}</figcaption>
        </figure>

        <section className="bg-sand">
          <div className="wrap py-[clamp(4rem,9vw,9rem)]">
            <h2 className="max-w-[40ch] text-lead text-soft">{t.audience}</h2>
            <ul className="mt-10">
              {audiences.map(({ who, what }) => (
                <li key={who} className="grid items-baseline gap-x-12 gap-y-3 border-t border-line py-8 md:grid-cols-[1.2fr_1fr]">
                  <h3 className="display text-title">{who}</h3>
                  <p className="max-w-[48ch] text-lead text-soft">{what}</p>
                </li>
              ))}
            </ul>
          </div>
        </section>

        <section id="status" className="bg-ink text-paper">
          <div className="wrap py-[clamp(4rem,9vw,8rem)]">
            <h2 className="text-lead text-on-ink-soft">{t.statusTitle}</h2>
            <dl className="mt-10" aria-live="polite">
              <StatusLine name="API" state={health.api} help={t.apiHelp} />
              <StatusLine
                name={t.database}
                state={health.database}
                help={health.database === "unknown" ? t.databaseUnknown : t.databaseHelp}
              />
            </dl>
          </div>
        </section>
      </main>
    </>
  );
}
