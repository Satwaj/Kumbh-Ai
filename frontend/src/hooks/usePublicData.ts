import { useQuery } from "@tanstack/react-query";
import { type FacilityType, getNearby, getZones, type Zone } from "../api/public";

/** Every Kumbh zone, newest numbers every 5 seconds. The classroom Demo Zone is left out. */
export function useZones() {
  return useQuery({
    queryKey: ["zones"],
    queryFn: ({ signal }) => getZones(signal),
    select: (data) => data.items.filter((zone) => zone.mode === "simulated"),
    refetchInterval: 5000,
    retry: 1,
  });
}

export function useNearby(zone: Zone | undefined, type: FacilityType) {
  return useQuery({
    queryKey: ["nearby", zone?.zone_id, type],
    queryFn: ({ signal }) => getNearby(zone!.centre!, type, signal),
    enabled: Boolean(zone?.centre),
    staleTime: Infinity,
    retry: 1,
  });
}
