import { useState } from "react";
import type { FacilityType, Zone } from "../../api/public";
import { Photo } from "../../components/ui/Photo";
import { useNearby } from "../../hooks/usePublicData";
import { en as t } from "../../i18n/en";

const types = Object.keys(t.facilities) as FacilityType[];
const distance = (metres: number) => (metres < 1000 ? `${metres} m` : `${(metres / 1000).toFixed(1)} km`);

export function Nearby({ zone }: { zone: Zone | undefined }) {
  const [type, setType] = useState<FacilityType>("hospital");
  const places = useNearby(zone, type);
  return (
    <section id="nearby" className="wrap grid gap-[clamp(2rem,5vw,6rem)] py-[clamp(5rem,10vw,10rem)] lg:grid-cols-[1fr_1.15fr]">
      <div className="arch h-[clamp(320px,48vw,760px)] max-lg:mx-auto max-lg:w-[min(100%,420px)]">
        <Photo name="ramkund-day" alt="People crossing the low bridge at Ramkund on a cloudy day" />
      </div>
      <div className="self-center">
        <h2 className="display text-title text-orange">{t.nearby.title}</h2>
        <div role="group" aria-label={t.nearby.title} className="mt-8 flex flex-wrap gap-2">
          {types.map((kind) => (
            <button
              key={kind}
              type="button"
              aria-pressed={kind === type}
              onClick={() => setType(kind)}
              className="pill bg-sand px-5 text-kumkum hover:bg-line aria-pressed:bg-deep aria-pressed:text-card"
            >
              {t.facilities[kind]}
            </button>
          ))}
        </div>
        {zone && (
          <p className="mt-8 text-soft">
            {t.nearby.from} <strong className="text-ink">{zone.name}</strong>
          </p>
        )}
        <div className="mt-2 min-h-[23rem]" aria-live="polite">
          {places.isError && <p className="py-4 font-semibold">{t.nearby.failed}</p>}
          {places.isLoading && <p className="py-4 text-soft">{t.nearby.loading}</p>}
          {places.data?.items.length === 0 && <p className="py-4">{t.nearby.none}</p>}
          <ul>
            {places.data?.items.map((place) => (
              <li key={place.id} className="border-b border-line">
                <a
                  href={`https://www.openstreetmap.org/directions?to=${place.location.lat}%2C${place.location.lng}`}
                  target="_blank"
                  rel="noreferrer"
                  className="group flex min-h-[4.25rem] items-center justify-between gap-6 py-3"
                >
                  <span>
                    <span className="block text-lead font-semibold group-hover:text-deep">{place.name ?? t.nearby.unnamed}</span>
                    <span className="text-soft underline decoration-line underline-offset-4">{t.nearby.map}</span>
                  </span>
                  <span className="shrink-0 font-display text-2xl text-kumkum">{distance(place.metres)}</span>
                </a>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}
