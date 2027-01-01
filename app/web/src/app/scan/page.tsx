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
// The param-less landing preloads the authority specimen and auto-scans it
// once on mount: the first-visit verdict is already computed when the
// visitor decides whether to stay (docs/virality-plan-2027-01.md §4).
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

  // First-visit autorun (the Manus 30-second script): with no deep-link,
  // the box arrives full with the authority-spoofing specimen and the scan
  // fires on mount — the verdict is visible before the bounce decision.
  // Deep links keep their deliberate prefilled-never-auto-scanned behavior.
  const landing = preset ?? EXAMPLES.find((item) => item.id === "authority");

  return (
    <main className="min-h-dvh flex flex-col">
      <AnalyticsPageView event="scan.viewed" />
      {/* Shared chrome */}
      <SiteHeader active="scan" />

      {/* Main content — generous space, the textarea is the hero */}
      <div className="flex-1 max-w-3xl mx-auto w-full px-6 py-8">
        <ScanForm
          key={preset?.id ?? "landing"}
          initialExample={landing}
          autoScan={!preset}
        />
      </div>

      {/* Shared chrome */}
      <SiteFooter />
    </main>
  );
}
