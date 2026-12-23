export type Place = { lat: number; lng: number };
export type Level = "low" | "moderate" | "high" | "critical" | "no_data";
export type Urgency = "low" | "medium" | "high" | "critical";
export type FacilityType = "hospital" | "pharmacy" | "toilet" | "water" | "food" | "police" | "parking";
export type Kind =
  | "crowd" | "traffic" | "medical" | "security" | "sanitation" | "water" | "electricity" | "infrastructure" | "other" | "sos";

/** GeoJSON order: [lng, lat]. Only lib/geo.ts may turn it round. */
export type GeoPolygon = { type: "Polygon"; coordinates: [number, number][][] };

export type Zone = {
  zone_id: string;
  name: string;
  mode: "real" | "simulated";
  centre: Place | null;
  polygon: GeoPolygon | null;
  people: number | null;
  level: Level;
  safe_capacity: number;
};
export type Facility = { id: string; type: FacilityType; name: string | null; location: Place; metres: number };
export type RoutePath = {
  points: Place[];
  metres: number;
  minutes: number;
  highest_risk: { zone_id: string; name: string; score: number; level: Level } | null;
  share_with_data: number;
};
export type RoutePlan = { shortest: RoutePath; options: RoutePath[]; use_option: number; warning: string | null };
export type ReportResult = { tracking_code: string; type: Kind; urgency: Urgency; needs_review: boolean };
export type Tracked = { status: string; type?: Kind; reported_at: string };
export type FamilyMember = {
  name: string;
  me: boolean;
  leader: boolean;
  location: Place | null;
  zone_id: string | null;
  seen_at: string;
  alert: string | null;
};
export type FamilyStatus = { ends_at: string; members: FamilyMember[] };
export type Account = { id: string; name: string; email: string; role: "citizen" | "field" | "admin" };
export type Band = { id: string; first_name: string; last_scan: { at: string } | null };
export type NewBand = { id: string; first_name: string; qr: string };
