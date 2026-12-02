"use client";

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { getAuthStatus, logoutSession, type AuthUserRead } from "./auth-api";

export type UserRole = "admin" | "user";

export interface SessionUser {
  id: string;
  email: string;
  name: string;
  role: UserRole;
  isPreviewMode: boolean;
  mustChangePassword?: boolean;
}

export interface SessionContextValue {
  user: SessionUser;
  role: UserRole;
  authEnabled: boolean;
  setupRequired: boolean;
  isAuthenticated: boolean;
  isLoading: boolean;
  canAccessAdmin: boolean;
  authNotice: string | null;
  clearAuthNotice: () => void;
  setPreviewRole: (role: UserRole) => void;
  refreshSession: () => Promise<void>;
  logout: () => Promise<void>;
}

const ROLE_STORAGE_KEY = "factory:session:preview_role";
export const FACTORY_AUTH_EVENT = "factory:auth-error";

const DEFAULT_ADMIN_USER: SessionUser = {
  id: "local-operator",
  email: "operator@local.factory",
  name: "Local Operator",
  role: "admin",
  isPreviewMode: true,
};

const SessionContext = createContext<SessionContextValue | null>(null);

function toSessionUser(u: AuthUserRead): SessionUser {
  return {
    id: u.id,
    email: u.email,
    name: u.display_name,
    role: u.role,
    isPreviewMode: false,
    mustChangePassword: u.must_change_password,
  };
}

export function SessionProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();

  const [previewRole, setPreviewRoleState] = useState<UserRole>("admin");
  const [authEnabled, setAuthEnabled] = useState(false);
  const [setupRequired, setSetupRequired] = useState(false);
  const [realUser, setRealUser] = useState<AuthUserRead | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [authNotice, setAuthNotice] = useState<string | null>(null);

  const refreshSession = useCallback(async () => {
    try {
      const status = await getAuthStatus();
      setAuthEnabled(status.auth_enabled);
      setSetupRequired(status.setup_required);
      setRealUser(status.user);
    } catch {
      // Fallback gracefully to local preview mode if API is temporarily unreachable
      setAuthEnabled(false);
      setSetupRequired(false);
      setRealUser(null);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem(ROLE_STORAGE_KEY);
      if (saved === "user" || saved === "admin") {
        setPreviewRoleState(saved);
      }
    } catch {
      // ignore storage errors
    }
    void refreshSession();
  }, [refreshSession]);

  // Enforce route redirects when real auth is enabled
  useEffect(() => {
    if (isLoading || !authEnabled) return;
    if (setupRequired) {
      if (pathname !== "/setup") router.replace("/setup");
      return;
    }
    if (!realUser) {
      if (pathname !== "/login" && pathname !== "/setup") {
        router.replace("/login");
      }
      return;
    }
    if (realUser.must_change_password && pathname !== "/change-password") {
      router.replace("/change-password");
    }
  }, [isLoading, authEnabled, setupRequired, realUser, pathname, router]);

  useEffect(() => {
    const handleAuthError = (event: Event) => {
      const custom = event as CustomEvent<{ status?: number; detail?: string }>;
      if (custom.detail?.status === 401) {
        setAuthNotice(custom.detail.detail || "Authentication required. Please sign in.");
        if (authEnabled) {
          setRealUser(null);
          if (pathname !== "/login" && pathname !== "/setup") {
            router.replace("/login");
          }
        }
      } else if (custom.detail?.status === 403) {
        setAuthNotice(custom.detail.detail || "You do not have permission for this action.");
      }
    };
    window.addEventListener(FACTORY_AUTH_EVENT, handleAuthError);
    return () => window.removeEventListener(FACTORY_AUTH_EVENT, handleAuthError);
  }, [authEnabled, pathname, router]);

  const setPreviewRole = useCallback(
    (nextRole: UserRole) => {
      if (authEnabled) return;
      setPreviewRoleState(nextRole);
      try {
        window.localStorage.setItem(ROLE_STORAGE_KEY, nextRole);
      } catch {
        // ignore storage errors
      }
    },
    [authEnabled]
  );

  const logout = useCallback(async () => {
    try {
      await logoutSession();
    } catch {
      // ignore network error on logout
    }
    setRealUser(null);
    if (authEnabled) {
      router.replace("/login");
    }
  }, [authEnabled, router]);

  const clearAuthNotice = useCallback(() => setAuthNotice(null), []);

  const value = useMemo<SessionContextValue>(() => {
    if (authEnabled) {
      const user: SessionUser = realUser
        ? toSessionUser(realUser)
        : {
            id: "anonymous",
            email: "",
            name: "Guest",
            role: "user",
            isPreviewMode: false,
          };
      return {
        user,
        role: user.role,
        authEnabled: true,
        setupRequired,
        isAuthenticated: Boolean(realUser),
        isLoading,
        canAccessAdmin: Boolean(realUser && realUser.role === "admin"),
        authNotice,
        clearAuthNotice,
        setPreviewRole,
        refreshSession,
        logout,
      };
    }

    const user: SessionUser = {
      ...DEFAULT_ADMIN_USER,
      role: previewRole,
      name: previewRole === "admin" ? "Local Operator (Admin)" : "Standard User (Preview)",
    };
    return {
      user,
      role: previewRole,
      authEnabled: false,
      setupRequired: false,
      isAuthenticated: true,
      isLoading,
      canAccessAdmin: previewRole === "admin",
      authNotice,
      clearAuthNotice,
      setPreviewRole,
      refreshSession,
      logout,
    };
  }, [
    authEnabled,
    realUser,
    setupRequired,
    isLoading,
    previewRole,
    authNotice,
    clearAuthNotice,
    setPreviewRole,
    refreshSession,
    logout,
  ]);

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession(): SessionContextValue {
  const ctx = useContext(SessionContext);
  if (!ctx) {
    throw new Error("useSession must be used within a <SessionProvider>");
  }
  return ctx;
}
