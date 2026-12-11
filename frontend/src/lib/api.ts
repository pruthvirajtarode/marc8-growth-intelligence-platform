const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

// Short-lived GET cache (60s TTL) + in-flight deduplication, auto-cleared on any mutation
const getCache = new Map<string, { data: unknown; expiresAt: number }>();
const inFlight = new Map<string, Promise<unknown>>();
const CACHE_TTL_MS = 60_000;

export function clearApiCache() {
  getCache.clear();
  inFlight.clear();
}

export function prefetchWorkspaceData() {
  const endpoints = [
    "/api/campaigns",
    "/api/markets",
    "/api/icp",
    "/api/companies",
    "/api/leads",
    "/api/outreach",
    "/api/conversations",
    "/api/meetings",
    "/api/handoffs",
    "/api/agents/runs",
    "/api/services",
    "/api/integrations",
  ];
  // Fire quietly in background so switching tabs is instantaneous
  endpoints.forEach((ep) => {
    apiRequest(ep).catch(() => {});
  });
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const method = (options.method || "GET").toUpperCase();
  const isGet = method === "GET";

  if (!isGet) {
    getCache.clear();
  } else {
    const cached = getCache.get(path);
    if (cached && cached.expiresAt > Date.now()) {
      return cached.data as T;
    }
    const pending = inFlight.get(path);
    if (pending) {
      return pending as Promise<T>;
    }
  }

  const execute = async (): Promise<T> => {
    const token = localStorage.getItem("marc8_token");
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      ...(options.headers as Record<string, string> | undefined),
    };
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    const res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });

    if (res.status === 204) {
      return undefined as unknown as T;
    }

    let data: unknown = null;
    try {
      data = await res.json();
    } catch {
      data = null;
    }

    if (!res.ok) {
      const detail =
        data && typeof data === "object" && "detail" in data
          ? String((data as { detail: unknown }).detail)
          : `Request failed with status ${res.status}`;
      if (res.status === 401 && path !== "/api/auth/login") {
        localStorage.removeItem("marc8_token");
        getCache.clear();
        window.dispatchEvent(new Event("marc8:unauthorized"));
      }
      throw new ApiError(detail, res.status);
    }

    if (isGet) {
      getCache.set(path, { data, expiresAt: Date.now() + CACHE_TTL_MS });
    }
    return data as T;
  };

  if (isGet) {
    const promise = execute().finally(() => inFlight.delete(path));
    inFlight.set(path, promise);
    return promise;
  }
  return execute();
}
