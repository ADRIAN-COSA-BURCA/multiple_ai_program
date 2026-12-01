"use client";

import React from "react";
import Link from "next/link";
import { useSession, type UserRole } from "@/lib/session";

export interface RoleGuardProps {
  allow: UserRole[];
  children: React.ReactNode;
  fallbackTitle?: string;
  fallbackDescription?: string;
}

export function RoleGuard({
  allow,
  children,
  fallbackTitle = "Admin Access Required",
  fallbackDescription = "This operations workspace is restricted to administrators. Switch back to the Launcher Hub or enable Admin Preview mode if you are the local operator.",
}: RoleGuardProps) {
  const { role, isLoading } = useSession();

  if (isLoading) {
    return (
      <div className="min-h-[50vh] flex items-center justify-center text-slate-400 text-sm">
        Verifying workspace permissions…
      </div>
    );
  }

  if (!allow.includes(role)) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center p-6">
        <div className="max-w-md w-full rounded-2xl border border-slate-700/80 bg-slate-900/90 p-6 shadow-2xl text-center space-y-4">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-purple-500/15 border border-purple-500/30 text-2xl">
            🛡️
          </div>
          <h2 className="text-lg font-semibold text-slate-100">{fallbackTitle}</h2>
          <p className="text-sm text-slate-400 leading-relaxed">{fallbackDescription}</p>
          <div className="pt-2 flex items-center justify-center gap-3">
            <Link
              href="/"
              className="rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-sm font-medium text-white transition"
            >
              Return to Launcher Hub
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return <>{children}</>;
}
