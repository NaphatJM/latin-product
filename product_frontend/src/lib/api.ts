/** Same-origin Django API helpers. Fetch CSRF immediately before unsafe requests. */
export class ApiError extends Error {
  constructor(public readonly status: number, public readonly body: unknown) {
    super(`API request failed (${status})`);
  }
}

export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  if (!path.startsWith("/") || path.startsWith("//")) throw new Error("API path must be root-relative");
  const method = (init.method ?? "GET").toUpperCase();
  const headers = new Headers(init.headers);
  if (!["GET", "HEAD", "OPTIONS", "TRACE"].includes(method)) {
    const csrf = await fetch("/api/v1/auth/csrf/", { credentials: "same-origin", cache: "no-store" });
    if (!csrf.ok) throw new ApiError(csrf.status, null);
    const token = csrf.headers.get("X-CSRFToken");
    if (!token) throw new Error("CSRF token missing from response");
    headers.set("X-CSRFToken", token);
  }
  const response = await fetch(`/api/v1${path}`, { ...init, method, headers, credentials: "same-origin" });
  if (!response.ok) {
    const body: unknown = await response.json().catch(() => null);
    throw new ApiError(response.status, body);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}
