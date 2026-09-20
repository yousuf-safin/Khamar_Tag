/**
 * The single place the web app talks to the API.
 *
 * The wire format is snake_case and stays that way in `types/api.ts`, which is
 * generated from the OpenAPI schema. Converting to camelCase here would mean
 * hand-maintaining a second set of types for no gain, so components read the
 * snake_case fields directly — that is the client boundary the brief asks for,
 * and it is drawn at this file.
 */

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

const TOKEN_KEY = "khamar.token";
const FARM_ID_KEY = "khamar.farmId";

export class ApiError extends Error {
  readonly status: number;
  readonly detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

/** Reading storage throws in some privacy modes; a signed-out app is the right fallback. */
export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  try {
    // An empty string is not a token. Returning it would send an empty
    // Authorization header and, worse, satisfy the signed-in guard.
    return window.localStorage.getItem(TOKEN_KEY) || null;
  } catch {
    return null;
  }
}

export function setToken(token: string | null): void {
  if (typeof window === "undefined") return;
  try {
    if (token) window.localStorage.setItem(TOKEN_KEY, token);
    else window.localStorage.removeItem(TOKEN_KEY);
  } catch {
    /* nothing we can do, and nothing that should break the page */
  }
}

/** Which farm requests act on — irrelevant for an account on exactly one
 * farm (every account today), needed once someone belongs to more than one.
 * See POST /me/farms/{id}/switch and app/api/deps.py:current_member. */
export function getFarmId(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem(FARM_ID_KEY) || null;
  } catch {
    return null;
  }
}

export function setFarmId(farmId: string | null): void {
  if (typeof window === "undefined") return;
  try {
    if (farmId) window.localStorage.setItem(FARM_ID_KEY, farmId);
    else window.localStorage.removeItem(FARM_ID_KEY);
  } catch {
    /* nothing we can do, and nothing that should break the page */
  }
}

type Options = {
  method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE";
  body?: unknown;
  /** Public endpoints send no token — the buyer page has none. */
  anonymous?: boolean;
  signal?: AbortSignal;
};

async function readDetail(res: Response): Promise<string> {
  try {
    const body = (await res.json()) as { detail?: unknown };
    if (typeof body.detail === "string") return body.detail;
    // FastAPI validation errors arrive as a list of objects.
    if (Array.isArray(body.detail)) {
      const first = body.detail[0] as { msg?: string } | undefined;
      if (first?.msg) return first.msg;
    }
  } catch {
    /* fall through to the generic message */
  }
  return res.status === 0 ? "No connection" : `Something went wrong (${res.status})`;
}

export async function api<T>(path: string, options: Options = {}): Promise<T> {
  const { method = "GET", body, anonymous = false, signal } = options;

  const headers: Record<string, string> = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (!anonymous) {
    const token = getToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
    const farmId = getFarmId();
    if (farmId) headers["X-Farm-Id"] = farmId;
  }

  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    });
  } catch {
    // Offline, or the API is down. Both look the same to the farmer.
    throw new ApiError(0, "No connection. Your entries are saved when you are back online.");
  }

  if (res.status === 401 && !anonymous) {
    setToken(null);
    throw new ApiError(401, "Signed out");
  }
  if (!res.ok) throw new ApiError(res.status, await readDetail(res));
  if (res.status === 204) return undefined as T;

  return (await res.json()) as T;
}

/** A multipart POST — a browser File, straight through. No JSON body here:
 * setting Content-Type by hand would drop the boundary fetch needs to add. */
export async function apiUpload<T>(path: string, file: File): Promise<T> {
  const form = new FormData();
  form.append("file", file);

  const headers: Record<string, string> = {};
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;

  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, { method: "POST", headers, body: form });
  } catch {
    throw new ApiError(0, "No connection.");
  }

  if (res.status === 401) {
    setToken(null);
    throw new ApiError(401, "Signed out");
  }
  if (!res.ok) throw new ApiError(res.status, await readDetail(res));
  return (await res.json()) as T;
}

/** Used by the public buyer page, which is rendered on the server. */
export async function apiPublic<T>(path: string): Promise<T | null> {
  try {
    const res = await fetch(`${API_URL}${path}`, { next: { revalidate: 60 } });
    if (!res.ok) return null;
    return (await res.json()) as T;
  } catch {
    return null;
  }
}
