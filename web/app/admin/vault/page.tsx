"use client";

import { Suspense } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { VaultPanel } from "@/components/VaultPanel";
import { AdminShell } from "@/components/layout/AdminShell";
import { TopNav } from "@/components/layout/TopNav";

function AdminVaultContent() {
  const searchParams = useSearchParams();
  const runId = searchParams.get("runId");
  return <VaultPanel currentRunId={runId} />;
}

export default function AdminVaultPage() {
  return (
    <>
      <TopNav />
      <AdminShell
        title="Asset Vault"
        subtitle="Browse, edit, and ingest zero-token reusable templates, Full-Stack packs, and domain blueprints."
        actions={
          <Link href="/admin/master" className="btn-link secondary">
            Open Master Dashboard
          </Link>
        }
      >
        <Suspense fallback={<div className="card muted">Loading Asset Vault...</div>}>
          <AdminVaultContent />
        </Suspense>
      </AdminShell>
    </>
  );
}
