import { API_BASE } from "./api";

export interface AuthUserRead {
  id: string;
  email: string;
  display_name: string;
  role: "admin" | "user";
  is_active: boolean;
  must_change_password: boolean;
  created_at: string;
  updated_at: string;
}

export interface AuthStatusResponse {
  auth_enabled: boolean;
  setup_required: boolean;
  user: AuthUserRead | null;
}

async function authRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") detail = body.detail;
      else if (Array.isArray(body?.detail)) {
        detail = body.detail.map((d: { msg?: string }) => d.msg).join("; ");
      }
    } catch {
      // ignore non-JSON body
    }
    throw new Error(detail);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export function getAuthStatus(): Promise<AuthStatusResponse> {
  return authRequest<AuthStatusResponse>("/auth/status");
}

export function setupFirstAdmin(payload: {
  email: string;
  display_name: string;
  password: string;
}): Promise<AuthUserRead> {
  return authRequest<AuthUserRead>("/auth/setup-admin", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function loginWithPassword(payload: {
  email: string;
  password: string;
}): Promise<AuthUserRead> {
  return authRequest<AuthUserRead>("/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function logoutSession(): Promise<void> {
  return authRequest<void>("/auth/logout", { method: "POST" });
}

export function changeOwnPassword(payload: {
  current_password: string;
  new_password: string;
}): Promise<AuthUserRead> {
  return authRequest<AuthUserRead>("/auth/change-password", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listUsers(): Promise<AuthUserRead[]> {
  return authRequest<AuthUserRead[]>("/auth/users");
}

export function adminCreateUser(payload: {
  email: string;
  display_name: string;
  temporary_password: string;
  must_change_password?: boolean;
}): Promise<AuthUserRead> {
  return authRequest<AuthUserRead>("/auth/users", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function adminUpdateUser(
  userId: string,
  payload: { display_name?: string; is_active?: boolean }
): Promise<AuthUserRead> {
  return authRequest<AuthUserRead>(`/auth/users/${encodeURIComponent(userId)}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function adminResetUserPassword(
  userId: string,
  payload: { temporary_password: string; must_change_password?: boolean }
): Promise<AuthUserRead> {
  return authRequest<AuthUserRead>(`/auth/users/${encodeURIComponent(userId)}/reset-password`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function adminDeleteUser(userId: string): Promise<void> {
  return authRequest<void>(`/auth/users/${encodeURIComponent(userId)}`, {
    method: "DELETE",
  });
}
