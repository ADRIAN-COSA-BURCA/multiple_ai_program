"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { RoleGuard } from "./RoleGuard";
import "./layout.css";

export interface AdminShellProps {
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
  children: React.ReactNode;
}

interface AdminNavItem {
  href: string;
  label: string;
  icon: string;
}

const ADMIN_NAV_ITEMS: AdminNavItem[] = [
  { href: "/admin/master", label: "Master Control", icon: "🛡️" },
  { href: "/admin/agents", label: "Agent Workforce", icon: "🤖" },
  { href: "/admin/docker", label: "Docker Fleet", icon: "🐳" },
  { href: "/admin/vault", label: "Asset Vault", icon: "📦" },
  { href: "/admin/users", label: "Users & RBAC", icon: "👥" },
  { href: "/admin/settings", label: "Settings", icon: "⚙️" },
];

export function AdminShell({ title, subtitle, actions, children }: AdminShellProps) {
  const pathname = usePathname();

  return (
    <RoleGuard allow={["admin"]}>
      <div className="ws-admin-shell">
        <aside className="card ws-admin-sidebar">
          <div>
            <div style={{ fontSize: 12, fontWeight: 700, letterSpacing: "0.06em", opacity: 0.7 }}>
              OPERATIONS
            </div>
            <div style={{ fontSize: 15, fontWeight: 600, marginTop: 2 }}>Admin Control Plane</div>
          </div>

          <nav className="ws-admin-nav" aria-label="Admin">
            {ADMIN_NAV_ITEMS.map((item) => {
              const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`ws-admin-nav-link ${active ? "active" : ""}`}
                  aria-current={active ? "page" : undefined}
                >
                  <span aria-hidden="true">{item.icon}</span>
                  <span>{item.label}</span>
                </Link>
              );
            })}
            <Link href="/" className="ws-admin-nav-link" style={{ marginTop: 8, opacity: 0.85 }}>
              <span aria-hidden="true">←</span>
              <span>Back to Launcher</span>
            </Link>
          </nav>
        </aside>

        <section className="ws-admin-main">
          <div className="card ws-admin-header">
            <div>
              <h2 style={{ margin: 0 }}>{title}</h2>
              {subtitle && (
                <div className="muted" style={{ marginTop: 4 }}>
                  {subtitle}
                </div>
              )}
            </div>
            {actions && <div className="row">{actions}</div>}
          </div>
          {children}
        </section>
      </div>
    </RoleGuard>
  );
}
