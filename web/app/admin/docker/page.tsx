"use client";

import { Suspense } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import DockerDesktopPanel from "@/components/DockerDesktopPanel";
import { AdminShell } from "@/components/layout/AdminShell";
import { TopNav } from "@/components/layout/TopNav";
import { useLlmSettings } from "@/lib/llm-context";

function AdminDockerContent() {
  const searchParams = useSearchParams();
  const initialRunId = searchParams.get("runId");
  const { provider, setProvider, llmOverrides } = useLlmSettings();

  return (
    <DockerDesktopPanel
      initialRunId={initialRunId}
      provider={provider}
      onProviderChange={setProvider}
      llmOverrides={llmOverrides}
    />
  );
}

export default function AdminDockerPage() {
  return (
    <>
      <TopNav />
      <AdminShell
        title="Docker Fleet Manager"
        subtitle="Build, start, stop, inspect logs, and manage isolated Docker environments for generated projects."
        actions={
          <Link href="/admin/master" className="btn-link secondary">
            Open Master Dashboard
          </Link>
        }
      >
        <Suspense fallback={<div className="card muted">Loading Docker Fleet Manager...</div>}>
          <AdminDockerContent />
        </Suspense>
      </AdminShell>
    </>
  );
}
