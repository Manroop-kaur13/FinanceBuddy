const API = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000').replace(/\/$/, '');
const KEY = 'fb_token';

export type LoginResult = { access_token: string; token_type: string; expires_in: number };

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) { super(message); this.status = status; }
}

// FastAPI returns { detail: string } for HTTPException and { detail: [{msg}] } for validation errors.
async function post<T>(path: string, body: unknown): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API}${path}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  } catch {
    throw new ApiError('Cannot reach the server. Check your connection and try again.', 0);
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const d = (data as { detail?: unknown }).detail;
    const msg = typeof d === 'string' ? d : Array.isArray(d) && d[0]?.msg ? String(d[0].msg).replace(/^Value error, /, '') : 'Something went wrong. Please try again.';
    throw new ApiError(msg, res.status);
  }
  return data as T;
}

export const login = (email: string, password: string) => post<LoginResult>('/api/auth/login', { email, password });
export const register = (name: string, email: string, password: string) => post<unknown>('/api/auth/register', { name, email, password });

export function saveToken(token: string, remember: boolean) {
  (remember ? localStorage : sessionStorage).setItem(KEY, token);
  (remember ? sessionStorage : localStorage).removeItem(KEY);
}
export const getToken = () => (typeof window === 'undefined' ? null : localStorage.getItem(KEY) || sessionStorage.getItem(KEY));

export async function logout() {
  const token = getToken();
  localStorage.removeItem(KEY); sessionStorage.removeItem(KEY);
  if (token) { try { await fetch(`${API}/api/auth/logout`, { method: 'POST', headers: { Authorization: `Bearer ${token}` } }); } catch { /* token is already cleared locally */ } }
}
