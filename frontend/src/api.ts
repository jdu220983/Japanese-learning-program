// Single place for talking to the backend.
// * The session lives in an httpOnly cookie, so no token is ever stored in JavaScript.
// * Every request carries X-Requested-With, which the backend requires for
//   state-changing calls (CSRF protection).
// * A 401 response broadcasts "session-expired" so the app can show the sign-in form.

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

export const SESSION_EXPIRED_EVENT = 'session-expired';

type Detail = string | { code?: string; message?: string } | Array<{ msg?: string }> | undefined;

function readDetail(detail: Detail): { code: string; message: string } {
  if (typeof detail === 'string') return { code: 'error', message: detail };
  if (Array.isArray(detail)) return { code: 'validation', message: detail.map((item) => (item.msg ?? '').replace(/^Value error, /, '')).filter(Boolean).join('. ') };
  return { code: detail?.code ?? 'error', message: detail?.message ?? 'Request failed' };
}

export async function apiFetch<T>(path: string, options: RequestInit & { json?: unknown } = {}): Promise<T> {
  const { json, headers, ...rest } = options;
  const response = await fetch(path, {
    credentials: 'same-origin',
    ...rest,
    headers: {
      'X-Requested-With': 'fetch',
      ...(json !== undefined ? { 'Content-Type': 'application/json' } : {}),
      ...(headers ?? {}),
    },
    body: json !== undefined ? JSON.stringify(json) : rest.body,
  });
  if (!response.ok) {
    const payload = await response.json().catch(() => null) as { detail?: Detail } | null;
    const { code, message } = readDetail(payload?.detail);
    if (response.status === 401 && !path.startsWith('/api/v1/auth/')) {
      window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
    }
    throw new ApiError(response.status, code, message);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}
