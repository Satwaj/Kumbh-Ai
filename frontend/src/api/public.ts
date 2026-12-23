import { api } from "./client";

export type Place = { lat: number; lng: number };
export type Level = "low" | "moderate" | "high" | "critical" | "no_data";
export type Zone = {
  zone_id: string;
  name: string;
  mode: "real" | "simulated";
  centre: Place | null;
  people: number | null;
  level: Level;
  safe_capacity: number;
};
export type FacilityType = "hospital" | "pharmacy" | "toilet" | "water" | "food" | "police" | "parking";
export type Facility = {
  id: string;
  type: FacilityType;
  name: string | null;
  location: Place;
  metres: number;
};

export const getZones = (signal: AbortSignal) => api<{ items: Zone[] }>("/zones", { signal });

export const getNearby = (place: Place, type: FacilityType, signal: AbortSignal) =>
  api<{ items: Facility[] }>(
    `/facilities/near?${new URLSearchParams({ lat: `${place.lat}`, lng: `${place.lng}`, type, limit: "5" })}`,
    { signal },
  );

export const sendSos = (place: Place | null) =>
  api<{ id: string; status: string }>("/sos", { body: place ? { place } : {} });
