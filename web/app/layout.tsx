import type { Metadata } from "next";
import "./globals.css";
import { SessionProvider } from "@/lib/session";
import { LlmSettingsProvider } from "@/lib/llm-context";

export const metadata: Metadata = {
  title: "Personal AI Software Factory",
  description: "Multi-agent engineering platform dashboard",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <SessionProvider>
          <LlmSettingsProvider>{children}</LlmSettingsProvider>
        </SessionProvider>
      </body>
    </html>
  );
}
