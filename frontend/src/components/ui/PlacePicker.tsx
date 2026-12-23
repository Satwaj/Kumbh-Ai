import { useState } from "react";
import type { Place } from "../../api/types";
import { kumbhZones, useZones } from "../../hooks/usePublicData";
import { useText, zoneName } from "../../i18n/useText";
import { findPosition } from "../../lib/geo";
import { Select } from "./Form";

export type Spot = { zoneId: string | null; place: Place };

type Props = { label: string; value: Spot | null; onChange: (spot: Spot | null) => void; allowHere?: boolean };

/** Choose one of the Kumbh places, or use the phone's own location. */
export function PlacePicker({ label, value, onChange, allowHere = true }: Props) {
  const t = useText();
  const zones = kumbhZones(useZones().data);
  const [gps, setGps] = useState<"idle" | "looking" | "failed">("idle");

  const choose = async (choice: string) => {
    setGps("idle");
    if (choice !== "here") {
      const centre = zones.find((zone) => zone.zone_id === choice)?.centre;
      onChange(centre ? { zoneId: choice, place: centre } : null);
      return;
    }
    setGps("looking");
    onChange(null);
    const position = await findPosition();
    setGps(position ? "idle" : "failed");
    if (position) onChange({ zoneId: null, place: { lat: position.lat, lng: position.lng } });
  };

  const chosen = value ? (value.zoneId ?? "here") : gps === "looking" ? "here" : "";
  return (
    <div>
      <Select label={label} value={chosen} onChange={(event) => void choose(event.target.value)}>
        <option value="">{t.common.choose}</option>
        {allowHere && <option value="here">{t.common.here}</option>}
        {zones.map((zone) => (
          <option key={zone.zone_id} value={zone.zone_id}>
            {zoneName(t, zone)}
          </option>
        ))}
      </Select>
      <p role="status" className="mt-1 text-soft">
        {gps === "looking" && t.common.locating}
        {gps === "failed" && t.common.noPlace}
      </p>
    </div>
  );
}
