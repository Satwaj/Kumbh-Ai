import { useState } from "react";
import { CrowdNow } from "../features/home/CrowdNow";
import { Hero } from "../features/home/Hero";
import { Nearby } from "../features/home/Nearby";
import { SnanDates, Together } from "../features/home/Story";
import { kumbhZones, useZones } from "../hooks/usePublicData";
import { useText } from "../i18n/useText";

export function HomePage() {
  const t = useText();
  const query = useZones();
  const zones = kumbhZones(query.data);
  const [zoneId, setZoneId] = useState("ramkund");
  const chosen = zones.find((zone) => zone.zone_id === zoneId);
  return (
    <>
      <title>{t.name}</title>
      <Hero />
      <CrowdNow zones={zones} error={query.error} onRetry={() => void query.refetch()} chosen={chosen} onChoose={setZoneId} />
      <Nearby zone={chosen} />
      <SnanDates />
      <Together />
    </>
  );
}
