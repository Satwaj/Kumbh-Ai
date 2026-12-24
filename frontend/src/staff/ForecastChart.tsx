import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { HistoryRow, ZoneState } from "./types";
import { count } from "./ui";

type Point = { minute: number; people?: number; forecast?: number };

const clock = (minute: number) => `${String(Math.floor(minute / 60) % 24).padStart(2, "0")}:${String(minute % 60).padStart(2, "0")}`;

/** Newest first in, today's rows out. A reset starts a new day, so older days are cut off. */
function today(rows: HistoryRow[], now: number): Point[] {
  const points: Point[] = [];
  let next = now + 1;
  for (const { sim_minute: minute, people } of rows) {
    if (minute === null || people === null || minute > next) break;
    if (minute < next) points.push({ minute, people });
    next = minute;
  }
  return points.reverse();
}

function Hint({ active, payload }: { active?: boolean; payload?: readonly { payload: Point }[] }) {
  const point = payload?.[0]?.payload;
  if (!active || !point) return null;
  return (
    <div className="rounded-xl bg-ink px-3 py-2 text-sm text-paper">
      <strong className="block text-base">{count(point.people ?? point.forecast)} people</strong>
      {clock(point.minute)}
      {point.people === undefined && ", forecast"}
    </div>
  );
}

/** One line: what was counted, then the forecast as dashes. The safe limit is a labelled rule. */
export function ForecastChart({ zone, rows }: { zone: ZoneState; rows: HistoryRow[] }) {
  if (zone.sim_minute === null || !zone.forecast || zone.people === null) {
    return <p className="py-10 text-soft">{zone.forecast_note === "model_unavailable" ? "The forecast model is not available." : "Not enough history for a forecast."}</p>;
  }
  const now = zone.sim_minute;
  const points: Point[] = [
    ...today(rows, now).filter((point) => point.minute < now),
    { minute: now, people: zone.people, forecast: zone.people },
    ...([15, 30, 60] as const).map((ahead) => ({ minute: now + ahead, forecast: zone.forecast![`${ahead}`] })),
  ];
  const top = Math.max(zone.safe_capacity, ...points.map((point) => point.people ?? point.forecast ?? 0));
  return (
    <figure>
      <div className="h-60">
        <ResponsiveContainer>
          <LineChart data={points} margin={{ top: 22, right: 14, left: 4, bottom: 0 }}>
            <CartesianGrid vertical={false} stroke="var(--color-sand)" />
            <XAxis dataKey="minute" type="number" domain={["dataMin", "dataMax"]} tickFormatter={clock} tickCount={6} stroke="var(--color-line)" tick={{ fill: "var(--color-soft)", fontSize: 13 }} tickLine={false} />
            <YAxis domain={[0, Math.ceil((top * 1.08) / 1000) * 1000]} tickFormatter={(value: number) => count(value)} width={56} axisLine={false} tickLine={false} tick={{ fill: "var(--color-soft)", fontSize: 13 }} />
            <Tooltip content={<Hint />} cursor={{ stroke: "var(--color-soft)" }} />
            <ReferenceLine y={zone.safe_capacity} stroke="var(--color-ink)" label={{ value: `Safe limit ${count(zone.safe_capacity)}`, position: "insideTopLeft", dy: -20, fill: "var(--color-ink)", fontSize: 13, fontWeight: 600 }} />
            <Line dataKey="people" stroke="var(--color-deep)" strokeWidth={2.5} dot={false} isAnimationActive={false} />
            <Line dataKey="forecast" stroke="var(--color-deep)" strokeWidth={2.5} strokeDasharray="5 5" dot={{ r: 4, fill: "var(--color-card)", strokeDasharray: "0" }} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <figcaption className="mt-2 flex flex-wrap gap-x-6 gap-y-1">
        <span className="flex items-center gap-2">
          <span aria-hidden="true" className="w-6 border-t-[3px] border-deep" /> People so far
        </span>
        <span className="flex items-center gap-2">
          <span aria-hidden="true" className="w-6 border-t-[3px] border-dashed border-deep" /> Forecast
        </span>
      </figcaption>
    </figure>
  );
}
