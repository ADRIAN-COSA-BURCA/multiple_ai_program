"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { getHealth, type HealthStatus } from "@/lib/api";
import { useSession, type UserRole } from "@/lib/session";
import "./layout.css";

export interface TopNavProps {
  health?: HealthStatus | null;
  actions?: React.ReactNode;
}

interface NavItem {
  href: string;
  label: string;
  exact?: boolean;
}

const USER_NAV_ITEMS: NavItem[] = [
  { href: "/", label: "Home", exact: true },
  { href: "/projects", label: "My Projects" },
  { href: "/databases", label: "Databases" },
  { href: "/inspector", label: "Inspector" },
];

export function TopNav({ health: controlledHealth, actions }: TopNavProps) {
  const pathname = usePathname();
  const { role, canAccessAdmin, setPreviewRole } = useSession();
  const [fetchedHealth, setFetchedHealth] = useState<HealthStatus | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);

  const health = controlledHealth !== undefined ? controlledHealth : fetchedHealth;

  useEffect(() => {
    if (controlledHealth !== undefined) return;
    let active = true;
    void getHealth()
      .then((res) => {
        if (active) setFetchedHealth(res);
      })
      .catch(() => {
        if (active) setFetchedHealth({ status: "degraded", db: "error" });
      });
    return () => {
      active = false;
    };
  }, [controlledHealth]);

  const isActive = (item: NavItem) => {
    if (item.exact) return pathname === item.href;
    return pathname === item.href || pathname.startsWith(`${item.href}/`);
  };

  return (
    <header className="topbar ws-topnav">
      <div className="ws-topnav-brand">
        <Link href="/" className="ws-topnav-brand-link">
          <h1>Personal AI Software Factory</h1>
          <div className="subtitle">Multi-agent engineering platform</div>
        </Link>
        <button
          type="button"
          className="secondary ws-topnav-toggle"
          aria-expanded={menuOpen}
          aria-controls="ws-topnav-menu"
          onClick={() => setMenuOpen((v) => !v)}
        >
          {menuOpen ? "✕ Close" : "☰ Menu"}
        </button>
      </div>

      <div id="ws-topnav-menu" className={`ws-topnav-menu ${menuOpen ? "is-open" : ""}`}>
        <nav className="ws-topnav-links" aria-label="Primary">
          {USER_NAV_ITEMS.map((item) => {
            const active = isActive(item);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`btn-link ${active ? "approve" : "secondary"}`}
                aria-current={active ? "page" : undefined}
                onClick={() => setMenuOpen(false)}
              >
                {item.label}
              </Link>
            );
          })}
          {canAccessAdmin && (
            <Link
              href="/admin/master"
              className={`btn-link ${pathname.startsWith("/admin") ? "approve" : "secondary"}`}
              aria-current={pathname.startsWith("/admin") ? "page" : undefined}
              onClick={() => setMenuOpen(false)}
            >
              Admin
            </Link>
          )}
        </nav>

        <div className="ws-topnav-controls">
          <div className="health-pill" title="FastAPI & MySQL live status">
            <span
              className={`health-dot ${health?.status === "ok" && health?.db === "ok" ? "ok" : "error"}`}
            />
            {health
              ? `API ${health.status.toUpperCase()} · DB ${health.db.toUpperCase()}`
              : "Checking..."}
          </div>

          <select
            aria-label="Role preview"
            className="ws-role-select"
            value={role}
            onChange={(e) => setPreviewRole(e.target.value as UserRole)}
            title="Switch local role preview (Admin / User)"
          >
            <option value="admin">Role: Admin</option>
            <option value="user">Role: User</option>
          </select>

          {actions}
        </div>
      </div>
    </header>
  );
}
