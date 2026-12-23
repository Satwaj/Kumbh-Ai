import { Photo } from "../../components/ui/Photo";
import { en as t } from "../../i18n/en";

export function SnanDates() {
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

export function ComingNext() {
  return (
    <section className="wrap py-[clamp(5rem,10vw,10rem)]">
      <div className="flex flex-wrap items-end justify-between gap-6">
        <h2 className="display max-w-[13ch] text-title text-orange">{t.soon.title}</h2>
        <p className="max-w-[32ch] text-lead text-soft">{t.soon.lead}</p>
      </div>
      <ul className="mt-14 grid gap-x-[clamp(1rem,2vw,2rem)] gap-y-12 sm:grid-cols-2 xl:grid-cols-4">
        {t.soon.items.map(({ photo, name, text }, i) => (
          <li key={name} className={i % 2 ? "xl:mt-20" : ""}>
            <div className="arch aspect-[3/4]">
              <Photo name={photo} alt="" />
            </div>
            <h3 className="display mt-6 text-[clamp(1.7rem,2.3vw,2.3rem)] text-kumkum">{name}</h3>
            <p className="mt-3 max-w-[36ch] text-soft">{text}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}
