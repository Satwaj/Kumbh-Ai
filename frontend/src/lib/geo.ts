import type { GeoPolygon, Place } from "../api/types";

/** The one place that turns GeoJSON [lng, lat] into the {lat, lng} that Leaflet uses. */
export const ring = (polygon: GeoPolygon): Place[] => (polygon.coordinates[0] ?? []).map(([lng, lat]) => ({ lat, lng }));

export const distance = (metres: number) => (metres < 1000 ? `${metres} m` : `${(metres / 1000).toFixed(1)} km`);

/** Metres in a straight line. Exact enough inside one district. */
export function apart(a: Place, b: Place): number {
  const metresPerDegree = 111_195;
  const east = (b.lng - a.lng) * Math.cos((((a.lat + b.lat) / 2) * Math.PI) / 180);
  return Math.round(Math.hypot(b.lat - a.lat, east) * metresPerDegree);
}

export type Position = Place & { accuracy: number };

/** The phone's place, or null when it is refused or slow. Nothing may wait for GPS for long. */
export function findPosition(): Promise<Position | null> {
  return new Promise((done) => {
    if (!navigator.geolocation) return done(null);
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => done({ lat: coords.latitude, lng: coords.longitude, accuracy: coords.accuracy }),
      () => done(null),
      { enableHighAccuracy: true, timeout: 7000, maximumAge: 20_000 },
    );
  });
}

const clock = new Intl.DateTimeFormat("en-IN", { hour: "numeric", minute: "2-digit", timeZone: "Asia/Kolkata" });
export const time = (iso: string) => clock.format(new Date(iso));
