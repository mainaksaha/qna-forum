import { Question, SearchResponse, User, ApiKey, Health } from './types';

const BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

async function apiFetch<T>(path: string, opts: RequestInit = {}): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...opts,
    headers: { 'Content-Type': 'application/json', ...(opts.headers || {}) },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

// ── Public ────────────────────────────────────────────────────────────────────

export async function getHealth(): Promise<Health> {
  return apiFetch('/api/health');
}

export async function listQuestions(params?: {
  page?: number;
  per_page?: number;
  tag?: string;
  sort?: string;
}): Promise<Question[]> {
  const q = new URLSearchParams();
  if (params?.page) q.set('page', String(params.page));
  if (params?.per_page) q.set('per_page', String(params.per_page));
  if (params?.tag) q.set('tag', params.tag);
  if (params?.sort) q.set('sort', params.sort);
  return apiFetch(`/api/questions?${q}`);
}

export async function getQuestion(id: string): Promise<Question> {
  return apiFetch(`/api/questions/${id}`);
}

export async function searchQuestions(query: string, limit = 10): Promise<SearchResponse> {
  return apiFetch(`/api/search?q=${encodeURIComponent(query)}&limit=${limit}`);
}

// ── Admin ─────────────────────────────────────────────────────────────────────

function adminHeaders(token: string) {
  return { 'X-Admin-Token': token };
}

export async function verifyAdmin(token: string): Promise<User[]> {
  return apiFetch('/api/admin/users', { headers: adminHeaders(token) });
}

export async function listUsers(token: string): Promise<User[]> {
  return apiFetch('/api/admin/users', { headers: adminHeaders(token) });
}

export async function createUser(
  token: string,
  payload: { username: string; email?: string; is_admin?: boolean }
): Promise<User> {
  return apiFetch('/api/admin/users', {
    method: 'POST',
    headers: adminHeaders(token),
    body: JSON.stringify(payload),
  });
}

export async function deleteUser(token: string, userId: string): Promise<void> {
  return apiFetch(`/api/admin/users/${userId}`, {
    method: 'DELETE',
    headers: adminHeaders(token),
  });
}

export async function listUserKeys(token: string, userId: string): Promise<ApiKey[]> {
  return apiFetch(`/api/admin/users/${userId}/keys`, { headers: adminHeaders(token) });
}

export async function createApiKey(
  token: string,
  userId: string,
  name: string
): Promise<{ key_id: string; name: string; api_key: string; warning: string }> {
  return apiFetch(`/api/admin/users/${userId}/keys`, {
    method: 'POST',
    headers: adminHeaders(token),
    body: JSON.stringify({ name }),
  });
}

export async function revokeApiKey(token: string, keyId: string): Promise<void> {
  return apiFetch(`/api/admin/keys/${keyId}`, {
    method: 'DELETE',
    headers: adminHeaders(token),
  });
}
