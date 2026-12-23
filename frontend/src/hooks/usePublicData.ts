import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import type { Account, Facility, FacilityType, FamilyStatus, Zone } from "../api/types";

const FIVE_SECONDS = 5000;

/** Every zone, with new numbers every 5 seconds. */
export function useZones() {
  return useQuery({
    queryKey: ["zones"],
    queryFn: ({ signal }) => api<{ items: Zone[] }>("/zones", { signal }).then(({ items }) => items),
    refetchInterval: FIVE_SECONDS,
    retry: 1,
  });
}

/** The real places of the Kumbh. The classroom Demo Zone is left out. */
export const kumbhZones = (zones: Zone[] | undefined) => zones?.filter((zone) => zone.mode === "simulated") ?? [];

export function useNearby(zone: Zone | undefined, type: FacilityType) {
  return useQuery({
    queryKey: ["nearby", zone?.zone_id, type],
    queryFn: ({ signal }) => {
      const { lat, lng } = zone!.centre!;
      const query = new URLSearchParams({ lat: `${lat}`, lng: `${lng}`, type, limit: "5" });
      return api<{ items: Facility[] }>(`/facilities/near?${query}`, { signal }).then(({ items }) => items);
    },
    enabled: Boolean(zone?.centre),
    staleTime: Infinity,
    retry: 1,
  });
}

export function useAccount() {
  return useQuery({
    queryKey: ["account"],
    queryFn: ({ signal }) => api<Account>("/auth/me", { signal }),
    retry: false,
    staleTime: 60_000,
  });
}

export function useFamily() {
  return useQuery({
    queryKey: ["family"],
    queryFn: ({ signal }) => api<FamilyStatus>("/groups/status", { signal }),
    refetchInterval: ({ state }) => (state.data ? FIVE_SECONDS : false),
    retry: false,
  });
}
