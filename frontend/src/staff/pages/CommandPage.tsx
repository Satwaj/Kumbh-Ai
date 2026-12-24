import { useMemo, useState } from "react";
import { Link } from "react-router";
import { ErrorNote } from "../../components/ui/Form";
import { LevelMark } from "../../components/ui/LevelMark";
import { KumbhMap } from "../../components/map/KumbhMap";
import { time } from "../../lib/geo";
import type { AlertRow, Incident, Live, Page, Team, ZoneState } from "../types";
import { Badge, Card, count, Empty, PageTitle, SCENARIO, Simulated, Small, smallLink, STEP } from "../ui";
import { useLive, useMapZones, useSend, useStaff } from "../useStaffData";
import { ZonePanel } from "../ZonePanel";

const clock = (minute: number) => `${String(Math.floor(minute / 60) % 24).padStart(2, "0")}:${String(minute % 60).padStart(2, "0")}`;

function SimulatorBar({ live }: { live: Live }) {
  const send = useSend();
  const { running, speed, scenario, scenarios } = live.simulation;
  const minute = live.zones.find((zone) => zone.sim_minute !== null)?.sim_minute ?? live.simulation.minute;
  const run = (path: string, body?: unknown) => send.mutate({ path, body });
  return (
    <Card className="mb-4">
      <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
        <p className="flex items-center gap-3">
          <Simulated />
          <span className="text-2xl font-semibold tabular-nums">{clock(minute)}</span>
        </p>
        <div role="group" aria-label="Scenario" className="flex flex-wrap gap-2">
          {scenarios.map((name) => (
            <Small key={name} pressed={name === scenario} disabled={send.isPending} onClick={() => run("/sim/scenario", { name })}>
              {SCENARIO[name] ?? name}
            </Small>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Small tone="main" onClick={() => run(running ? "/sim/pause" : "/sim/start")}>
            {running ? "Pause" : "Start"}
          </Small>
          <label className="flex items-center gap-2">
            Speed
            <select value={speed} onChange={(event) => run("/sim/speed", { speed: Number(event.target.value) })} className="min-h-11 rounded-full bg-sand px-3 font-semibold">
              {[1, 2, 3, 5, 10].map((value) => (
                <option key={value} value={value}>
                  {value}x
                </option>
              ))}
            </select>
          </label>
          <Small
            onClick={() => {
              if (window.confirm("Reset the demo? This removes all reports, alerts, lost-and-found cases and family groups.")) run("/demo/reset");
            }}
          >
            Reset demo
          </Small>
        </div>
      </div>
      <ErrorNote error={send.error} />
    </Card>
  );
}

function AlertList({ alerts }: { alerts: AlertRow[] | undefined }) {
  const send = useSend();
  return (
    <>
      <ErrorNote error={send.error} />
      {alerts?.length === 0 && <Empty>No open alerts. New ones appear here by themselves.</Empty>}
      <ul aria-live="polite">
        {alerts?.map((alert) => (
          <li key={alert.id} className="border-t border-line py-3 first:border-0 first:pt-0">
            <div className="flex items-start justify-between gap-3">
              <strong className="text-lg leading-snug">{alert.title}</strong>
              <LevelMark level={alert.level} />
            </div>
            <p className="text-soft">
              {time(alert.created_at)}, {STEP[alert.status]?.toLowerCase()}
              {alert.simulated && ", simulated"}
            </p>
            {alert.status === "new" && alert.escalated_at && <p className="font-semibold text-deep">Still waiting for an answer</p>}
            <div className="mt-2 flex flex-wrap gap-2">
              {alert.status === "new" && (
                <Small tone="main" disabled={send.isPending} onClick={() => send.mutate({ path: `/alerts/${alert.id}/acknowledge` })}>
                  I have seen it
                </Small>
              )}
              {alert.incident_id && alert.status !== "assigned" && alert.status !== "new" && (
                <Link to={`/control/incidents?id=${alert.incident_id}`} className={smallLink}>
                  Send a team
                </Link>
              )}
              <Small disabled={send.isPending} onClick={() => send.mutate({ path: `/alerts/${alert.id}/resolve` })}>
                Close alert
              </Small>
            </div>
          </li>
        ))}
      </ul>
    </>
  );
}

const Stat = ({ name, value, note }: { name: string; value: string; note?: string }) => (
  <Card>
    <p className="text-soft">{name}</p>
    <p className="text-[2.1rem] font-semibold leading-tight text-kumkum">{value}</p>
    {note && <p className="text-soft">{note}</p>}
  </Card>
);

export function CommandPage() {
  const live = useLive();
  const alerts = useStaff<Page<AlertRow>>(["alerts"], "/alerts");
  const incidents = useStaff<Page<Incident>>(["incidents", "open"], "/incidents");
  const teams = useStaff<{ items: Team[] }>(["teams"], "/teams");
  const [zoneId, setZoneId] = useState("ramkund");
  const zones = live.data?.zones;
  const mapZones = useMapZones(zones);
  const zone = zones?.find((state) => state.zone_id === zoneId);
  const fit = useMemo(
    () => ["ramkund", "tapovan", "cbs"].flatMap((id) => mapZones.find((z) => z.zone_id === id)?.centre ?? []),
    // The map must not jump back on every update, only when the shapes arrive.
    [mapZones.length],
  );
  if (!live.data) return live.error ? <ErrorNote error={live.error} /> : <p>Loading</p>;

  const kumbh = (zones ?? []).filter((state) => state.mode === "simulated");
  const inDanger = kumbh.filter((state) => state.level === "high" || state.level === "critical");
  const free = teams.data?.items.filter((team) => team.status === "free").length;
  const sorted = [...(zones ?? [])].sort((a: ZoneState, b: ZoneState) => (b.score ?? -1) - (a.score ?? -1));
  return (
    <>
      <PageTitle title="Command centre">
        <Badge>{live.data.email_is_on ? "Email alerts are on" : "Email alerts are off"}</Badge>
      </PageTitle>
      <SimulatorBar live={live.data} />
      <div className="mb-4 grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Stat name="People in the 8 Kumbh zones" value={count(kumbh.reduce((sum, state) => sum + (state.people ?? 0), 0))} note="Simulated" />
        <Stat name="Zones at High or Critical" value={`${inDanger.length} of ${kumbh.length}`} note={inDanger.map((state) => state.name).join(", ") || "All calm"} />
        <Stat name="Open alerts" value={count(alerts.data?.total)} note={`${incidents.data?.total ?? 0} open incidents`} />
        <Stat name="Free teams" value={teams.data ? `${free} of ${teams.data.items.length}` : "Loading"} />
      </div>
      <div className="mb-4 grid gap-4 xl:grid-cols-[1.7fr_1fr]">
        <KumbhMap
          label="Live risk map"
          zones={mapZones}
          fit={fit}
          onZone={setZoneId}
          dots={(incidents.data?.items ?? []).flatMap((item) =>
            item.location ? { id: item.id, place: item.location, kind: "incident" as const, label: `${item.type}: ${item.text ?? ""}` } : [],
          )}
          className="h-[30rem] rounded-3xl"
        />
        <Card title="Alerts" className="xl:h-[30rem] xl:overflow-y-auto">
          <AlertList alerts={alerts.data?.items} />
        </Card>
      </div>
      <div role="group" aria-label="Zone" className="mb-4 flex flex-wrap gap-2">
        {sorted.map((state) => (
          <button
            key={state.zone_id}
            type="button"
            aria-pressed={state.zone_id === zoneId}
            onClick={() => setZoneId(state.zone_id)}
            className="flex min-h-11 items-center gap-3 rounded-full border-2 border-transparent bg-card px-4 hover:border-line aria-pressed:border-kumkum"
          >
            <strong>{state.name}</strong> <LevelMark level={state.level} />
          </button>
        ))}
      </div>
      {zone && <ZonePanel zone={zone} />}
    </>
  );
}
