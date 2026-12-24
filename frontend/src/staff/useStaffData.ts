import { useMutation, useQuery, useQueryClient, type QueryKey } from "@tanstack/react-query";
import { api } from "../api/client";
import type { Zone } from "../api/types";
import { useZones } from "../hooks/usePublicData";
import type { Live, ZoneState } from "./types";

/** Reads one path. The live socket asks for it again whenever something changes. */
export function useStaff<T>(key: QueryKey, path: string, options: { enabled?: boolean; every?: number } = {}) {
  return useQuery({
    queryKey: ["staff", ...key],
    queryFn: ({ signal }) => api<T>(path, { signal }),
    enabled: options.enabled,
    refetchInterval: options.every,
    retry: 1,
  });
}

export const useLive = () => useStaff<Live>(["live"], "/live");

type Send = { path: string; method?: "POST" | "PATCH" | "PUT"; body?: unknown };

/** Does something on the server, then reloads what the staff screens show. */
export function useSend<T = unknown>() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ path, method = "POST", body }: Send) => api<T>(path, { method, body }),
    onSettled: () => client.invalidateQueries({ queryKey: ["staff"] }),
  });
}

/** The live levels put on the zone shapes, ready for the map. */
export function useMapZones(states: Pick<ZoneState, "zone_id" | "level" | "people">[] | undefined): Zone[] {
  const shapes = useZones().data ?? [];
  const now = new Map(states?.map((state) => [state.zone_id, state]));
  return shapes.map((shape) => ({ ...shape, ...pick(now.get(shape.zone_id)) }));
}

const pick = (state?: Pick<ZoneState, "level" | "people">) => (state ? { level: state.level, people: state.people } : {});
