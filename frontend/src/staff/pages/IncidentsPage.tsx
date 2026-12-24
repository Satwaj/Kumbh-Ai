import { useMemo } from "react";
import { useSearchParams } from "react-router";
import type { Kind, Urgency } from "../../api/types";
import { ErrorNote } from "../../components/ui/Form";
import { KumbhMap } from "../../components/map/KumbhMap";
import { en } from "../../i18n/en";
import { distance, time } from "../../lib/geo";
import type { Hotspot, Incident, Page, Suggestion, Team } from "../types";
import { Badge, Card, Empty, PageTitle, Simulated, Small, STEP, UrgencyMark } from "../ui";
import { useLive, useMapZones, useSend, useStaff } from "../useStaffData";

const TREND = { up: "more than before", down: "fewer than before", same: "same as before" };

function Review({ incident }: { incident: Incident }) {
  const send = useSend();
  const change = (body: { type?: Kind; urgency?: Urgency }) => send.mutate({ path: `/incidents/${incident.id}`, method: "PATCH", body });
  const box = "min-h-11 rounded-full bg-sand px-4 font-semibold";
  return (
    <div className="flex flex-wrap gap-3">
      <label className="flex items-center gap-2">
        Type
        <select value={incident.type} disabled={send.isPending || incident.type === "sos"} onChange={(e) => change({ type: e.target.value as Kind })} className={box}>
          {(Object.keys(en.kinds) as Kind[])
            .filter((kind) => kind !== "sos" || incident.type === "sos")
            .map((kind) => (
              <option key={kind} value={kind}>
                {en.kinds[kind]}
              </option>
            ))}
        </select>
      </label>
      <label className="flex items-center gap-2">
        Urgency
        <select value={incident.urgency} disabled={send.isPending} onChange={(e) => change({ urgency: e.target.value as Urgency })} className={box}>
          {(Object.keys(en.urgencies) as Urgency[]).map((urgency) => (
            <option key={urgency} value={urgency}>
              {en.urgencies[urgency]}
            </option>
          ))}
        </select>
      </label>
      <ErrorNote error={send.error} />
    </div>
  );
}

function Dispatch({ incident, teams }: { incident: Incident; teams: Team[] | undefined }) {
  const send = useSend();
  const waiting = incident.status === "new";
  const suggestions = useStaff<{ items: Suggestion[] }>(["suggestions", incident.id], `/incidents/${incident.id}/suggestions`, { enabled: waiting });
  const team = teams?.find(({ id }) => id === incident.team_id);
  return (
    <div>
      <ErrorNote error={send.error} />
      {waiting ? (
        <>
          <h3 className="font-semibold">Nearest free teams of the right kind</h3>
          {suggestions.data?.items.length === 0 && <Empty>No free team of this kind right now.</Empty>}
          <ul>
            {suggestions.data?.items.map(({ id, name, metres }, i) => (
              <li key={id} className="flex flex-wrap items-center justify-between gap-3 border-b border-line py-2.5">
                <span>
                  <strong>{name}</strong>
                  {metres !== null && <span className="text-soft">, {distance(metres)} away</span>}
                </span>
                <Small tone={i === 0 ? "main" : "quiet"} disabled={send.isPending} onClick={() => send.mutate({ path: `/incidents/${incident.id}/assign`, body: { team_id: id } })}>
                  Send this team
                </Small>
              </li>
            ))}
          </ul>
        </>
      ) : (
        <p className="text-lg">
          <strong>{team?.name ?? "Team"}</strong>: {STEP[incident.status]?.toLowerCase()}
        </p>
      )}
      <div className="mt-4">
        <Small disabled={send.isPending} onClick={() => send.mutate({ path: `/incidents/${incident.id}`, method: "PATCH", body: { status: "resolved" } })}>
          Mark as done
        </Small>
      </div>
    </div>
  );
}

