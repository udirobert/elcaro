import { ScanForm } from "@/components/scan-form";
import { AnalyticsPageView } from "@/components/analytics-page-view";
import { SiteHeader, SiteFooter } from "@/components/site-chrome";
import { EXAMPLES } from "@/lib/constants";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Scan",
  description:
    "Paste anything your agent read. Elcaro shows whether it is safe to use, why, and what your agent receives instead — in milliseconds.",
};

// ?example=<id> deep-links a preset — prefilled, never auto-scanned.
// Unknown, missing or ambiguous values render the normal blank scanner.
export default async function ScanPage({
  searchParams,
}: {
  searchParams: Promise<{ example?: string | string[] }>;
}) {
  const { example } = await searchParams;
  const preset =
    typeof example === "string"
      ? EXAMPLES.find((item) => item.id === example)
      : undefined;

  return (
    <main className="min-h-dvh flex flex-col">
      <AnalyticsPageView event="scan.viewed" />
      {/* Shared chrome */}
      <SiteHeader active="scan" />

      {/* Main content — generous space, the textarea is the hero */}
      <div className="flex-1 max-w-3xl mx-auto w-full px-6 py-8">
        <ScanForm key={preset?.id ?? "blank"} initialExample={preset} />
      </div>

      {/* Shared chrome */}
      <SiteFooter />
    </main>
  );
}
