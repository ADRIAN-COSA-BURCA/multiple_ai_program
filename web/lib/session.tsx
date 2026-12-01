"use client";

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

export type UserRole = "admin" | "user";

export interface SessionUser {
  id: string;
  email: string;
  name: string;
  role: UserRole;
  isPreviewMode: boolean;
}

export interface SessionContextValue {
  user: SessionUser;
  role: UserRole;
  isAuthenticated: boolean;
  isLoading: boolean;
  canAccessAdmin: boolean;
  authNotice: string | null;
  clearAuthNotice: () => void;
  /**
   * Local Role Preview switcher for single-operator mode (pre-Phase 2 Auth backend).
   * Once backend JWT/session auth is enabled, this becomes a no-op for non-admins.
   */
  setPreviewRole: (role: UserRole) => void;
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

export function SessionProvider({ children }: { children: React.ReactNode }) {
  const [role, setRole] = useState<UserRole>("admin");
  const [isLoading, setIsLoading] = useState(true);
  const [authNotice, setAuthNotice] = useState<string | null>(null);

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem(ROLE_STORAGE_KEY);
      if (saved === "user" || saved === "admin") {
        setRole(saved);
      }
    } catch {
      // ignore storage errors in restricted contexts
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    const handleAuthError = (event: Event) => {
      const custom = event as CustomEvent<{ status?: number; detail?: string }>;
      if (custom.detail?.status === 401) {
        setAuthNotice(custom.detail.detail || "Authentication required. Please sign in.");
      } else if (custom.detail?.status === 403) {
        setAuthNotice(custom.detail.detail || "You do not have permission for this action.");
      }
    };
    window.addEventListener(FACTORY_AUTH_EVENT, handleAuthError);
    return () => window.removeEventListener(FACTORY_AUTH_EVENT, handleAuthError);
  }, []);

  const setPreviewRole = useCallback((nextRole: UserRole) => {
    setRole(nextRole);
    try {
      window.localStorage.setItem(ROLE_STORAGE_KEY, nextRole);
    } catch {
      // ignore storage errors
    }
  }, []);

  const clearAuthNotice = useCallback(() => setAuthNotice(null), []);

  const value = useMemo<SessionContextValue>(() => {
    const user: SessionUser = {
      ...DEFAULT_ADMIN_USER,
      role,
      name: role === "admin" ? "Local Operator (Admin)" : "Standard User (Preview)",
    };
    return {
      user,
      role,
      isAuthenticated: true,
      isLoading,
      canAccessAdmin: role === "admin",
      authNotice,
      clearAuthNotice,
      setPreviewRole,
    };
  }, [role, isLoading, authNotice, clearAuthNotice, setPreviewRole]);

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession(): SessionContextValue {
  const ctx = useContext(SessionContext);
  if (!ctx) {
    throw new Error("useSession must be used within a <SessionProvider>");
  }
  return ctx;
}
