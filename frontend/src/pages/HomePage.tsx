import { useState } from "react";
import { CrowdNow } from "../features/home/CrowdNow";
import { Footer } from "../features/home/Footer";
import { Hero } from "../features/home/Hero";
import { Nearby } from "../features/home/Nearby";
import { SosDialog } from "../features/home/SosDialog";
import { ComingNext, SnanDates } from "../features/home/Story";
import { useZones } from "../hooks/usePublicData";
import { en as t } from "../i18n/en";

export function HomePage() {
  const zones = useZones();
  const [zoneId, setZoneId] = useState("ramkund");
  const [needsHelp, setNeedsHelp] = useState(false);
  const chosen = zones.data?.find((zone) => zone.zone_id === zoneId);

  return (
    <>
      <header className="fixed inset-x-0 top-4 z-30 px-4">
        <div className="mx-auto flex w-fit max-w-full items-center gap-2 rounded-full bg-card/95 p-1.5 pl-6 shadow-[0_6px_30px_rgb(86_24_19/0.14)]">
          <a href="#top" className="mr-4 inline-flex min-h-11 items-center whitespace-nowrap font-display text-xl tracking-tight text-kumkum">
            {t.name}
          </a>
          <nav aria-label="Main" className="hidden md:flex">
            {Object.entries(t.nav).map(([id, label]) => (
              <a key={id} href={`#${id}`} className="inline-flex min-h-11 items-center rounded-full px-4 font-medium hover:bg-sand">
                {label}
              </a>
            ))}
          </nav>
          <button type="button" onClick={() => setNeedsHelp(true)} className="pill bg-deep px-6 text-card hover:bg-kumkum">
            {t.sos.button}
          </button>
        </div>
      </header>
      <main id="top">
        <Hero onHelp={() => setNeedsHelp(true)} />
        <CrowdNow zones={zones} chosen={chosen} onChoose={setZoneId} />
        <Nearby zone={chosen} />
        <SnanDates />
        <ComingNext />
      </main>
      <Footer />
      <SosDialog open={needsHelp} onClose={() => setNeedsHelp(false)} />
    </>
  );
}
