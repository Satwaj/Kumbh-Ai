import { useQuery } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";
import { api } from "../../api/client";
import type { Level } from "../../api/types";
import { Choice, ErrorNote } from "../../components/ui/Form";
import { LevelMark } from "../../components/ui/LevelMark";
import { KumbhMap } from "../../components/map/KumbhMap";
import { en } from "../../i18n/en";
import { describe, type Event } from "../events";
import { Badge, Card, count, Empty, PageTitle, Small } from "../ui";
import { useMapZones } from "../useStaffData";

type Frame = { at: string; zones: Record<string, { people: number | null; level: Level; score: number | null }> };
type Recording = { events: Event[]; frames: Frame[] };

const seconds = new Intl.DateTimeFormat("en-IN", { hour: "numeric", minute: "2-digit", second: "2-digit", timeZone: "Asia/Kolkata" });
const stamp = (iso: string) => seconds.format(new Date(iso));

export function ReplayPage() {
  const [minutes, setMinutes] = useState<"15" | "60" | "180">("15");
  const [step, setStep] = useState(0);
  const [playing, setPlaying] = useState(false);
  // Loaded once and then left alone: a recording must not change while someone watches it.
  const recording = useQuery({
    queryKey: ["replay", minutes],
    queryFn: ({ signal }) => {
      const end = new Date();
      const start = new Date(end.getTime() - Number(minutes) * 60_000);
      return api<Recording>(`/replay?${new URLSearchParams({ start: start.toISOString(), end: end.toISOString() })}`, { signal });
    },
    staleTime: Infinity,
    gcTime: 0,
  });
  const frames = recording.data?.frames ?? [];
  const frame = frames[Math.min(step, frames.length - 1)];
  const states = useMemo(() => frame && Object.entries(frame.zones).map(([zone_id, zone]) => ({ zone_id, ...zone })), [frame]);
  const zones = useMapZones(states);
  const fit = useMemo(() => ["ramkund", "tapovan", "cbs"].flatMap((id) => zones.find((zone) => zone.zone_id === id)?.centre ?? []), [zones.length]);
  const happened = recording.data?.events.filter((event) => frame && event.at <= frame.at).reverse() ?? [];

  useEffect(() => {
    if (!playing) return;
    const timer = setInterval(() => {
      setStep((now) => {
        if (now + 1 >= frames.length) setPlaying(false);
        return Math.min(now + 1, frames.length - 1);
      });
    }, 350);
    return () => clearInterval(timer);
  }, [playing, frames.length]);

  return (
    <>
      <PageTitle title="Replay" lead="What happened, step by step. Nothing here can be changed.">
        <Badge dark>REPLAY</Badge>
      </PageTitle>
      <Card className="mb-4">
        <div className="flex flex-wrap items-center gap-5">
          <Choice
            label="How far back"
            value={minutes}
            onChange={(value) => {
              setMinutes(value);
              setStep(0);
              setPlaying(false);
            }}
            options={[["15", "Last 15 minutes"], ["60", "Last hour"], ["180", "Last 3 hours"]]}
          />
          <Small onClick={() => void recording.refetch()}>Load again</Small>
        </div>
        <ErrorNote error={recording.error} />
        {frame ? (
          <div className="mt-5 flex flex-wrap items-center gap-5">
            <Small
              tone="main"
              onClick={() => {
                if (!playing && step >= frames.length - 1) setStep(0);
                setPlaying(!playing);
              }}
            >
              {playing ? "Pause" : "Play"}
            </Small>
            <input
              type="range"
              aria-label="Moment in the recording"
              aria-valuetext={stamp(frame.at)}
              min={0}
              max={frames.length - 1}
              value={Math.min(step, frames.length - 1)}
              onChange={(event) => {
                setPlaying(false);
                setStep(Number(event.target.value));
              }}
              className="h-11 min-w-60 grow accent-deep"
            />
            <strong className="text-xl tabular-nums">{stamp(frame.at)}</strong>
          </div>
        ) : (
          !recording.isPending && <Empty>Nothing was recorded in this time.</Empty>
        )}
      </Card>
      {frame && (
        <div className="grid gap-4 xl:grid-cols-[1.7fr_1fr]">
          <div className="relative">
            <KumbhMap label={`Map at ${stamp(frame.at)}, replay`} zones={zones} fit={fit} className="h-[34rem] rounded-3xl" />
            <span className="pointer-events-none absolute right-4 top-4 z-10">
              <Badge dark>REPLAY</Badge>
            </span>
          </div>
          <Card title="Up to this moment" className="xl:h-[34rem] xl:overflow-y-auto">
            {happened.length === 0 && <Empty>Nothing had happened yet.</Empty>}
            <ol>
              {happened.map((event) => (
                <li key={event.id} className="flex gap-4 border-b border-line py-2.5 last:border-0">
                  <span className="shrink-0 tabular-nums text-soft">{stamp(event.at)}</span>
                  <span className="font-medium">{describe(event)}</span>
                </li>
              ))}
            </ol>
          </Card>
          <Card title="Zones at this moment" className="xl:col-span-2">
            <ul className="grid gap-x-10 sm:grid-cols-2 xl:grid-cols-3">
              {states?.map((state) => (
                <li key={state.zone_id} className="flex items-center justify-between gap-3 border-b border-line py-2.5">
                  <strong>{en.zones[state.zone_id] ?? state.zone_id}</strong>
                  <span className="flex items-center gap-4">
                    <span className="tabular-nums">{count(state.people)}</span> <LevelMark level={state.level} />
                  </span>
                </li>
              ))}
            </ul>
          </Card>
        </div>
      )}
    </>
  );
}