export function IncidentsPage() {
  const [query, setQuery] = useSearchParams();
  const incidents = useStaff<Page<Incident>>(["incidents", "open"], "/incidents").data;
  const teams = useStaff<{ items: Team[] }>(["teams"], "/teams").data?.items;
  const hotspots = useStaff<{ items: Hotspot[] }>(["hotspots"], "/hotspots", { every: 30_000 }).data?.items;
  const states = useLive().data?.zones;
  const zones = useMapZones(states);
  const chosen = incidents?.items.find(({ id }) => id === query.get("id")) ?? incidents?.items[0];
  const zone = states?.find(({ zone_id }) => zone_id === chosen?.zone_id)?.name;
  const place = chosen?.location;
  const fit = useMemo(() => (place ? [place] : []), [place?.lat, place?.lng]);

  return (
    <>
      <PageTitle title="Incidents and teams" lead="Most important first. The order looks at urgency, the risk in the zone, free teams and how new the report is." />
      <div className="grid gap-4 xl:grid-cols-[1fr_1.35fr]">
        <Card title={`Open incidents (${incidents?.total ?? 0})`} className="xl:max-h-[calc(100svh-9rem)] xl:overflow-y-auto">
          {incidents?.items.length === 0 && <Empty>No open incidents.</Empty>}
          <ul className="space-y-1">
            {incidents?.items.map((incident) => (
              <li key={incident.id}>
                <button
                  type="button"
                  aria-pressed={incident.id === chosen?.id}
                  onClick={() => setQuery({ id: incident.id }, { replace: true })}
                  className="w-full rounded-2xl p-3 text-left hover:bg-paper aria-pressed:bg-sand"
                >
                  <span className="flex items-center justify-between gap-3">
                    <strong className="text-lg">{en.kinds[incident.type]}</strong>
                    <UrgencyMark urgency={incident.urgency} />
                  </span>
                  <span className="line-clamp-2 block">{incident.text}</span>
                  <span className="text-soft">
                    {time(incident.created_at)}, {STEP[incident.status]?.toLowerCase()}
                    {incident.report_count > 1 && `, reported ${incident.report_count} times`}
                    {incident.needs_review && ", please check the type"}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </Card>
        <div className="space-y-4">
          {chosen && (
            <Card title={en.kinds[chosen.type]} side={chosen.simulated ? <Simulated /> : <UrgencyMark urgency={chosen.urgency} />}>
              <p className="text-xl">{chosen.text}</p>
              <p className="mb-4 mt-1 text-soft">
                {zone ?? "Outside the known zones"}
                {chosen.priority !== undefined && `, priority ${Math.round(chosen.priority)} of 100`}
                {!place && ". No location was sent."}
              </p>
              {chosen.needs_review && (
                <p className="mb-4 rounded-2xl bg-marigold px-4 py-2.5 font-semibold">The computer is not sure about this one. Please check the type and urgency.</p>
              )}
              <div className="space-y-5">
                <Review incident={chosen} />
                <Dispatch key={chosen.id} incident={chosen} teams={teams} />
              </div>
            </Card>
          )}
          <KumbhMap
            label="Incidents, teams and complaint hotspots"
            zones={zones}
            fit={fit}
            dots={[
              ...(hotspots ?? []).map((spot, i) => ({ id: `${i}`, place: spot.centre, kind: "hotspot" as const, size: 26, label: `${spot.count} complaints here` })),
              ...(teams ?? []).map((team) => ({ id: team.id, place: team.location, kind: "team" as const, label: `${team.name}, ${team.status}` })),
              ...(incidents?.items ?? []).flatMap((item) => (item.location ? { id: item.id, place: item.location, kind: "incident" as const, label: en.kinds[item.type] } : [])),
            ]}
            className="h-[26rem] rounded-3xl"
          />
          <Card title="Complaint hotspots" side={<Badge>Last 30 minutes</Badge>}>
            {hotspots?.length === 0 && <Empty>No place has 4 or more complaints close together.</Empty>}
            <ul>
              {hotspots?.map((spot, i) => (
                <li key={i} className="border-b border-line py-2.5 last:border-0">
                  <strong>{spot.count} complaints</strong>, mostly {en.kinds[spot.main_type].toLowerCase()}, {TREND[spot.trend]} ({spot.count_before})
                </li>
              ))}
            </ul>
          </Card>
        </div>
      </div>
    </>
  );
}
