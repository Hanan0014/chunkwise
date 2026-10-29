export const API_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

const TOKEN_KEY = "chunkwise-token";

// localStorage can be blocked (private mode, strict settings), so never let it crash the page.
export function loadToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function saveToken(token: string | null): void {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    // Without storage the user stays logged in until the tab closes.
  }
}

type Result<T> = { ok: true; data: T } | { ok: false; status: number; message: string };

export async function request<T>(
  path: string,
  options: { method?: string; body?: unknown; token?: string | null } = {},
): Promise<Result<T>> {
  const headers: Record<string, string> = {};
  const isForm = options.body instanceof FormData; // the browser sets the multipart header itself
  if (options.body !== undefined && !isForm) headers["Content-Type"] = "application/json";
  if (options.token) headers.Authorization = `Bearer ${options.token}`;
  try {
    const response = await fetch(`${API_URL}${path}`, {
      method: options.method ?? "GET",
      headers,
      body:
        options.body === undefined
          ? undefined
          : isForm
            ? (options.body as FormData)
            : JSON.stringify(options.body),
    });
    const data = await response.json().catch(() => null);
    if (response.ok) return { ok: true, data: data as T };
    const detail = typeof data?.detail === "string" ? data.detail : "Something went wrong.";
    return { ok: false, status: response.status, message: detail };
  } catch {
    return { ok: false, status: 0, message: "Could not reach the server. Try again in a minute." };
  }
}
