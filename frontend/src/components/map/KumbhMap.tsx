import "leaflet/dist/leaflet.css";
import { latLngBounds } from "leaflet";
import { useEffect } from "react";
import { CircleMarker, MapContainer, Polygon, Polyline, TileLayer, Tooltip, useMap } from "react-leaflet";
import type { Level, Place, Zone } from "../../api/types";
import { useText, zoneName } from "../../i18n/useText";
import { ring } from "../../lib/geo";

export type MapLine = { points: Place[]; kind: "main" | "other" };

const colour = (name: string) => getComputedStyle(document.documentElement).getPropertyValue(`--color-${name}`);
const levelColour = (level: Level) => colour(level === "no_data" ? "no-data" : level);

function FitTo({ points }: { points: Place[] }) {
  const map = useMap();
  useEffect(() => {
    if (points.length) map.fitBounds(latLngBounds(points), { padding: [36, 36], maxZoom: 17 });
  }, [map, points]);
  return null;
}

type Props = { label: string; zones: Zone[]; lines?: MapLine[]; ends?: Place[]; fit: Place[]; onZone?: (zoneId: string) => void; className?: string };

/** Zones are drawn by us, so they stay visible even when the map pictures cannot load. */
export function KumbhMap({ label, zones, lines = [], ends = [], fit, onZone, className = "" }: Props) {
  const t = useText();
  return (
    <section aria-label={label} className={`isolate overflow-hidden bg-sand ${className}`}>
      <MapContainer center={{ lat: 20.0045, lng: 73.7925 }} zoom={14} scrollWheelZoom={false} className="size-full !bg-sand !font-sans">
        <TileLayer
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        />
        {zones.map(
          (zone) =>
            zone.polygon && (
              <Polygon
                key={zone.zone_id}
                positions={ring(zone.polygon)}
                pathOptions={{ color: levelColour(zone.level), weight: 2.5, fillOpacity: 0.32 }}
                eventHandlers={onZone && { click: () => onZone(zone.zone_id) }}
              >
                <Tooltip>
                  <strong>{zoneName(t, zone)}</strong>
                  <br />
                  {t.levels[zone.level].name}
                </Tooltip>
              </Polygon>
            ),
        )}
        {lines.map(({ points, kind }) => (
          <Polyline
            key={kind}
            positions={points}
            pathOptions={
              kind === "main"
                ? { color: colour("deep"), weight: 7, opacity: 0.95 }
                : { color: colour("ink"), weight: 4, dashArray: "2 9", opacity: 0.85 }
            }
          />
        ))}
        {ends.map((place, i) => (
          <CircleMarker
            key={i}
            center={place}
            radius={9}
            pathOptions={{ color: colour("ink"), weight: 3, fillColor: colour(i ? "marigold" : "card"), fillOpacity: 1 }}
          />
        ))}
        <FitTo points={fit} />
      </MapContainer>
    </section>
  );
}
