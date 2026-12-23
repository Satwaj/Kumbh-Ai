import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router";
import { api, ApiError } from "../api/client";
import { Page } from "../components/layout/Page";
import { Button, ErrorNote, Panel } from "../components/ui/Form";
import { LevelMark } from "../components/ui/LevelMark";
import { useFamily, useZones } from "../hooks/usePublicData";
import { useEvery, useScreenOn } from "../hooks/usePhone";
import { fill, useText, zoneName } from "../i18n/useText";
import { findPosition } from "../lib/geo";

const DEMO = "demo";

export function JoinPage() {
  const t = useText();
  const client = useQueryClient();
  const token = useSearchParams()[0].get("token");
  const zones = useZones().data;
  const zoneId = token?.slice(0, token.lastIndexOf(".")) ?? null;
  const zone = zones?.find((z) => z.zone_id === zoneId);
  const demo = zones?.find((z) => z.zone_id === DEMO);
  const inFamily = Boolean(useFamily().data);
  const [joined, setJoined] = useState(false);
  const [noPlace, setNoPlace] = useState(false);

  const join = useMutation({
    mutationFn: async () => {
      setNoPlace(false);
      const position = token ? null : await findPosition();
      if (!token && !position) {
        setNoPlace(true);
        return;
      }
      await api("/presence/join", { body: token ? { token } : position });
      setJoined(true);
      void client.invalidateQueries({ queryKey: ["zones"] });
    },
  });
  const tellFamily = useMutation({ mutationFn: () => api("/groups/position", { body: { token } }) });

  const beat = useCallback(() => {
    api("/presence/heartbeat", { method: "POST" }).catch((error: unknown) => {
      // Offline for a moment is fine. Refused means the server forgot us, so ask to join again.
      if (error instanceof ApiError && error.code === "refused") setJoined(false);
    });
  }, []);
  useEvery(joined, 5, beat);
  useScreenOn(joined);
  useEffect(() => {
    if (!joined) return;
    const goodbye = () => navigator.sendBeacon("/api/v1/presence/leave");
    window.addEventListener("pagehide", goodbye);
    return () => window.removeEventListener("pagehide", goodbye);
  }, [joined]);

  const leave = async () => {
    setJoined(false);
    await api("/presence/leave", { method: "POST" }).catch(() => {});
    void client.invalidateQueries({ queryKey: ["zones"] });
  };
  const counts = !token || zoneId === DEMO;

  return (
    <Page title={t.join.title} lead={t.join.lead} photo="pilgrims">
      <Panel className="max-w-3xl space-y-6">
        {joined && demo ? (
          <div aria-live="polite" className="space-y-5">
            <h2 className="display text-[clamp(1.9rem,3vw,3rem)] text-kumkum">{fill(t.join.joined, { zone: zoneName(t, demo) })}</h2>
            <p>
              <span className="display text-[clamp(4rem,12vw,8rem)] text-orange">{demo.people ?? 0}</span>
              <span className="block text-lead text-soft">{t.join.inZone}</span>
            </p>
            <p className="text-lead">
              <LevelMark level={demo.level} />
            </p>
            <p>{t.join.keepOpen}</p>
            <Button tone="quiet" onClick={() => void leave()}>
              {t.join.leave}
            </Button>
          </div>
        ) : (
          <>
            {counts ? (
              <Button onClick={() => join.mutate()} disabled={join.isPending}>
                {token ? fill(t.join.byCode, { zone: zone ? zoneName(t, zone) : "" }) : t.join.byPlace}
              </Button>
            ) : (
              zone && <p>{fill(t.join.notCounted, { zone: zoneName(t, zone) })}</p>
            )}
            {!token && <p className="text-soft">{t.join.noCode}</p>}
            {noPlace && <p role="alert">{t.common.noPlace}</p>}
            <ErrorNote error={join.error} />
          </>
        )}
        {token && inFamily && zone && (
          <div aria-live="polite" className="border-t border-line pt-6">
            {tellFamily.isSuccess ? (
              <p className="font-semibold">{fill(t.join.familyDone, { zone: zoneName(t, zone) })}</p>
            ) : (
              <Button tone="quiet" onClick={() => tellFamily.mutate()} disabled={tellFamily.isPending}>
                {t.join.family}
              </Button>
            )}
            <ErrorNote error={tellFamily.error} />
          </div>
        )}
      </Panel>
    </Page>
  );
}
