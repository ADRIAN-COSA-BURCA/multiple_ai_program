"use client";

import CodeInspectorPanel from "@/components/CodeInspectorPanel";
import { TopNav } from "@/components/layout/TopNav";
import { useLlmSettings } from "@/lib/llm-context";

export default function InspectorPage() {
  const { provider, setProvider, llmOverrides } = useLlmSettings();

  return (
    <>
      <TopNav />
      <CodeInspectorPanel
        provider={provider}
        onProviderChange={setProvider}
        llmOverrides={llmOverrides}
      />
    </>
  );
}
