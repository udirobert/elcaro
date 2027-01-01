import Link from "next/link";
import { MinerStatus } from "./miner-status";

// Shared site chrome — one source of truth for the header and footer so
// every route has identical wayfinding. Pages pass their `active` key for
// highlighting (kept as a prop so pages stay server-rendered).

export type NavKey =
  | "scan"
  | "evidence"
  | "evaluate"
  | "swarm"
  | "integrate"
  | "specimen"
  | "incidents"
  | "canary"
  | "supervise"
  | "paybox"
  | "hermes"
  | "for-agents"
  | "keys";

const NAV_ITEMS: { key: NavKey; href: string; label: string }[] = [
  { key: "scan", href: "/scan", label: "Scan" },
  { key: "evidence", href: "/evidence", label: "Evidence" },
  { key: "integrate", href: "/integrate#gateway", label: "Integrate" },
  { key: "supervise", href: "/supervise", label: "Supervise" },
];

// Utility, evaluation, and research surfaces that still exist as routes but
// don't earn a top-nav slot. Linked from the footer on every page instead.
const FOOTER_LINKS: { key: NavKey; href: string; label: string }[] = [
  { key: "evaluate", href: "/evaluate/gauntlet", label: "Proving ground" },
  { key: "specimen", href: "/specimen", label: "Specimen kit" },
  { key: "incidents", href: "/incidents", label: "Incident replays" },
  { key: "canary", href: "/canary", label: "Canary lookup" },
  { key: "swarm", href: "/swarm", label: "Swarm case file" },
  { key: "paybox", href: "/paybox", label: "PayBox gauntlet" },
  { key: "hermes", href: "/hermes", label: "Hermes plugin" },
  { key: "for-agents", href: "/for-agents", label: "For agents" },
  { key: "keys", href: "/keys", label: "API keys" },
];

export function SiteHeader({ active }: { active?: NavKey }) {
  return (
    <header className="px-6 py-5 flex flex-wrap items-center justify-between gap-y-3">
      <Link
        href="/"
        className="text-sm font-bold tracking-tight text-ink hover:text-ink-muted transition-colors shrink-0"
      >
        elcaro
      </Link>
      <div className="flex items-center flex-wrap justify-end gap-x-4 gap-y-2">
        {NAV_ITEMS.map((item) => (
          <Link
            key={item.key}
            href={item.href}
            aria-current={active === item.key ? "page" : undefined}
            className={`text-xs whitespace-nowrap transition-colors ${
              active === item.key
                ? "text-ink font-semibold"
                : "text-ink-faint hover:text-ink"
            }`}
          >
            {item.label}
          </Link>
        ))}
        <MinerStatus />
      </div>
    </header>
  );
}

export function SiteFooter() {
  return (
    <footer className="border-t border-border px-6 py-8 text-center space-y-3">
      <p className="text-xs flex items-center justify-center flex-wrap gap-x-4 gap-y-1">
        {FOOTER_LINKS.map((item) => (
          <Link
            key={item.key}
            href={item.href}
            className="text-ink-faint hover:text-ink transition-colors"
          >
            {item.label}
          </Link>
        ))}
      </p>
      <p className="text-xs text-ink-faint">
        Open source ·{" "}
        <a
          href="https://github.com/udirobert/elcaro"
          target="_blank"
          rel="noopener noreferrer"
          className="hover:text-ink transition-colors underline underline-offset-2"
        >
          GitHub
        </a>
        {" "}· Live as a miner on{" "}
        <a
          href="https://telegraphprotocol.com"
          target="_blank"
          rel="noopener noreferrer"
          className="hover:text-ink transition-colors underline underline-offset-2"
        >
          Telegraph Protocol
        </a>
      </p>
    </footer>
  );
}
