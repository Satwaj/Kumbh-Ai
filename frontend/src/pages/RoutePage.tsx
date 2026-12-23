import { useMutation } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { api } from "../api/client";
import type { RoutePath, RoutePlan } from "../api/types";
import { Page } from "../components/layout/Page";
import { KumbhMap } from "../components/map/KumbhMap";
import { Button, ErrorNote, Panel } from "../components/ui/Form";
import { LevelMark } from "../components/ui/LevelMark";
import { PlacePicker, type Spot } from "../components/ui/PlacePicker";
import { kumbhZones, useZones } from "../hooks/usePublicData";
import { fill, useText, zoneName } from "../i18n/useText";
import { distance } from "../lib/geo";

function PathCard({ name, path, dashed }: { name: string; path: RoutePath; dashed?: boolean }) {
  const t = useText();
  const share = Math.round(path.share_with_data * 100);
  return (
    <div className="border-t border-line pt-5">
      <h2 className="flex items-center gap-3 text-lead font-semibold">
        <span aria-hidden="true" className={`w-10 border-t-[6px] ${dashed ? "border-dotted border-ink" : "border-deep"}`} />
        {name}
      </h2>
      <p className="display mt-3 text-[clamp(2.2rem,3.6vw,3.4rem)] text-kumkum">
        {path.minutes} {t.route.minutes}
        <span className="ml-3 font-sans text-lead tracking-normal text-soft">{distance(path.metres)}</span>
      </p>
      <p className="mt-2 flex flex-wrap items-center gap-x-3">
        {path.highest_risk ? (
          <>
            <span className="text-soft">{t.route.risk}:</span> {zoneName(t, path.highest_risk)} <LevelMark level={path.highest_risk.level} />
          </>
        ) : (
          <LevelMark level="no_data" />
        )}
      </p>
      <p className="mt-1 text-soft">{path.highest_risk ? fill(t.route.known, { share }) : t.route.noRisk}</p>
    </div>
  );
}

export function RoutePage() {
  const t = useText();
  const zones = kumbhZones(useZones().data);
  const [start, setStart] = useState<Spot | null>(null);
  const [goal, setGoal] = useState<Spot | null>(null);
  const search = useMutation({
    mutationFn: (ends: { start: Spot; goal: Spot }) =>
      api<RoutePlan>("/routes", { body: { start: ends.start.place, goal: ends.goal.place } }),
  });
  const samePlace = Boolean(start?.zoneId && start.zoneId === goal?.zoneId);
  const plan = search.data;
  const ours = plan?.options[plan.use_option];
  const same = plan && ours && ours.metres === plan.shortest.metres;
  const fit = useMemo(
    () => (plan && ours ? [...ours.points, ...plan.shortest.points] : [start?.place, goal?.place].filter((place) => place !== undefined)),
    [plan, ours, start, goal],
  );
  const change = (set: (spot: Spot | null) => void) => (spot: Spot | null) => {
    set(spot);
    search.reset(); // an old route must not stay on the map for new places
  };

  return (
    <Page title={t.route.title} lead={t.route.lead} photo="procession">
      <div className="grid gap-4 lg:grid-cols-[minmax(22rem,1fr)_1.6fr]">
        <Panel>
          <form
            className="space-y-3"
            onSubmit={(event) => {
              event.preventDefault();
              if (start && goal) search.mutate({ start, goal });
            }}
          >
            <PlacePicker label={t.route.from} value={start} onChange={change(setStart)} />
            <PlacePicker label={t.route.to} value={goal} onChange={change(setGoal)} allowHere={false} />
            <Button type="submit" disabled={!start || !goal || samePlace || search.isPending} className="w-full">
              {search.isPending ? t.common.loading : t.route.find}
            </Button>
          </form>
          <div aria-live="polite" className="mt-6 space-y-6">
            {samePlace && <p>{t.route.samePlace}</p>}
            <ErrorNote error={search.error} />
            {!plan && !samePlace && !search.error && <p className="text-soft">{t.route.empty}</p>}
            {plan && ours && (
              <>
                {plan.warning && (
                  <p role="alert" className="rounded-2xl border-l-4 border-critical bg-paper px-4 py-3 font-semibold">
                    {t.route.warning}
                  </p>
                )}
                <PathCard name={t.route.recommended} path={ours} />
                {plan.use_option > 0 && <p>{t.route.spread}</p>}
                {same ? <p className="font-semibold">{t.route.same}</p> : <PathCard name={t.route.shortest} path={plan.shortest} dashed />}
                <p className="text-sm text-soft">
                  {t.common.simulated}: {t.crowd.simulatedHelp}
                </p>
              </>
            )}
          </div>
        </Panel>
        <KumbhMap
          label={t.route.map}
          zones={zones}
          fit={fit}
          ends={[start?.place, goal?.place].filter((place) => place !== undefined)}
          lines={plan && ours ? [...(same ? [] : [{ kind: "other" as const, points: plan.shortest.points }]), { kind: "main", points: ours.points }] : []}
          className="h-[min(78svh,46rem)] rounded-[var(--radius-block)] max-lg:h-[62svh]"
        />
      </div>
    </Page>
  );
}
