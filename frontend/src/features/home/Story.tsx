import { Link } from "react-router";
import { Photo } from "../../components/ui/Photo";
import { useText } from "../../i18n/useText";

export function SnanDates() {
  const t = useText();
  return (
    <section id="dates" className="relative isolate overflow-hidden rounded-[var(--radius-block)] bg-kumkum text-paper">
      <div className="absolute inset-0 -z-10">
        <Photo name="ramkund-night" alt="" className="opacity-45" />
      </div>
      <div className="wrap py-[clamp(5rem,10vw,10rem)]">
        <h2 className="display max-w-[15ch] text-title">{t.dates.title}</h2>
        <p className="mt-6 max-w-[52ch] text-lead">{t.dates.lead}</p>
        <ol className="mt-14 grid gap-10 sm:grid-cols-3">
          {t.dates.days.map(({ day, month, name }) => (
            <li key={name}>
              <span className="display block text-[clamp(6rem,14vw,14rem)] text-marigold">{day}</span>
              <span className="mt-3 block text-lead font-semibold">{month}</span>
              <span>{name}</span>
            </li>
          ))}
        </ol>
        <p className="mt-12 max-w-[64ch]">{t.dates.note}</p>
      </div>
    </section>
  );
}

export function Together() {
  const t = useText();
  const items = [
    { to: "/route", photo: "procession", name: t.nav.route, text: t.together.route },
    { to: "/lost", photo: "devotees", name: t.nav.lost, text: t.together.lost },
    { to: "/family", photo: "boats", name: t.nav.family, text: t.together.family },
    { to: "/band", photo: "kalaram", name: t.nav.band, text: t.together.band },
  ];
  return (
    <section className="wrap py-[clamp(5rem,10vw,10rem)]">
      <div className="flex flex-wrap items-end justify-between gap-6">
        <h2 className="display max-w-[13ch] text-title text-orange">{t.together.title}</h2>
        <p className="max-w-[32ch] text-lead text-soft">{t.together.lead}</p>
      </div>
      <ul className="mt-14 grid gap-x-[clamp(1rem,2vw,2rem)] gap-y-12 sm:grid-cols-2 xl:grid-cols-4">
        {items.map(({ to, photo, name, text }, i) => (
          <li key={to} className={i % 2 ? "xl:mt-20" : ""}>
            <Link to={to} className="group block">
              <div className="arch aspect-[3/4] max-sm:aspect-square">
                <Photo name={photo} alt="" className="transition-transform duration-700 ease-settle group-hover:scale-105" />
              </div>
              <h3 className="display mt-6 text-[clamp(1.7rem,2.3vw,2.3rem)] text-kumkum underline decoration-line decoration-2 underline-offset-8 group-hover:decoration-orange">
                {name}
              </h3>
              <p className="mt-4 max-w-[36ch] text-soft">{text}</p>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
