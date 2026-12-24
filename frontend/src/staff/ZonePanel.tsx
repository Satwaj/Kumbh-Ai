import { LevelMark } from "../components/ui/LevelMark";
import { ForecastChart } from "./ForecastChart";
import type { HistoryRow, ZoneState } from "./types";
import { Badge, Card, count, Simulated } from "./ui";
import { useStaff } from "./useStaffData";

const REASONS: [key: string, name: string, most: number][] = [
  ["crowd", "People here now", 25],
  ["traffic", "Busy roads leading here", 20],
  ["incidents", "Open incidents", 20],
  ["growth", "Crowd growing fast", 15],
  ["capacity", "Expected in 30 minutes", 15],
  ["teams", "Too few free teams", 5],
];
const SOURCES: Record<string, string> = { simulator: "Simulator", telecom_sim: "Telecom (simulated)", phone: "Phones", report: "Volunteer count", camera: "Camera" };
const CONFIDENCE = { high: "High confidence", medium: "Medium confidence", low: "Low confidence" };

/** Everything about one zone: how full, how risky, why, how sure, and what comes next. */
export function ZonePanel({ zone }: { zone: ZoneState }) {
  const history = useStaff<{ items: HistoryRow[] }>(["history", zone.zone_id], `/zones/${zone.zone_id}/history?limit=40`, { every: 5000 });
  const share = zone.people === null ? null : Math.round((100 * zone.people) / zone.safe_capacity);
  return (
    <Card title={zone.name} side={zone.mode === "simulated" ? <Simulated /> : <Badge>REAL</Badge>}>
      <div className="grid gap-x-8 gap-y-6 lg:grid-cols-[1fr_1.1fr_1.5fr]">
        <div>
          <p className="text-lg">
            <LevelMark level={zone.level} />
          </p>
          <p className="mt-2 text-5xl font-semibold text-kumkum">{zone.score === null ? "No data" : Math.round(zone.score)}</p>
          <p className="text-soft">risk score out of 100</p>
          {zone.safety_rule && <p className="mt-2 font-semibold">Raised by safety rule: {zone.safety_rule === "full" ? "the zone is full" : "over 120% of the limit"}</p>}
          <p className="mt-4">
            <strong>{count(zone.people)}</strong> people
            {share !== null && `, ${share}% of ${count(zone.safe_capacity)}`}
          </p>
          {zone.confidence && <p>{CONFIDENCE[zone.confidence]}</p>}
          {zone.sources_disagree && <p className="mt-1 font-semibold text-critical">Sources disagree, please check.</p>}
          <ul className="mt-2 text-soft">
            {zone.sources.map(({ source, value }) => (
              <li key={source}>
                {SOURCES[source] ?? source}: {count(value)}
              </li>
            ))}
          </ul>
        </div>
        <div>
          <h3 className="font-semibold">Why this score</h3>
          <dl className="mt-2 space-y-2.5">
            {REASONS.map(([key, name, most]) => {
              const points = zone.reasons[key] ?? 0;
              const missing = zone.missing.includes(key);
              return (
                <div key={key}>
                  <div className="flex justify-between gap-3">
                    <dt>{name}</dt>
                    <dd className="font-semibold tabular-nums">{missing ? "No data" : `+${Math.round(points)}`}</dd>
                  </div>
                  <div aria-hidden="true" className="mt-0.5 h-1.5 rounded-full bg-sand">
                    <div className="h-full rounded-full bg-deep" style={{ width: `${(100 * points) / most}%` }} />
                  </div>
                </div>
              );
            })}
          </dl>
        </div>
        <div>
          <h3 className="font-semibold">Next hour</h3>
          {zone.forecast && (
            <p className="mt-1">
              {(["15", "30", "60"] as const).map((ahead) => (
                <span key={ahead} className="mr-5 inline-block">
                  <span className="text-soft">{ahead} min</span> <strong>{count(zone.forecast![ahead])}</strong>
                </span>
              ))}
            </p>
          )}
          <ForecastChart zone={zone} rows={history.data?.items ?? []} />
        </div>
      </div>
    </Card>
  );
}
