import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useCallback, useState } from "react";
import { api, ApiError } from "../api/client";
import type { FamilyStatus } from "../api/types";
import { Page } from "../components/layout/Page";
import { Button, Choice, CodeCard, ErrorNote, Input, Panel } from "../components/ui/Form";
import { useFamily, useZones } from "../hooks/usePublicData";
import { useEvery, useScreenOn } from "../hooks/usePhone";
import { useText, zoneName } from "../i18n/useText";
import { findPosition, time } from "../lib/geo";

const CODE = "family-code";

function Enter() {
  const t = useText();
  const client = useQueryClient();
  const [mode, setMode] = useState<"create" | "join">("create");
  const enter = useMutation({
    mutationFn: async (form: FormData) => {
      const name = String(form.get("name"));
      const code = String(form.get("code") ?? "").trim().toUpperCase();
      if (mode === "join") {
        await api("/groups/join", { body: { name, code } });
        sessionStorage.setItem(CODE, code);
      } else {
        const group = await api<{ code: string }>("/groups", { body: { name } });
        sessionStorage.setItem(CODE, group.code);
      }
    },
    onSuccess: () => client.invalidateQueries({ queryKey: ["family"] }),
  });
  return (
    <Panel className="max-w-2xl">
      <Choice label={t.family.title} value={mode} onChange={setMode} options={[["create", t.family.create], ["join", t.family.join]]} />
      <form
        className="mt-7 space-y-5"
        onSubmit={(event) => {
          event.preventDefault();
          enter.mutate(new FormData(event.currentTarget));
        }}
      >
        <Input label={t.family.yourName} name="name" required maxLength={40} autoComplete="given-name" />
        {mode === "join" && <Input label={t.family.groupCode} name="code" required minLength={6} maxLength={6} autoComplete="off" autoCapitalize="characters" />}
        <ErrorNote error={enter.error} />
        <Button type="submit" disabled={enter.isPending}>
          {mode === "create" ? t.family.create : t.family.join}
        </Button>
        <p className="text-soft">{t.family.onlyMembers}</p>
      </form>
    </Panel>
  );
}

function Group({ group }: { group: FamilyStatus }) {
  const t = useText();
  const client = useQueryClient();
  const zones = useZones().data;
  const [sharing, setSharing] = useState(false);
  const [noPlace, setNoPlace] = useState(false);
  const code = sessionStorage.getItem(CODE);

  const sendPlace = useCallback(async () => {
    const position = await findPosition();
    setNoPlace(!position);
    // A failed send is not shown: the next one follows in 10 seconds.
    if (position) await api("/groups/position", { body: position }).catch(() => {});
    void client.invalidateQueries({ queryKey: ["family"] });
  }, [client]);
  useEvery(sharing, 10, sendPlace);
  useScreenOn(sharing);

  const leave = useMutation({
    mutationFn: () => api("/groups/leave", { method: "POST" }),
    onSuccess: () => {
      sessionStorage.removeItem(CODE);
      return client.resetQueries({ queryKey: ["family"] });
    },
  });
  const place = (zoneId: string | null) => {
    const zone = zones?.find((z) => z.zone_id === zoneId);
    return zone && zoneName(t, zone);
  };

  return (
    <div className="grid items-start gap-4 lg:grid-cols-[1.4fr_1fr]">
      <Panel>
        <h2 className="display text-[clamp(1.7rem,2.6vw,2.5rem)] text-kumkum">{t.family.members}</h2>
        <ul className="mt-4" aria-live="polite">
          {group.members.map((member, i) => (
            <li key={i} className={`flex flex-wrap items-center justify-between gap-3 border-b border-line py-4 ${member.alert ? "-mx-4 rounded-2xl border-l-4 border-l-critical bg-paper px-4" : ""}`}>
              <span>
                <strong className="text-lead">{member.name}</strong>
                <span className="text-soft">
                  {member.me && ` ${t.family.me}`}
                  {member.me && member.leader && ","}
                  {member.leader && ` ${t.family.leader}`}
                </span>
                <span className="block text-soft">
                  {member.location || member.zone_id
                    ? `${place(member.zone_id) ?? ""} ${t.family.seen} ${time(member.seen_at)}`
                    : t.family.never}
                </span>
              </span>
              {member.alert ? (
                <strong className="text-critical">{t.family.alerts[member.alert]}</strong>
              ) : (
                (member.location || member.zone_id) && <span className="font-semibold text-low">{t.family.fine}</span>
              )}
            </li>
          ))}
        </ul>
        <div className="mt-6 space-y-3">
          <Button tone={sharing ? "quiet" : "main"} onClick={() => setSharing(!sharing)}>
            {sharing ? t.family.stop : t.family.start}
          </Button>
          {sharing && <p role="status">{noPlace ? t.common.noPlace : t.family.sharing}</p>}
        </div>
      </Panel>
      <div className="space-y-5">
        {code && <CodeCard label={t.family.groupCode} code={code} help={t.family.share} />}
        <Panel className="space-y-4 !bg-sand">
          <p>{t.family.onlyMembers}</p>
          <p>
            {t.family.ends} <strong>{time(group.ends_at)}</strong>
          </p>
          <ErrorNote error={leave.error} />
          <Button tone="quiet" disabled={leave.isPending} onClick={() => leave.mutate()}>
            {t.family.leave}
          </Button>
        </Panel>
      </div>
    </div>
  );
}

export function FamilyPage() {
  const t = useText();
  const family = useFamily();
  const notInGroup = family.error instanceof ApiError && family.error.status === 404;
  return (
    <Page title={t.family.title} lead={t.family.lead} photo="boats">
      {notInGroup ? <Enter /> : family.data ? <Group group={family.data} /> : family.error ? <ErrorNote error={family.error} /> : <Panel>{t.common.loading}</Panel>}
    </Page>
  );
}
