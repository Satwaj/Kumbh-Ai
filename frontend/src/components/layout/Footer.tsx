import { Link } from "react-router";
import credits from "../../features/home/credits.json";
import { useText } from "../../i18n/useText";

export function Footer() {
  const t = useText();
  const links = [
    ["/#crowd", t.nav.crowd],
    ["/#nearby", t.nav.nearby],
    ["/#dates", t.nav.dates],
    ["/route", t.nav.route],
    ["/report", t.nav.report],
    ["/lost", t.nav.lost],
    ["/family", t.nav.family],
    ["/band", t.nav.band],
  ] as const;
  return (
    <footer className="rounded-t-[var(--radius-block)] bg-orange text-ink print:hidden">
      <div className="wrap py-[clamp(3rem,6vw,6rem)]">
        <p className="display text-[clamp(2.6rem,11.4vw,12.5rem)] text-paper">{t.name}</p>
        <ul className="mt-8 flex flex-wrap gap-x-7">
          {links.map(([to, name]) => (
            <li key={to}>
              <Link to={to} className="inline-flex min-h-12 items-center text-lead font-semibold underline-offset-4 hover:underline">
                {name}
              </Link>
            </li>
          ))}
        </ul>
        <div className="mt-8 flex flex-wrap justify-between gap-8 font-medium">
          <div className="max-w-[44ch]">
            <p>{t.footer.about}</p>
            <p className="mt-2 text-lead font-semibold">{t.footer.emergency}</p>
          </div>
          <div className="max-w-[60ch]">
            <a href="https://www.openstreetmap.org/copyright" className="inline-flex min-h-11 items-center underline underline-offset-4">
              {t.footer.map}
            </a>
            <details>
              <summary className="min-h-11 cursor-pointer py-2.5 underline underline-offset-4">{t.footer.photos}</summary>
              <ul className="mt-2 space-y-1 text-sm">
                {credits.map(({ file, title, by, licence, page }) => (
                  <li key={file}>
                    <a href={page} className="underline underline-offset-2">
                      {title}
                    </a>
                    {`, ${by}, ${licence}`}
                  </li>
                ))}
              </ul>
              <p className="mt-2 text-sm">{t.footer.changed}</p>
            </details>
          </div>
        </div>
      </div>
    </footer>
  );
}
