/** Centralized HTTP client: envelope parsing, auth header, single-flight
 * refresh-with-retry-once, consistent ApiError. Backend returns refresh
 * tokens in the body (not cookies) — see docs/FRONTEND_API_INTEGRATION.md. */

export const API_BASE_URL: string =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? 'http://localhost:8000';

export class ApiError extends Error {
  status: number;
  code: string;
  details?: unknown;
  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message);
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

interface TokenHandlers {
  getAccessToken: () => string | null;
  refreshSession: () => Promise<boolean>;
  onAuthFailure: () => void;
}

let handlers: TokenHandlers | null = null;
let refreshInFlight: Promise<boolean> | null = null;

export function registerTokenHandlers(h: TokenHandlers): void {
  handlers = h;
}

async function refreshOnce(): Promise<boolean> {
  if (!handlers) return false;
  if (!refreshInFlight) {
    refreshInFlight = handlers.refreshSession().finally(() => {
      refreshInFlight = null;
    });
  }
  return refreshInFlight;
}

interface RequestOptions {
  method?: string;
  body?: unknown;
  auth?: boolean;
  retryOn401?: boolean;
  /** Send the CSRF custom header required by cookie-authenticated endpoints. */
  csrf?: boolean;
}

async function rawFetch(path: string, options: RequestOptions): Promise<Response> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  if (options.csrf) headers['X-CareerPilot-Request'] = '1';
  if (options.auth !== false) {
    const token = handlers?.getAccessToken();
    if (token) headers.Authorization = `Bearer ${token}`;
  }
  return fetch(`${API_BASE_URL}${path}`, {
    method: options.method ?? 'GET',
    headers,
    // Phase 6: send the HttpOnly refresh cookie (path-scoped to /auth).
    credentials: 'include',
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
  });
}

async function parse<T>(response: Response): Promise<T> {
  let payload: any = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }
  if (!response.ok || payload?.success === false) {
    const err = payload?.error ?? {};
    throw new ApiError(
      response.status,
      err.code ?? 'ERR_HTTP',
      err.message ?? `Request failed (${response.status})`,
      err.details,
    );
  }
  // Standard envelope: {success, data}; AI-lab/coach raw objects pass through.
  if (payload && typeof payload === 'object' && 'data' in payload && 'success' in payload) {
    return payload.data as T;
  }
  return payload as T;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const retry = options.retryOn401 !== false && options.auth !== false;
  let response = await rawFetch(path, options);
  if (response.status === 401 && retry) {
    const refreshed = await refreshOnce();
    if (refreshed) {
      response = await rawFetch(path, options);
    } else {
      handlers?.onAuthFailure();
    }
  } else if (response.status === 401 && options.auth !== false) {
    handlers?.onAuthFailure();
  }
  return parse<T>(response);
}

export async function apiRequestRaw<T>(path: string, options: RequestOptions = {}): Promise<T> {
  /** For endpoints without the {success,data} envelope (AI Lab/Coach, careers). */
  return apiRequest<T>(path, options);
}

