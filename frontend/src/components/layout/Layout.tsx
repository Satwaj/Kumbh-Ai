import { createContext, use, useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router";
import { SosDialog } from "../../features/home/SosDialog";
import { languages, useLanguage, useText } from "../../i18n/useText";
import { Footer } from "./Footer";

const SosContext = createContext<() => void>(() => {});
/** Opens the "Call for help" question from anywhere. */
export const useSos = () => use(SosContext);

function LanguagePicker() {
  const { t, language, setLanguage } = useLanguage();
  return (
    <label className="relative inline-flex">
      <span className="sr-only">{t.language}</span>
      <select
        value={language}
        onChange={(event) => setLanguage(languages.find(({ code }) => code === event.target.value)?.code ?? "en")}
        className="h-12 cursor-pointer appearance-none rounded-full bg-sand px-4 text-center font-semibold text-kumkum hover:bg-line"
      >
        {languages.map(({ code, short, name }) => (
          <option key={code} value={code} title={name}>
            {short}
          </option>
        ))}
      </select>
    </label>
  );
}

/** A new page starts at the top. A link to a part of the home page goes to that part. */
function useScrollToTarget() {
  const { pathname, hash } = useLocation();
  useEffect(() => {
    const target = pathname === "/" && hash ? document.getElementById(hash.slice(1)) : null;
    if (target) target.scrollIntoView();
    else window.scrollTo({ top: 0, behavior: "instant" });
  }, [pathname, hash]);
}

export function Layout() {
  const t = useText();
  const [needsHelp, setNeedsHelp] = useState(false);
  useScrollToTarget();
  const links = [
    ["/#crowd", t.nav.crowd],
    ["/route", t.nav.route],
    ["/lost", t.nav.lost],
    ["/report", t.nav.report],
  ] as const;

  return (
    <SosContext value={() => setNeedsHelp(true)}>
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-full focus:bg-ink focus:px-5 focus:py-3 focus:text-paper">
        {t.nav.label}
      </a>
      <header className="fixed inset-x-0 top-4 z-30 px-3 print:hidden">
        <div className="mx-auto flex w-fit max-w-full items-center gap-1.5 rounded-full bg-card/95 p-1.5 pl-5 shadow-[0_6px_30px_rgb(86_24_19/0.14)]">
          <Link to="/" className="mr-2 inline-flex min-h-11 items-center whitespace-nowrap font-display text-xl tracking-tight text-kumkum">
            {t.name}
          </Link>
          <nav aria-label={t.nav.label} className="hidden lg:flex">
            {links.map(([to, name]) => (
              <NavLink
                key={to}
                to={to}
                className={({ isActive }) =>
                  `inline-flex min-h-12 items-center rounded-full px-4 font-medium hover:bg-sand ${isActive && !to.includes("#") ? "bg-sand text-kumkum" : ""}`
                }
              >
                {name}
              </NavLink>
            ))}
          </nav>
          <LanguagePicker />
          <button type="button" onClick={() => setNeedsHelp(true)} className="pill bg-deep px-6 text-card hover:bg-kumkum">
            {t.sos.button}
          </button>
        </div>
      </header>
      <main id="main">
        <Outlet />
      </main>
      <Footer />
      <SosDialog open={needsHelp} onClose={() => setNeedsHelp(false)} />
    </SosContext>
  );
}
