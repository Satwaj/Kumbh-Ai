import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import type { Live, ZoneState } from "./types";

type Message = { type: string; data: unknown; at: string };
export type Connection = { connected: boolean; lastAt: string | null };

/** Which data to load again after each kind of message. */
const RELOAD: Record<string, string[]> = {
  "alert.created": ["alerts"],
  "alert.updated": ["alerts"],
  "incident.created": ["incidents", "hotspots"],
  "incident.updated": ["incidents", "suggestions"],
  "team.updated": ["teams", "staffing", "suggestions"],
  "lost.updated": ["lost"],
  "band.scanned": ["scans"],
};

/** Keeps the staff screens live. After a break it tries again, a little later each time. */
export function useSocket(): Connection {
  const client = useQueryClient();
  const [state, setState] = useState<Connection>({ connected: false, lastAt: null });

  useEffect(() => {
    let socket: WebSocket | null = null;
    let timer: ReturnType<typeof setTimeout>;
    let tries = 0;
    let stopped = false;

    const open = () => {
      socket = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws`);
      socket.onopen = () => {
        tries = 0;
        setState({ connected: true, lastAt: new Date().toISOString() });
        // Whatever happened while we were away comes from the normal API.
        void client.invalidateQueries({ queryKey: ["staff"] });
      };
      socket.onmessage = (event: MessageEvent<string>) => {
        const message = JSON.parse(event.data) as Message;
        setState({ connected: true, lastAt: message.at });
        if (message.type === "zone.updated") {
          const changed = new Map((message.data as ZoneState[]).map((zone) => [zone.zone_id, zone]));
          client.setQueryData<Live>(["staff", "live"], (old) =>
            old && { ...old, zones: old.zones.map((zone) => changed.get(zone.zone_id) ?? zone) },
          );
        }
        for (const key of RELOAD[message.type] ?? []) void client.invalidateQueries({ queryKey: ["staff", key] });
      };
      socket.onclose = () => {
        if (stopped) return;
        setState((old) => ({ ...old, connected: false }));
        tries += 1;
        timer = setTimeout(open, Math.min(5_000, 500 * 2 ** tries));
      };
    };
    open();
    return () => {
      stopped = true;
      clearTimeout(timer);
      socket?.close();
    };
  }, [client]);
  return state;
}
