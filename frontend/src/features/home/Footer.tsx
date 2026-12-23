import { en as t } from "../../i18n/en";
import credits from "./credits.json";

export function Footer() {
  return (
    <footer className="rounded-t-[var(--radius-block)] bg-orange text-ink">
      <div className="wrap py-[clamp(3rem,6vw,6rem)]">
        <p className="display text-[clamp(2.6rem,11.4vw,12.5rem)] text-paper">{t.name}</p>
        <div className="mt-10 flex flex-wrap justify-between gap-8 font-medium">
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
