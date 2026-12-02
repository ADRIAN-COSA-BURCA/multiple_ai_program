"use client";

import Link from "next/link";
import { DatabaseStudio } from "@/components/database/DatabaseStudio";
import { LlmSettingsBar } from "@/components/layout/LlmSettingsBar";
import { TopNav } from "@/components/layout/TopNav";
import { useLlmSettings } from "@/lib/llm-context";

export default function DatabasesPage() {
  const { provider, llmOverrides } = useLlmSettings();

  return (
    <>
      <TopNav
        actions={
          <Link href="/create/dynamic-web" className="btn-link secondary">
            ⚡ Use in Full-Stack Studio
          </Link>
        }
      />
      <div style={{ maxWidth: 1520, margin: "0 auto", padding: "14px 20px 0" }}>
        <LlmSettingsBar />
      </div>
      <DatabaseStudio provider={provider} llmOverrides={llmOverrides} />
    </>
  );
}
