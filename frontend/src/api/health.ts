export type ServiceState = "ok" | "unavailable";

export type Health = {
  status: "ok" | "degraded";
  api: ServiceState;
  database: ServiceState;
  models: Record<string, ServiceState>;
};

export async function getHealth(signal: AbortSignal): Promise<Health> {
  const response = await fetch("/api/v1/health", { signal });
  if (!response.ok) throw new Error(`Health check failed with ${response.status}`);
  return (await response.json()) as Health;
}
