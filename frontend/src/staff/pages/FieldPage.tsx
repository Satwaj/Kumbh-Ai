import { useState } from "react";
import type { Account } from "../../api/types";
import { Button, ErrorNote, Input } from "../../components/ui/Form";
import { KumbhMap } from "../../components/map/KumbhMap";
import { en } from "../../i18n/en";
import { time } from "../../lib/geo";
import { Paused } from "../StaffApp";
import type { Incident, Page } from "../types";
import { Card, STEP, UrgencyMark } from "../ui";
import { useLive, useMapZones, useSend, useStaff } from "../useStaffData";

const NEXT: Partial<Record<Incident["status"], { status: string; label: string }>> = {
  assigned: { status: "accepted", label: "Accept, we are going" },
  accepted: { status: "reached", label: "We have arrived" },
  reached: { status: "resolved", label: "Done" },
};

function Task({ task }: { task: Incident }) {
  const send = useSend();
  const live = useLive().data?.zones;
  const zones = useMapZones(live);
  const next = NEXT[task.status];
  const place = task.location;
  return (
    <Card title={en.kinds[task.type]} side={<UrgencyMark urgency={task.urgency} />}>
      <p className="text-2xl font-semibold leading-snug">{task.text}</p>
      <p className="mt-1 text-soft">
        {task.zone_id && `${en.zones[task.zone_id] ?? task.zone_id}, `}
        {time(task.created_at)}
      </p>
      <p className="mt-3 text-lg">
        Now: <strong>{STEP[task.status]}</strong>
      </p>
      {place ? (
        <>
          <TaskMap place={place} zones={zones} />
          <a
            href={`https://www.openstreetmap.org/directions?to=${place.lat}%2C${place.lng}`}
            target="_blank"
            rel="noreferrer"
            className="pill mt-3 w-full border-2 border-kumkum text-kumkum"
          >
            Show me the way
          </a>
        </>
      ) : (
        <p className="mt-3 font-semibold">No location was sent. Ask the control room.</p>
      )}
      <ErrorNote error={send.error} />
      {next && (
        <Button disabled={send.isPending} onClick={() => send.mutate({ path: `/incidents/${task.id}`, method: "PATCH", body: { status: next.status } })} className="mt-3 min-h-16 w-full text-xl">
          {next.label}
        </Button>
      )}
    </Card>
  );
}

function TaskMap({ place, zones }: { place: { lat: number; lng: number }; zones: ReturnType<typeof useMapZones> }) {
  // Kept in state so that live updates do not move the map under someone's finger.
  const [fit] = useState([place]);
  return <KumbhMap label="Where the task is" zones={zones} fit={fit} dots={[{ id: "task", place, kind: "incident", label: "Your task", size: 10 }]} className="mt-4 h-64 rounded-2xl" />;
}

function CrowdCount() {
  const send = useSend();
  return (
    <Card title="Count people in the Demo Zone">
      <form
        className="space-y-4"
        onSubmit={(event) => {
          event.preventDefault();
          const form = event.currentTarget;
          const people = Number(new FormData(form).get("people"));
          send.mutate({ path: "/volunteer-reports", body: { zone_id: "demo", people } }, { onSuccess: () => form.reset() });
        }}
      >
        <Input label="About how many people do you see?" name="people" type="number" inputMode="numeric" min={0} max={100000} required />
        <Button type="submit" tone="quiet" disabled={send.isPending}>
          Send the count
        </Button>
        <p role="status">{send.isSuccess && "Sent. Thank you. It counts for 10 minutes."}</p>
        <ErrorNote error={send.error} />
      </form>
    </Card>
  );
}

export function FieldPage({ account, onSignOut }: { account: Account; onSignOut: () => void }) {
  const tasks = useStaff<Page<Incident>>(["incidents", "mine"], "/incidents").data?.items;
  return (
    <main className="mx-auto max-w-xl space-y-4 p-4 pb-12">
      <title>{`${account.name} | Field team`}</title>
      <header className="flex items-center justify-between gap-4 pt-2">
        <h1 className="display text-4xl text-orange">{account.name}</h1>
        <button type="button" onClick={onSignOut} className="min-h-11 underline underline-offset-4">
          Sign out
        </button>
      </header>
      <Paused />
      <div aria-live="polite" className="space-y-4">
        {tasks?.map((task) => <Task key={task.id} task={task} />)}
        {tasks?.length === 0 && (
          <Card>
            <p className="text-xl font-semibold">No task right now</p>
            <p className="mt-1 text-soft">Keep this page open. A new task appears by itself.</p>
          </Card>
        )}
      </div>
      <CrowdCount />
    </main>
  );
}
