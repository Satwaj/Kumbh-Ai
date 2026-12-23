import { useQuery } from "@tanstack/react-query";
import { getHealth, type ServiceState } from "../api/health";

export type ShownState = ServiceState | "checking" | "unknown";

export type HealthView = { api: ShownState; database: ShownState };

/** Asks the backend every 5 seconds. If the API is silent, the database state is unknown, not bad. */
export function useHealth(): HealthView {
  const { data, isError, isPending } = useQuery({
    queryKey: ["health"],
    queryFn: ({ signal }) => getHealth(signal),
    refetchInterval: 5000,
    retry: false,
  });
  if (isPending) return { api: "checking", database: "checking" };
  if (isError) return { api: "unavailable", database: "unknown" };
  return { api: data.api, database: data.database };
}
