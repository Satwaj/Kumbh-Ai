/** What went wrong, as a code the texts know, plus the server's own words when it has some. */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: "offline" | "server" | "busy" | "refused",
    message = "",
  ) {
    super(message);
  }
}

type Options = { method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE"; body?: unknown; signal?: AbortSignal };

/** Calls our own backend. A plain body goes as JSON, a FormData as a file upload. */
export async function api<T = void>(path: string, { method, body, signal }: Options = {}): Promise<T> {
  const isForm = body instanceof FormData;
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, {
      method: method ?? (body === undefined ? "GET" : "POST"),
      signal,
      headers: body === undefined || isForm ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : isForm ? body : JSON.stringify(body),
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new ApiError(0, "offline");
  }
  const data: unknown = response.status === 204 ? undefined : await response.json().catch(() => null);
  if (response.ok) return data as T;
  if (response.status === 429) throw new ApiError(429, "busy");
  const message = (data as { error?: { message?: string } } | null)?.error?.message;
  throw response.status < 500 && message
    ? new ApiError(response.status, "refused", message)
    : new ApiError(response.status, "server");
}
