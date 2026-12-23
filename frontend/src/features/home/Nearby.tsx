import { useState } from "react";
import type { FacilityType, Zone } from "../../api/types";
import { Choice } from "../../components/ui/Form";
import { Photo } from "../../components/ui/Photo";
import { useNearby } from "../../hooks/usePublicData";
import { useText, zoneName } from "../../i18n/useText";
import { distance } from "../../lib/geo";

const types: FacilityType[] = ["hospital", "pharmacy", "toilet", "water", "food", "police", "parking"];

export function Nearby({ zone }: { zone: Zone | undefined }) {
  const t = useText();
  const [type, setType] = useState<FacilityType>("hospital");
  const places = useNearby(zone, type);
  return (
    <section id="nearby" className="wrap grid gap-[clamp(2rem,5vw,6rem)] py-[clamp(5rem,10vw,10rem)] lg:grid-cols-[1fr_1.15fr]">
      <div className="arch h-[clamp(320px,48vw,760px)] max-lg:mx-auto max-lg:w-[min(100%,420px)]">
        <Photo name="ramkund-day" alt="People crossing the low bridge at Ramkund on a cloudy day" />
      </div>
      <div className="self-center">
        <h2 className="display text-title text-orange">{t.nearby.title}</h2>
        <div className="mt-8">
          <Choice label={t.nearby.title} value={type} onChange={setType} options={types.map((kind) => [kind, t.facilities[kind]])} />
        </div>
        {zone && (
          <p className="mt-8 text-soft">
            {t.nearby.from} <strong className="text-ink">{zoneName(t, zone)}</strong>
          </p>
        )}
        <div className="mt-2 min-h-[23rem]" aria-live="polite">
          {places.isError && <p className="py-4 font-semibold">{t.nearby.failed}</p>}
          {places.isLoading && <p className="py-4 text-soft">{t.common.loading}</p>}
          {places.data?.length === 0 && <p className="py-4">{t.nearby.none}</p>}
          <ul>
            {places.data?.map((place) => (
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
