import type { Metadata } from "next";
import { VerdictView } from "@/components/verdict-view";

export const metadata: Metadata = {
  title: "Shared scan verdict — Elcaro",
  description:
    "A signed Elcaro scan verdict: what the deterministic rules decided, why, and what the agent received instead.",
  // Crawlable — social preview bots must reach the page to unfurl the OG
  // card — but not indexed: per-verdict URLs are user-generated, unbounded,
  // and meaningless as search results.
  robots: { index: false, follow: false },
};

export default async function SharedVerdictPage({
  params,
}: {
  params: Promise<{ verdict: string }>;
}) {
  const { verdict } = await params;
  return <VerdictView encoded={verdict} />;
}
