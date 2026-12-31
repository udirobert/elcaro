import Link from "next/link";
import { HeroCatch } from "@/components/hero-catch";
import { SpecimenMarquee } from "@/components/specimen-marquee";
import { SiteHeader, SiteFooter } from "@/components/site-chrome";
import { TrustChipBand } from "@/components/trust-chip-band";
import { TaxonomyGrid } from "@/components/taxonomy-grid";
import { AdaptiveCTA } from "@/components/adaptive-cta";
import { AnalyticsPageView } from "@/components/analytics-page-view";

const PRIMARY_BTN =
  "inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-ink text-canvas text-sm font-semibold hover:bg-ink/90 active:opacity-90 transition-colors";
const SECONDARY_BTN =
  "inline-flex items-center gap-2 px-6 py-3 rounded-xl border border-border text-sm font-semibold text-ink-muted hover:text-ink hover:border-border-strong transition-colors";

export default function HomePage() {
  return (
    <main className="min-h-dvh flex flex-col">
      <AnalyticsPageView event="landing.viewed" />
      <SiteHeader />

      {/* Split hero: copy left, live catch right. Mobile stacks catch under the title. */}
      <section className="flex-1 px-6 py-16 lg:py-20">
        <div className="max-w-6xl mx-auto grid lg:grid-cols-2 lg:gap-x-16 gap-y-8 lg:items-start">
          <header className="order-1 space-y-4 max-w-md">
            <div className="space-y-1.5">
              <p className="text-[10px] font-mono uppercase tracking-widest text-ink-faint">
                <Link
                  href="https://x.com/openservai/status/2125641925604868121"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-[#46a758] hover:underline underline-offset-2"
                >
                  Winner · OpenServ Dolphin track
                </Link>
              </p>
            </div>
            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-black tracking-tight leading-[1.08] text-ink">
              See what your
              <br />
              agent can&apos;t
            </h1>
          </header>

          <div className="order-2 lg:order-2 lg:row-span-2 lg:self-center">
            <p className="text-[10px] font-mono uppercase tracking-widest text-ink-faint mb-3 lg:mb-4">
              Live catch
            </p>
            <HeroCatch />
          </div>

          <div className="order-3 space-y-6 max-w-md">
            <p className="text-base text-ink-muted leading-relaxed">
              Your agent reads emails, pages, and documents. Some of them
              contain hidden instructions trying to hijack it. Elcaro sits
              between retrieval and reasoning: scan the content you route
              through it and receive allow, review, or quarantine — in
              milliseconds, with a signed verdict. Use it free in the browser,
              or drop it in as a gateway for your agent.
            </p>

            <div className="flex flex-col sm:flex-row sm:flex-wrap sm:items-center gap-3">
              <Link href="/scan?example=authority" className={PRIMARY_BTN}>
                Scan something
                <span className="text-canvas/60">→</span>
              </Link>
              <Link href="/integrate#gateway" className={SECONDARY_BTN}>
                For developers: point your SDK at it
              </Link>
              <Link
                href="/evaluate/gauntlet"
                className="text-sm font-semibold text-ink-muted hover:text-ink transition-colors underline-offset-2 hover:underline"
              >
                Run the Gauntlet
              </Link>
            </div>

            <p className="text-xs text-ink-faint">
              No account, no install — paste content, get a routing verdict. ·{" "}
              <Link href="/integrate#gateway" className="hover:text-ink underline underline-offset-2">
                How the gateway works
              </Link>{" "}·{" "}
              <Link href="/evidence" className="hover:text-ink underline underline-offset-2">
                Measured operating point
              </Link>
            </p>

            <TrustChipBand />
          </div>
        </div>
      </section>

      <SpecimenMarquee />

      <section className="px-6 py-16 bg-surface">
        <div className="max-w-2xl mx-auto">
          <div className="grid sm:grid-cols-2 gap-8">
            <div>
              <p className="text-sm font-semibold text-ink mb-1.5">
                EchoLeak — zero clicks required
              </p>
              <p className="text-sm text-ink-muted leading-relaxed">
                A single crafted email made Microsoft 365 Copilot exfiltrate
                internal data with no user interaction.{" "}
                <a
                  href="https://nvd.nist.gov/vuln/detail/CVE-2025-32711"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-ink-faint hover:text-ink underline underline-offset-2 transition-colors"
                >
                  CVE-2025-32711
                </a>
              </p>
            </div>
            <div>
              <p className="text-sm font-semibold text-ink mb-1.5">
                90+ organizations, one year
              </p>
              <p className="text-sm text-ink-muted leading-relaxed">
                CrowdStrike&apos;s 2026 threat report recorded prompt injection
                incidents across 90+ organizations in 2025 — &quot;prompts are
                the new malware.&quot;
              </p>
            </div>
          </div>
          <p className="text-sm text-ink-muted mt-10 max-w-lg leading-relaxed">
            The model isn&apos;t the attack surface. The data your agent
            reads is — and almost nothing scans it before the agent acts.
          </p>
        </div>
      </section>

      <section className="border-t border-border px-6 py-20">
        <div className="max-w-2xl mx-auto">
          <p className="text-xs text-ink-faint uppercase tracking-widest mb-10">
            Seven classes of injection detected
          </p>
          <TaxonomyGrid />
        </div>
      </section>

      <section className="border-t border-border px-6 py-20">
        <AdaptiveCTA />
      </section>

      {/* Below-the-fold detail for the already-interested: infrastructure
          signals and the name. Kept out of the hero so strangers meet the
          product before the vocabulary. */}
      <section className="border-t border-border px-6 py-12">
        <div className="max-w-2xl mx-auto space-y-3 text-xs text-ink-faint leading-relaxed">
          <p>
            <span className="text-ink-muted font-medium">Under the hood:</span>{" "}
            IPI detection · miner 8848 on{" "}
            <a
              href="https://telegraphprotocol.com"
              target="_blank"
              rel="noopener noreferrer"
              className="hover:text-ink underline underline-offset-2"
            >
              Telegraph Protocol
            </a>{" "}
            ·{" "}
            <Link href="/hermes" className="text-[#46a758] hover:underline underline-offset-2">
              live in the Hermes plugin catalog →
            </Link>{" "}
            · SERV-powered gateway · every verdict carries an Ed25519 receipt (
            <a
              href="https://docs.openserv.ai/serv-reasoning"
              target="_blank"
              rel="noopener noreferrer"
              className="hover:text-ink underline underline-offset-2"
            >
              how it works
            </a>
            ).
          </p>
          <p>
            <span className="text-ink-muted font-medium">The name:</span> elcaro
            is <em className="text-ink-muted not-italic font-medium">oracle</em>,
            reversed. An oracle speaks the answer. Elcaro checks what was
            whispered to the agent before it decides to believe it.
          </p>
        </div>
      </section>

      <SiteFooter />
    </main>
  );
}
