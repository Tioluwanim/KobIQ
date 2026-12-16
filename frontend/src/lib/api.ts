const base = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

type ApiOptions = {
  method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE";
  body?: unknown;
  headers?: Record<string, string>;
};

function accessToken() {
  return typeof window === "undefined" ? null : sessionStorage.getItem("kobiq_access");
}

function refreshToken() {
  return typeof window === "undefined" ? null : sessionStorage.getItem("kobiq_refresh");
}

export function hasSession() {
  return typeof window !== "undefined" && !!sessionStorage.getItem("kobiq_access");
}

/** HTTP status carried on errors thrown by api(); 0 means the request never reached the server. */
export function errorStatus(e: unknown): number | undefined {
  return (e as { status?: number } | null)?.status;
}

export function clearSession() {
  if (typeof window !== "undefined") {
    sessionStorage.removeItem("kobiq_access");
    sessionStorage.removeItem("kobiq_refresh");
  }
}

async function request<T>(path: string, options: ApiOptions = {}): Promise<T> {
  const token = accessToken();
  const res = await fetch(base + path, {
    method: options.method ?? (options.body === undefined ? "GET" : "POST"),
    headers: {
      "Content-Type": "application/json",
      ...(token && { Authorization: `Bearer ${token}` }),
      ...options.headers,
    },
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
    signal: AbortSignal.timeout(10000),
  }).catch(() => {
    throw Object.assign(new Error("Can't reach KobIQ. Check your connection and try again."), { status: 0 });
  });

  if (res.status === 401 && token && refreshToken()) {
    const refreshed = await fetch(base + "/auth/refresh", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken() }),
      signal: AbortSignal.timeout(10000),
    }).catch(() => null);

    if (refreshed?.ok) {
      const pair = (await refreshed.json()) as { access_token: string; refresh_token: string };
      sessionStorage.setItem("kobiq_access", pair.access_token);
      sessionStorage.setItem("kobiq_refresh", pair.refresh_token);
      return request<T>(path, options);
    }
      clearSession();
  }

  const data = res.status === 204 ? null : await res.json();
  if (!res.ok) {
    const detail = data?.detail;
    const message =
      typeof detail === "string"
        ? detail
        : Array.isArray(detail)
          ? detail.map((item: { msg?: string }) => item.msg).filter(Boolean).join(". ")
          : data?.error?.message;
    throw Object.assign(new Error(message || "Check your details and try again."), { status: res.status });
  }
  return data as T;
}

export async function api<T>(path: string, bodyOrOptions?: unknown | ApiOptions): Promise<T> {
  if (
    bodyOrOptions &&
    typeof bodyOrOptions === "object" &&
    ("method" in bodyOrOptions || "headers" in bodyOrOptions)
  ) {
    return request<T>(path, bodyOrOptions as ApiOptions);
  }
  return request<T>(path, { body: bodyOrOptions });
}
