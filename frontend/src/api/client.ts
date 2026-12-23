/** Calls our own backend. Throws an Error whose message can be shown to the person. */
export async function api<T>(path: string, options: { body?: unknown; signal?: AbortSignal } = {}): Promise<T> {
  const { body, signal } = options;
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, {
      signal,
      ...(body !== undefined && {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      }),
    });
  } catch {
    throw new Error("No connection. Check your internet and try again.");
  }
  const data: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const message = (data as { error?: { message?: string } } | null)?.error?.message;
    throw new Error(message ?? "The service is not answering. Please try again.");
  }
  return data as T;
}
