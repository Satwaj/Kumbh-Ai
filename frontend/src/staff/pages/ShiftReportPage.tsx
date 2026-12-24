import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "../../api/client";
import type { Kind, Level } from "../../api/types";
import { Choice, ErrorNote } from "../../components/ui/Form";
import { LevelMark } from "../../components/ui/LevelMark";
import { en } from "../../i18n/en";
import { time } from "../../lib/geo";
import { describe, type Event } from "../events";
import { Badge, Card, count, Empty, PageTitle, Simulated, Small } from "../ui";

type Numbers = {
  alerts: { total: number; critical: number; not_answered: number; escalated: number; minutes_to_answer: number | null };
  incidents: { total: number; done: number; by_type: Partial<Record<Kind, number>>; minutes_to_reach: number | null };
};
type Busiest = { zone_id: string; name: string; simulated: boolean; safe_capacity: number; most_people: number | null; at: string | null; worst_level: Level };
type Report = { start: string; end: string; real: Numbers; simulated: Numbers; zones: Busiest[]; counts: Record<string, number>; moments: Event[] };

const day = new Intl.DateTimeFormat("en-IN", { dateStyle: "long", timeZone: "Asia/Kolkata" });
const minutes = (value: number | null) => (value === null ? "No data" : value < 1 ? "Under 1 min" : `${Math.round(value)} min`);
const cell = "border-t border-line py-2 pr-4 align-top";

const ROWS: [name: string, value: (numbers: Numbers) => string][] = [
  ["Alerts", ({ alerts }) => count(alerts.total)],
  ["Critical alerts", ({ alerts }) => count(alerts.critical)],
  ["Alerts nobody has answered", ({ alerts }) => count(alerts.not_answered)],
  ["Alerts that had to be raised again", ({ alerts }) => count(alerts.escalated)],
  ["Usual time until an alert was answered", ({ alerts }) => minutes(alerts.minutes_to_answer)],
  ["Incidents", ({ incidents }) => count(incidents.total)],
  ["Incidents done", ({ incidents }) => count(incidents.done)],
  ["Usual time until a team arrived", ({ incidents }) => minutes(incidents.minutes_to_reach)],
  ["Kinds of incident", ({ incidents }) => Object.entries(incidents.by_type).map(([kind, total]) => `${en.kinds[kind as Kind]} ${total}`).join(", ") || "None"],
];
const COUNTS: [key: string, name: string][] = [
  ["missing_person_reported", "Missing people reported"],
  ["found_person_reported", "Found people reported"],
  ["person_found", "Matches confirmed by an officer"],
  ["plan_accepted", "Plans accepted"],
];

export function ShiftReportPage() {
  const [hours, setHours] = useState<"1" | "4" | "8" | "12">("8");
  // Made once and left alone: a report must not change while someone reads or prints it.
  const report = useQuery({
    queryKey: ["shift-report", hours],
    queryFn: ({ signal }) => api<Report>(`/report?hours=${hours}`, { signal }),
    staleTime: Infinity,
    gcTime: 0,
  });
  const data = report.data;
  return (
    <>
      <PageTitle title="Shift report" lead={data && `${day.format(new Date(data.end))}, from ${time(data.start)} to ${time(data.end)}. Prototype data, not an official record.`}>
        <div className="flex flex-wrap gap-2 print:hidden">
          <Small onClick={() => void report.refetch()}>Make again</Small>
          <Small tone="main" disabled={!data} onClick={() => window.print()}>
            Print or save as PDF
          </Small>
        </div>
      </PageTitle>
      <div className="mb-4 print:hidden">
        <Choice label="How far back" value={hours} onChange={setHours} options={[["1", "Last hour"], ["4", "4 hours"], ["8", "8 hours"], ["12", "12 hours"]]} />
      </div>
      <ErrorNote error={report.error} />
      {data && (
        <div className="grid gap-4 xl:grid-cols-2 print:block print:space-y-4">
          <Card title="Alerts and incidents">
            <table className="w-full text-left">
              <thead>
                <tr>
                  <td />
                  <th scope="col" className="pb-2 pr-4"><Badge>REAL</Badge></th>
                  <th scope="col" className="pb-2"><Simulated /></th>
                </tr>
              </thead>
              <tbody>
                {ROWS.map(([name, value]) => (
                  <tr key={name}>
                    <th scope="row" className={`${cell} font-normal`}>{name}</th>
                    <td className={`${cell} font-semibold`}>{value(data.real)}</td>
                    <td className={`${cell} font-semibold`}>{value(data.simulated)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <dl className="mt-5">
              {COUNTS.map(([key, name]) => (
                <div key={key} className="flex justify-between gap-4 border-t border-line py-2">
                  <dt>{name}</dt>
                  <dd className="font-semibold">{count(data.counts[key] ?? 0)}</dd>
                </div>
              ))}
            </dl>
          </Card>
          <Card title="Fullest moment of each zone">
            <table className="w-full text-left">
              <thead>
                <tr className="text-soft">
                  <th scope="col" className="pb-2 pr-4 font-normal">Zone</th>
                  <th scope="col" className="pb-2 pr-4 font-normal">Most people</th>
                  <th scope="col" className="pb-2 pr-4 font-normal">At</th>
                  <th scope="col" className="pb-2 font-normal">Worst level</th>
                </tr>
              </thead>
              <tbody>
                {data.zones.map((zone) => (
                  <tr key={zone.zone_id}>
                    <th scope="row" className={cell}>
                      {zone.name}
                      <span className="block text-sm font-normal text-soft">{zone.simulated ? "Simulated" : "Real"}</span>
                    </th>
                    <td className={cell}>
                      {count(zone.most_people)}
                      {zone.most_people !== null && <span className="block text-sm text-soft">{Math.round((100 * zone.most_people) / zone.safe_capacity)}% of the limit</span>}
                    </td>
                    <td className={`${cell} whitespace-nowrap`}>{zone.at ? time(zone.at) : ""}</td>
                    <td className={cell}><LevelMark level={zone.worst_level} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
          <Card title="Important moments" className="xl:col-span-2">
            {data.moments.length === 0 && <Empty>Nothing important happened in this time.</Empty>}
            <ol className="xl:columns-2 xl:gap-10">
              {data.moments.map((event) => (
                <li key={event.id} className="flex break-inside-avoid gap-4 border-b border-line py-2">
                  <span className="w-20 shrink-0 tabular-nums text-soft">{time(event.at)}</span>
                  <span className="font-medium">{describe(event)}</span>
                </li>
              ))}
            </ol>
          </Card>
        </div>
      )}
    </>
  );
}
