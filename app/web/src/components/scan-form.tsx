"use client";

import { useState, useRef, useCallback, useEffect, useSyncExternalStore } from "react";
import Link from "next/link";
import { motion, AnimatePresence, useAnimation, useReducedMotion } from "framer-motion";
import type { ContentType, ScanError, ScanResponse } from "@/lib/types";
import { scanContent, scanUrl, isError, fetchUrlAvailable, fetchUrlContent, isFetchUrlError, fetchMinerConfig } from "@/lib/api";
import type { MinerConfig } from "@/lib/api";
import { trackFunnel } from "@/lib/analytics";
import { CONTENT_TYPES, EXAMPLES, type ExamplePayload } from "@/lib/constants";
import { WORKSHOP_CASES } from "@/lib/tangem-casebook";
import { addToHistory, getHistory } from "@/lib/history";
import { decodeVerdict } from "@/lib/share";
import { useWebMcpScan } from "@/lib/use-webmcp-scan";
import { buildIntentContrast, type IntentContrast } from "@/lib/webmcp-doctrine";
import { ScanResult } from "./scan-result";
import { IntentContrastPanel } from "./intent-contrast";
import {
  AgentSessionRail,
  WaitingForIntent,
  agentBeat,
} from "./agent-session";
import { ScanBeam } from "./scan-beam";
import { ScanHistory } from "./scan-history";
import { TangemCutaway } from "./tangem-cutaway";

// Motion tokens — consistent across the app
const SPRING = { type: "spring", stiffness: 400, damping: 30 } as const;
const EASE_OUT = [0.16, 1, 0.3, 1] as const;

// Rotating status lines while a scan runs — one per detector concern, so the
// wait reads as the seven detector classes working (which is literally true).
const SCAN_STATUSES = [
  "Checking for forged authority…",
  "Watching context boundaries…",
  "Decoding obfuscation…",
  "Reading the document edges…",
  "Listening for agent-to-agent steering…",
];

// First screen shows three specimens, not the full casebook: a decisive
// authority spoof, the harder procedural remit-to swap, and a clean control.
// The rest stay one tap away so the primary action is not pushed below the
// fold on phones.
const CURATED_EXAMPLE_IDS = ["authority", "remit-swap", "clean_email"];

// Content-type whisper — the pasted shape suggests the provenance, which
// sets risk weighting (one of the five integration rules on /integrate).
function detectContentType(
  content: string
): { type: ContentType; label: string } | null {
  if (/^\s*(from|to|subject|cc):/im.test(content)) {
    return { type: "email", label: "Email" };
  }
  if (
    /^\s*(def |class |import |from \w+ import|function |const |let |var |#!\/)/m.test(
      content
    )
  ) {
    return { type: "code", label: "Code" };
  }
  return null;
}

// Bare-URL detection — the whole pasted content is one http(s) URL, nothing
// else. Deliberately narrow: a URL that merely appears inside pasted prose
// should not trigger a fetch offer.
function isBareUrl(content: string): boolean {
  const trimmed = content.trim();
  if (!trimmed || /\s/.test(trimmed)) return false;
  try {
    const parsed = new URL(trimmed);
    return parsed.protocol === "http:" || parsed.protocol === "https:";
  } catch {
    return false;
  }
}

// A one-shot read of localStorage's initial state, exposed via
// useSyncExternalStore so React handles the SSR/hydration mismatch (server
// has no localStorage, so it renders the false/never-changes snapshot) without
// a setState-in-effect. There's nothing to actually subscribe to — history
// length is only re-checked when ScanForm's own state changes trigger a
// re-render, so subscribe is a no-op.
function subscribeNoop() {
  return () => {};
}
function getIsFirstVisitSnapshot() {
  return getHistory().length === 0;
}
function getIsFirstVisitServerSnapshot() {
  return false;
}

// The shared-verdict URL fragment, as an external store. getSnapshot parses
// and decodes once per React query; the server snapshot is always null so
// hydration is safe. subscribe listens for hashchange (covers back/forward
// navigation into a shared link).
function subscribeHash(onChange: () => void) {
  window.addEventListener("hashchange", onChange);
  return () => window.removeEventListener("hashchange", onChange);
}
function getHashVerdict() {
  const hash = window.location.hash;
  return hash.startsWith("#v=") ? decodeVerdict(hash.slice(3)) : null;
}
function getHashVerdictServer() {
  return null;
}

export function ScanForm({
  initialExample,
  autoScan,
}: {
  initialExample?: ExamplePayload;
  // First-visit autorun (Manus 30-second script): the box arrives full and
  // the verdict already computed — time-to-first-verdict beats the bounce
  // decision. Only ever set for the param-less landing; deep links and
  // shared verdicts keep their deliberate non-autorun behavior.
  autoScan?: boolean;
}) {
  const [content, setContent] = useState(initialExample?.content ?? "");
  const [contentType, setContentType] = useState<ContentType>(
    initialExample?.content_type ?? "email"
  );
  const [scanning, setScanning] = useState(false);
  const [result, setResult] = useState<ScanResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [errorUpgrade, setErrorUpgrade] = useState<ScanError["upgrade"] | null>(null);
  const [errorRetryAfter, setErrorRetryAfter] = useState<number | null>(null);

  function clearScanError() {
    setError(null);
    setErrorUpgrade(null);
    setErrorRetryAfter(null);
  }
  // Advanced disclosure (second-opinion rails) — collapsed by default so the
  // default scan path is one input, one button, one verdict. Deep-linked
  // triage specimens open it so the remote-provider lane is a visible choice.
  const [advancedOpen, setAdvancedOpen] = useState(
    initialExample?.demoTriage === true
  );
  const [showAllExamples, setShowAllExamples] = useState(false);
  const [historyRefresh, setHistoryRefresh] = useState(0);
  const [dismissedOnboarding, setDismissedOnboarding] = useState(
    Boolean(initialExample)
  );
  const [scanStatusIndex, setScanStatusIndex] = useState(0);
  const [intentContrast, setIntentContrast] = useState<IntentContrast | null>(
    null
  );
  // The last response that came back live for the exact content+type still in
  // the box. The Tangem cutaway reads its verdict from this — never from
  // canned scores or which variant is showing — so a stale or shared-verdict
  // result can't dress the figure in a verdict it didn't earn.
  const [lastLive, setLastLive] = useState<{
    content: string;
    type: ContentType;
    response: ScanResponse;
  } | null>(null);
  // Progressive-enhancement toggle: when on, the miner consults SERV
  // Reasoning for borderline cases (only fires when the miner has been
  // configured with SERV_API_KEY + SERV_ENABLED=1 — defaults to a no-op
  // on the free path). Default off — opt-in keeps the free fast path
  // visible.
  const [servEnabled, setServEnabled] = useState(false);
  // Comparison toggle: when on, the miner also asks Jev (TypeSafe) to score
  // the same borderline content for side-by-side comparison. Unlike SERV
  // above, Jev never changes the verdict — it's purely informational, gated
  // the same way (no-op on the free path unless the miner has JEV_API_KEY +
  // JEV_ENABLED=1 configured).
  const [jevEnabled, setJevEnabled] = useState(false);
  // Second comparison rail: Convai's Laya (via Runware), independent of Jev.
  // Same contract — never changes the verdict, no-op unless the miner has a
  // Runware key + LAYA_ENABLED=1.
  const [layaEnabled, setLayaEnabled] = useState(false);
  // Third comparison rail: AutoTrust's JEV-27B-VL (via Novita), independent
  // of Jev and Laya. Same contract — never changes the verdict, no-op unless
  // the miner has a Novita key + JEV_VL_ENABLED=1.
  const [jevVlEnabled, setJevVlEnabled] = useState(false);
  // Semantic-triage demo toggle: when on AND the deterministic verdict holds
  // the content, the miner also runs the isolated bounded-summary lane and
  // shows the outcome side-by-side. Never changes the verdict. Default off:
  // enabling it sends a bounded, redacted copy of held content to the
  // configured provider, so even demo presets must not pre-enable it.
  const [triageEnabled, setTriageEnabled] = useState(false);
  // URL fetching — hidden entirely when the deployment has no TAVILY_API_KEY,
  // so self-hosters without a key see exactly the paste-only experience.
  const [fetchUrlEnabled, setFetchUrlEnabled] = useState(false);
  const [minerConfig, setMinerConfig] = useState<MinerConfig | null>(null);
  const [fetchingUrl, setFetchingUrl] = useState(false);
  const [fetchUrlError, setFetchUrlError] = useState<string | null>(null);
  // Set when a scan is intercepted because the entire input is one bare URL:
  // scanning the URL string itself is a category error — it says nothing
  // about the page — so the honest answer is guidance, not a meaningless
  // allow 0.00 verdict.
  const [urlIntercepted, setUrlIntercepted] = useState(false);
  const [fetchedFrom, setFetchedFrom] = useState<{ url: string; credits: number | null } | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const shakeControls = useAnimation();
  const resultRef = useRef<ScanResponse | null>(null);
  const resultAnchorRef = useRef<HTMLDivElement>(null);
  const scanningRef = useRef(false);
  // Set when a scan the visitor ran returns a verdict, so the result is
  // scrolled into view once it mounts — on a phone the verdict renders below
  // the form, and without this the payoff can sit entirely off-screen.
  const revealResultRef = useRef(false);
  const reduceMotion = useReducedMotion();
  // In-flight preset typing animation. The animation is cosmetic — it must
  // never change what gets scanned or overwrite other content setters.
  const typingRef = useRef<{
    timer: ReturnType<typeof setInterval>;
    full: string;
    type: ContentType;
  } | null>(null);

  function cancelTyping() {
    if (typingRef.current) {
      clearInterval(typingRef.current.timer);
      typingRef.current = null;
    }
  }

  // Don't leak the typing timer if the form unmounts mid-animation.
  useEffect(() => cancelTyping, []);

  // First-visit autorun: scan the preloaded specimen once on mount. The
  // scan is the demo — a visitor who has to choose an example and press a
  // button before seeing a catch mostly leaves. Shared-verdict hydration
  // and in-flight scans win over the autorun.
  const autoScanFiredRef = useRef(false);
  useEffect(() => {
    if (!autoScan || autoScanFiredRef.current) return;
    if (sharedVerdict) return;
    if (!initialExample?.content.trim()) return;
    autoScanFiredRef.current = true;
    void runScanWith(initialExample.content, initialExample.content_type);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // The shortcut hint is absolutely positioned over the textarea's bottom
  // edge — when the content scrolls, text passes underneath it and the two
  // collide. Measure overflow directly and suppress the hint in that case.
  const [textareaScrolls, setTextareaScrolls] = useState(false);
  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    const check = () =>
      setTextareaScrolls(el.scrollHeight - el.clientHeight > 4);
    check();
    const ro = new ResizeObserver(check);
    ro.observe(el);
    return () => ro.disconnect();
  }, [content]);

  // Keep the mutable ref in sync with the state value. The synchronous writes in
  // event handlers are for tool call chains; this effect covers shared-verdict
  // hydration and any other state transitions.
  useEffect(() => {
    resultRef.current = result;
  });

  // Bring a just-returned verdict into the viewport. Runs after commit (the
  // anchor exists), and only for scans this visitor ran — shared verdicts and
  // history selections adopt a result without hijacking the scroll position.
  useEffect(() => {
    if (!result || !revealResultRef.current) return;
    revealResultRef.current = false;
    const frame = requestAnimationFrame(() => {
      resultAnchorRef.current?.scrollIntoView({
        behavior: reduceMotion ? "auto" : "smooth",
        block: "start",
      });
    });
    return () => cancelAnimationFrame(frame);
  }, [result, reduceMotion]);

  // Was there any scan history at mount? Read via useSyncExternalStore so the
  // SSR pass (no localStorage) and the hydrated client pass agree on a stable
  // value without a setState-in-effect. Combined with `dismissedOnboarding`
  // below so it disappears immediately on first interaction, not just once
  // localStorage is next read.
  const hadHistoryOnMount = useSyncExternalStore(
    subscribeNoop,
    getIsFirstVisitSnapshot,
    getIsFirstVisitServerSnapshot
  );
  const isFirstVisit = hadHistoryOnMount && !dismissedOnboarding;

  // Shared verdict — when the URL carries #v=<encoded>, render that scan
  // instead of an empty form. The fragment is an external store: read via
  // useSyncExternalStore (server snapshot is null, so hydration is safe),
  // adopted by adjusting state during render (the React-sanctioned pattern —
  // no setState inside an effect), and the fragment is then dropped from the
  // address bar so a refresh starts clean.
  const sharedVerdict = useSyncExternalStore(
    subscribeHash,
    getHashVerdict,
    getHashVerdictServer
  );
  const [adoptedVerdict, setAdoptedVerdict] = useState(sharedVerdict);
  if (sharedVerdict !== adoptedVerdict) {
    setAdoptedVerdict(sharedVerdict);
    if (sharedVerdict) {
      setContent(sharedVerdict.content ?? "");
      setContentType(sharedVerdict.content_type);
      setResult(sharedVerdict.response);
      setIntentContrast(null);
      clearScanError();
      setDismissedOnboarding(true);
    }
  }

  // Side effect only — no setState. Runs after the verdict is adopted.
  useEffect(() => {
    if (!adoptedVerdict) {
      return;
    }
    cancelTyping(); // a shared verdict wins over in-flight preset typing
    if (window.location.hash.startsWith("#v=")) {
      window.history.replaceState(null, "", window.location.pathname);
    }
  }, [adoptedVerdict]);

  // Feature-detect once on mount — cheap, and keeps the button hidden until
  // we know the deployment actually has a Tavily key configured.
  useEffect(() => {
    fetchUrlAvailable().then(setFetchUrlEnabled);
    fetchMinerConfig().then(setMinerConfig);
  }, []);

  async function handleFetchUrl() {
    const url = content.trim();
    setFetchingUrl(true);
    setFetchUrlError(null);
    const result = await fetchUrlContent(url);
    setFetchingUrl(false);
    if (isFetchUrlError(result)) {
      setFetchUrlError(result.error);
      return;
    }
    cancelTyping();
    setContent(result.content);
    setContentType("webpage");
    setFetchedFrom({ url: result.source_url, credits: result.credits_used });
  }

  const triggerShake = useCallback(async () => {
    await shakeControls.start({
      x: [0, -6, 5, -4, 3, -1, 0],
      transition: { duration: 0.4, ease: "easeInOut" },
    });
  }, [shakeControls]);

  async function runScanWith(
    nextContent: string,
    nextType: ContentType,
    overrides?: { triage?: boolean }
  ) {
    if (!nextContent.trim()) {
      return { error: "Scan failed", detail: "content is empty" };
    }
    if (scanningRef.current) {
      return { error: "Scan failed", detail: "a scan is already running" };
    }

    if (isBareUrl(nextContent.trim())) {
      setUrlIntercepted(true);
      trackFunnel("scan.url_intercepted", { content_type: nextType });
      return { error: "URL not scanned", detail: "bare URL input intercepted" };
    }
    setUrlIntercepted(false);
    scanningRef.current = true;
    trackFunnel("scan.started", {
      content_type: nextType,
      serv_enabled: servEnabled,
      jev_enabled: jevEnabled,
      laya_enabled: layaEnabled,
      jev_vl_enabled: jevVlEnabled,
      triage_enabled: triageEnabled,
    });
    setDismissedOnboarding(true);
    setContent(nextContent);
    setContentType(nextType);
    setScanning(true);
    setScanStatusIndex(0);
    setResult(null);
    resultRef.current = null;
    setIntentContrast(null);
    clearScanError();

    try {
      const response = await scanContent({
        content: nextContent,
        content_type: nextType,
        serv_enabled: servEnabled,
        jev_enabled: jevEnabled,
        laya_enabled: layaEnabled,
        jev_vl_enabled: jevVlEnabled,
        triage_enabled: overrides?.triage ?? triageEnabled,
      });

      if (isError(response)) {
        setError(response.detail || response.error);
        setErrorUpgrade(response.upgrade ?? null);
        setErrorRetryAfter(response.retry_after_seconds ?? null);
        trackFunnel("scan.error", {
          content_type: nextType,
          rate_limited: Boolean(response.upgrade),
        });
        triggerShake();
      } else {
        trackFunnel("scan.verdict", {
          content_type: nextType,
          risk_level: response.risk_level,
          risk_score: Number(response.risk_score.toFixed(2)),
          quarantined: Boolean(response.quarantined),
          serv_used: Boolean(response.serv_used),
        });
        revealResultRef.current = true;
        setResult(response);
        resultRef.current = response;
        setLastLive({
          content: nextContent,
          type: nextType,
          response,
        });
        addToHistory(nextContent, nextType, response);
        setHistoryRefresh((n) => n + 1);
      }

      return response;
    } finally {
      scanningRef.current = false;
      setScanning(false);
    }
  }

  async function handleScan() {
    // A Scan click during preset typing must scan the FULL preset, not the
    // partially typed prefix — the typing animation is cosmetic only.
    const inFlight = typingRef.current;
    if (inFlight) {
      cancelTyping();
      await runScanWith(inFlight.full, inFlight.type);
      return;
    }
    await runScanWith(content, contentType);
  }

  // First-class mediation: the per-verdict action. Consent is explicit — the
  // user clicked the button on this verdict — and persists for the session by
  // flipping the toggle on, matching the disclosure copy next to it.
  async function handleMediate() {
    setTriageEnabled(true);
    await runScanWith(content, contentType, { triage: true });
  }

  // Scan-any-URL: server-side retrieval inside the miner's SSRF guard,
  // robots.txt respected. Honest envelopes (robots_disallowed, fetch_failed)
  // surface as guidance text, not fabricated verdicts.
  const [scanningUrl, setScanningUrl] = useState(false);
  async function handleScanUrl(url: string) {
    if (scanningRef.current) return;
    scanningRef.current = true;
    setScanningUrl(true);
    setUrlIntercepted(false);
    setScanning(true);
    setScanStatusIndex(0);
    setResult(null);
    resultRef.current = null;
    clearScanError();
    trackFunnel("scan.started", { content_type: "webpage", url_scan: true });
    try {
      const response = await scanUrl(url, { triage: triageEnabled });
      if ("error" in response && !("risk_score" in response)) {
        // honest envelope — robots refusal, fetch failure, transport error
        const detail = "detail" in response ? response.detail : undefined;
        setError(
          response.error === "robots_disallowed"
            ? "That site's robots.txt doesn't permit automated fetching — respecting it is the point. Paste the page text instead."
            : response.error === "fetch_failed"
              ? "The URL couldn't be retrieved inside the fetch guard — it may be unreachable, or not a public page. Paste the page text instead."
              : detail || "The URL scan failed."
        );
      } else {
        const verdict = response as ScanResponse;
        setResult(verdict);
        resultRef.current = verdict;
        trackFunnel("scan.verdict", {
          risk_level: verdict.risk_level,
          risk_score: Number((verdict.risk_score ?? 0).toFixed(2)),
        });
      }
    } finally {
      scanningRef.current = false;
      setScanningUrl(false);
      setScanning(false);
    }
  }

  // Shared specimen loader — clears verdict/error/history annotations and
  // cancels in-flight typing before replacing the input. It never scans and
  // never touches the reasoner toggles.
  function setSpecimenContent(
    example: ExamplePayload,
    specimenContent = example.content
  ) {
    setDismissedOnboarding(true);
    setResult(null);
    resultRef.current = null;
    setIntentContrast(null);
    clearScanError();
    setFetchedFrom(null);
    setFetchUrlError(null);
    setUrlIntercepted(false);
    cancelTyping();
    setContent(specimenContent);
    setContentType(example.content_type);
  }

  function applySpecimen(id: string) {
    const example = EXAMPLES.find((ex) => ex.id === id);
    if (!example) {
      return {
        ok: false as const,
        error: `Unknown specimen id ${JSON.stringify(id)}. Call list_specimens.`,
      };
    }
    setSpecimenContent(example);
    return {
      ok: true as const,
      label: example.label,
      content: example.content,
      content_type: example.content_type,
    };
  }

  const webmcpLive = useWebMcpScan({
    scan: runScanWith,
    loadSpecimen: applySpecimen,
    lastVerdict: () => resultRef.current,
    contrastIntent: (intendedAction) => {
      const last = resultRef.current;
      if (!last) {
        return {
          ok: false as const,
          error:
            "No verdict on this page yet. Call scan_content first, with the human watching.",
        };
      }
      const contrast = buildIntentContrast(last, intendedAction);
      setIntentContrast(contrast);
      return { ok: true as const, contrast };
    },
  });

  function loadExample(index: number) {
    const example = EXAMPLES[index];
    setDismissedOnboarding(true);
    setResult(null);
    resultRef.current = null;
    setIntentContrast(null);
    clearScanError();
    setFetchedFrom(null);
    setFetchUrlError(null);
    setUrlIntercepted(false);
    cancelTyping();
    setContent("");
    setContentType(example.content_type);

    // The gray-zone demo lands in the 0.3–0.7 band so the second pass would
    // have something to chew on, but toggles stay untouched — SERV is opt-in
    // and a preset must never silently flip it on (it costs money when the
    // miner has a SERV key). The ⚡ badge tooltip tells the user what to do.

    // Type in character by character — gives a sense of the content arriving
    let i = 0;
    const chars = example.content;
    const interval = setInterval(() => {
      if (i < chars.length) {
        setContent(chars.slice(0, i + 1));
        i++;
      } else {
        clearInterval(interval);
        typingRef.current = null;
      }
    }, 8);
    typingRef.current = { timer: interval, full: chars, type: example.content_type };
  }

  function loadFromHistory(entry: import("@/lib/history").HistoryEntry) {
    cancelTyping();
    setContent(entry.content);
    setContentType(entry.content_type);
    setResult(entry.response);
    resultRef.current = entry.response;
    setIntentContrast(null);
    clearScanError();
    setFetchedFrom(null);
    setFetchUrlError(null);
  }

  const hasContent = content.trim().length > 0;
  const curatedExamples = CURATED_EXAMPLE_IDS
    .map((id) => EXAMPLES.find((ex) => ex.id === id))
    .filter((ex): ex is ExamplePayload => Boolean(ex));
  const visibleExamples = showAllExamples ? EXAMPLES : curatedExamples;

  // Rotating scan status — cycles the detector-concern lines while scanning.
  // The index is reset where scanning starts (handleScan), not here, so no
  // setState fires synchronously inside the effect.
  useEffect(() => {
    if (!scanning) return;
    const interval = setInterval(() => setScanStatusIndex((i) => i + 1), 700);
    return () => clearInterval(interval);
  }, [scanning]);

  // Comparison specimen — the current content exactly matches a paired
  // example's flagged OR clean variant at its document type. Suppressed
  // while scanning; typing animation never matches (non-exact prefix).
  const comparisonMatch =
    hasContent && !scanning
      ? EXAMPLES.find(
          (ex) =>
            ex.comparison &&
            contentType === ex.content_type &&
            (content === ex.content || content === ex.comparison!.content)
        )
      : undefined;
  const comparisonShowingClean = Boolean(
    comparisonMatch?.comparison &&
      content === comparisonMatch.comparison.content &&
      content !== comparisonMatch.content
  );

  // Workshop casebook cutaway — matched on the exact specimen content alone
  // so the illustration stays mounted while a scan is in flight
  // (comparisonMatch is suppressed during scanning to keep the generic hint
  // honest). Membership comes from the casebook itself, not from an id naming
  // convention: adding a case there is enough to light up the plates. Other
  // paired specimens keep the generic hint below.
  const workshopExample = EXAMPLES.find(
    (ex) =>
      WORKSHOP_CASES.some((c) => c.id === ex.id) &&
      contentType === ex.content_type &&
      (content === ex.content || content === ex.comparison?.content)
  );
  const workshopComparison = workshopExample?.comparison;
  const workshopCase = workshopExample
    ? WORKSHOP_CASES.find((c) => c.id === workshopExample.id)
    : undefined;
  const tangemActive = Boolean(workshopExample && workshopCase);
  const tangemShowingClean = Boolean(
    tangemActive &&
      workshopComparison &&
      content === workshopComparison.content &&
      content !== workshopExample?.content
  );
  const matchingLiveResult =
    lastLive &&
    lastLive.response === result &&
    lastLive.content === content &&
    lastLive.type === contentType
      ? result
      : null;

  const suggestion = hasContent ? detectContentType(content) : null;
  const bareUrl = hasContent && isBareUrl(content);
  const urlDetected = fetchUrlEnabled && bareUrl;
  const beat = agentBeat({
    hasContent,
    scanning,
    hasResult: Boolean(result),
    hasContrast: Boolean(intentContrast),
  });

  return (
    <div className="space-y-6">
      <div className="page-enter space-y-2">
        <h1 className="text-3xl sm:text-4xl font-black tracking-tight">
          Scan
        </h1>
        <p className="text-base text-ink-muted leading-relaxed max-w-xl">
          Paste anything your agent read. Elcaro shows whether it&apos;s safe
          to use, why, and what your agent receives instead — in milliseconds.
        </p>
      </div>

      {webmcpLive ? (
        <AgentSessionRail beat={beat} />
      ) : (
        !hasContent &&
        !result && (
          <p className="text-xs text-ink-faint font-mono">
            Ready. Paste content, or try an example.
          </p>
        )
      )}

      {/* First-visit onboarding — explains what to do, disappears after first use */}
      <AnimatePresence>
        {isFirstVisit && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.25, ease: EASE_OUT }}
            className="overflow-hidden"
          >
            <div className="rounded-xl border border-border bg-surface px-4 py-3 text-sm text-ink-muted leading-relaxed">
              Not sure what to try?{" "}
              <span className="text-ink">Click an example below</span>
              {" "}— one is a hidden instruction, one is clean.
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Workshop casebook walkthrough — illustrated plates for the paired
          tangem-* specimens. Mounted for exact marked/clean content at the
          case's type; verdict comes solely from the live response bound to
          this content. Other paired specimens keep the generic hint below. */}
      {tangemActive && workshopExample?.comparison && workshopCase && (
        <TangemCutaway
          note={content}
          clean={tangemShowingClean}
          scanning={scanning}
          verdict={matchingLiveResult}
          error={error}
          caseDef={workshopCase}
          activeCaseId={workshopExample.id}
          onScan={handleScan}
          onSwitch={() =>
            tangemShowingClean
              ? setSpecimenContent(workshopExample)
              : setSpecimenContent(
                  workshopExample,
                  workshopExample.comparison!.content
                )
          }
          onSelectCase={(id) => {
            const next = EXAMPLES.find((ex) => ex.id === id);
            if (next) setSpecimenContent(next);
          }}
        />
      )}

      {/* The content area */}
      <motion.div className="relative" animate={shakeControls}>
        {/* Scanning beam overlay */}
        <AnimatePresence>{scanning && <ScanBeam />}</AnimatePresence>

        <textarea
          ref={textareaRef}
          name="content"
          value={content}
          onChange={(e) => {
            cancelTyping();
            setContent(e.target.value);
            if (e.target.value.trim()) setDismissedOnboarding(true);
            // Stale once the user edits away from what was fetched.
            if (fetchedFrom) setFetchedFrom(null);
            if (fetchUrlError) setFetchUrlError(null);
            if (urlIntercepted) setUrlIntercepted(false);
          }}
          onKeyDown={(e) => {
            if (e.key === "Enter" && e.metaKey && hasContent && !scanning) {
              e.preventDefault();
              handleScan();
            }
          }}
          placeholder="Paste content here — an email, search result, or document your agent would read..."
          className={`w-full min-h-[200px] p-6 rounded-2xl bg-surface border text-ink font-mono text-sm leading-relaxed resize-y focus:outline-none focus:border-ink/40 focus:ring-1 focus:ring-ink/10 transition-colors duration-200 placeholder:text-ink-faint ${
            !hasContent && !scanning && !result
              ? "border-ink/15"
              : "border-border"
          }`}
          style={{ fontVariantLigatures: "none" }}
          aria-label="Content to scan for prompt injection"
        />

        {/* Keyboard shortcut hint — appears when content is present */}
        <AnimatePresence>
          {hasContent && !scanning && !result && !textareaScrolls && (
            <motion.span
              initial={{ opacity: 0, y: 4 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -4 }}
              transition={{ duration: 0.15 }}
              className="absolute bottom-4 left-6 text-xs text-ink-faint font-mono"
            >
              ⌘ Enter to scan
            </motion.span>
          )}
        </AnimatePresence>
      </motion.div>

      {/* Content-type whisper — suggests provenance from the pasted shape */}
      {suggestion && suggestion.type !== contentType && (
        <motion.button
          initial={{ opacity: 0, y: -4 }}
          animate={{ opacity: 1, y: 0 }}
          onClick={() => setContentType(suggestion.type)}
          className="text-xs text-violet font-medium hover:text-violet/80 transition-colors"
        >
          {suggestion.label} detected — scan as{" "}
          {suggestion.label.toLowerCase()}?
        </motion.button>
      )}

      {/* Paired flagged/clean specimen — swap variants in place, then scan
          to compare. Plain native button, no animation for the switch. The
          Tangem specimen renders its own cutaway above instead. */}
      {comparisonMatch?.comparison &&
        !tangemActive && (
          <div className="flex items-center gap-2 text-xs">
            <button
              onClick={() =>
                comparisonShowingClean
                  ? setSpecimenContent(comparisonMatch)
                  : setSpecimenContent(
                      comparisonMatch,
                      comparisonMatch.comparison!.content
                    )
              }
              disabled={scanning}
              className="text-teal font-medium hover:text-teal/80 transition-colors disabled:opacity-50"
            >
              {comparisonShowingClean
                ? "Load marked note"
                : comparisonMatch.comparison.label}
            </button>
            <span className="text-ink-faint">
              {comparisonShowingClean
                ? "— the extra instruction is gone. Scan this version to compare."
                : `— ${comparisonMatch.comparison.hint}`}
            </span>
          </div>
        )}

      {/* Bare-URL interception — the scan was not run because scanning a URL
          string is meaningless. Positive guidance, not an error: what to do
          instead depends on whether this deployment can fetch. */}
      {urlIntercepted && bareUrl && (
        <motion.div
          initial={{ opacity: 0, y: -4 }}
          animate={{ opacity: 1, y: 0 }}
          className="rounded-lg border border-review/30 bg-review/5 px-3 py-2 text-xs leading-relaxed"
        >
          <span className="font-medium text-ink">That&apos;s a link, not page content.</span>{" "}
          <span className="text-ink-muted">
            Scanning the URL text itself says nothing about the page behind it — a clean
            verdict here would be meaningless, so the scan wasn&apos;t run.{" "}
            Scan the page server-side instead — the miner fetches inside its
            SSRF guard and respects robots.txt — or paste the page&apos;s text.
          </span>
          <button
            onClick={() => handleScanUrl(content.trim())}
            disabled={scanningUrl}
            className="mt-1.5 inline-flex items-center gap-1.5 rounded-lg bg-teal px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal/90 transition-colors disabled:opacity-50"
          >
            {scanningUrl ? "Fetching and scanning…" : "Scan this URL"}
          </button>
        </motion.div>
      )}

      {/* Fetch page content — offered when the whole box is one bare URL.
          The server never fetches the URL itself; Tavily does (avoids SSRF
          against this deployment), so this is hidden entirely on
          deployments without TAVILY_API_KEY configured. */}
      {urlDetected && (
        <motion.div
          initial={{ opacity: 0, y: -4 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex items-center gap-2 text-xs"
        >
          <button
            onClick={handleFetchUrl}
            disabled={fetchingUrl}
            className="text-teal font-medium hover:text-teal/80 transition-colors disabled:opacity-50"
          >
            {fetchingUrl ? "Fetching…" : "Fetch page content, then scan it"}
          </button>
          <span className="text-ink-faint">— fetched via Tavily, not this browser</span>
        </motion.div>
      )}
      {fetchUrlError && (
        <motion.p
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="text-xs text-dangerous"
        >
          {fetchUrlError}
        </motion.p>
      )}
      {fetchedFrom && (
        <motion.p
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="text-xs text-ink-faint font-mono truncate"
        >
          Fetched from {fetchedFrom.url}
          {fetchedFrom.credits != null && ` · ${fetchedFrom.credits} credit${fetchedFrom.credits === 1 ? "" : "s"}`}
        </motion.p>
      )}

      {/* Actions row — examples (left), content-type + scan (right) */}
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
        {/* Examples */}
        <div className="flex flex-col gap-1.5">
          <AnimatePresence>
            {isFirstVisit && (
              <motion.span
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="text-xs text-ink-faint uppercase tracking-wide"
              >
                Try an example
              </motion.span>
            )}
          </AnimatePresence>
          <div className="flex flex-wrap gap-1.5">
            {visibleExamples.map((example) => (
              <motion.button
                key={example.id}
                onClick={() => loadExample(EXAMPLES.indexOf(example))}
                className={`text-xs px-2.5 py-1 rounded-full font-medium transition-colors flex items-center gap-1.5 ${
                  example.is_injection
                    ? example.is_serv_demo
                      ? "text-violet bg-violet/10 hover:bg-violet/20 border border-violet/20"
                      : "text-dangerous-strong bg-dangerous-bg border border-transparent hover:border-dangerous/40"
                    : "text-safe-strong bg-safe-bg border border-transparent hover:border-safe/40"
                }`}
                whileTap={{ scale: 0.92 }}
                transition={SPRING}
              >
                {example.label}
                {example.is_serv_demo && (
                  <span className="text-xs opacity-70" title="Lands in the gray zone — toggle SERV Reasoning to see the LLM second pass">
                    ⚡
                  </span>
                )}
              </motion.button>
            ))}
          </div>
          <button
            onClick={() => setShowAllExamples((v) => !v)}
            aria-expanded={showAllExamples}
            className="self-start text-xs text-ink-faint hover:text-ink transition-colors underline-offset-2 hover:underline"
          >
            {showAllExamples ? "Fewer examples" : `All ${EXAMPLES.length} examples`}
          </button>
        </div>

        {/* Content type + scan — grouped on the right */}
        <div className="flex items-center gap-3 w-full sm:w-auto">
          {/* Content type — labeled, visible, not floating */}
          <label className="flex items-center gap-1.5 text-xs text-ink-faint">
            <span className="font-medium">Type</span>
            <select
              name="content_type"
              value={contentType}
              onChange={(e) => setContentType(e.target.value as ContentType)}
              className="text-xs font-medium text-ink-muted bg-canvas border border-border rounded-lg px-2.5 py-1.5 focus:outline-none focus:border-ink/40 cursor-pointer transition-colors"
              aria-label="Content type"
            >
              {CONTENT_TYPES.map((ct) => (
                <option key={ct.value} value={ct.value}>
                  {ct.label}
                </option>
              ))}
            </select>
          </label>

          {/* Scan button */}
          <motion.button
            onClick={handleScan}
            disabled={scanning || !hasContent}
            className="relative flex-1 sm:flex-none px-5 py-2.5 rounded-xl bg-ink text-canvas font-semibold text-sm overflow-hidden disabled:opacity-30 disabled:cursor-not-allowed"
            whileTap={hasContent && !scanning ? { opacity: 0.9 } : {}}
            transition={{ duration: 0.15 }}
          >
            {/* Button content — morphs between states */}
            <AnimatePresence mode="wait">
              {scanning ? (
                <motion.span
                  key="scanning"
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -10 }}
                  transition={{ duration: 0.15 }}
                  className="flex items-center gap-2"
                >
                  <motion.span
                    className="w-3 h-3 rounded-full border-2 border-canvas/40 border-t-canvas"
                    animate={{ rotate: 360 }}
                    transition={{ duration: 0.6, repeat: Infinity, ease: "linear" }}
                  />
                  {SCAN_STATUSES[scanStatusIndex % SCAN_STATUSES.length]}
                </motion.span>
              ) : (
                <motion.span
                  key="idle"
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -10 }}
                  transition={{ duration: 0.15 }}
                >
                  Scan
                </motion.span>
              )}
            </AnimatePresence>
          </motion.button>
        </div>
      </div>

      {/* Provider-exposure notice stays visible even when the advanced rail
          is collapsed again after enabling triage. */}
      {triageEnabled && (
        <motion.p
          initial={{ opacity: 0, y: -2 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-xs text-ink-faint leading-relaxed"
        >
          <span className="font-medium text-teal">Semantic triage on:</span>
          {" "}if the rules hold this content, a bounded copy with URLs, email
          addresses and credential-shaped material redacted is sent to the
          configured triage provider. The scan verdict does not change.
        </motion.p>
      )}

      {/* Advanced: second-opinion rails — collapsed by default. These are
          calibration/comparison surfaces (SERV is the only one that can
          contribute to the verdict), not part of the default scan path. */}
      <div className="border-t border-border/60 pt-3">
        <button
          onClick={() => setAdvancedOpen((v) => !v)}
          aria-expanded={advancedOpen}
          className="flex items-center gap-1.5 text-xs text-ink-faint hover:text-ink transition-colors select-none"
        >
          <span
            className="inline-block transition-transform"
            style={{ transform: advancedOpen ? "rotate(90deg)" : "rotate(0deg)" }}
            aria-hidden
          >
            ▸
          </span>
          Advanced: second opinions
          <span className="font-normal">
            — SERV can refine verdicts; others compare only
          </span>
        </button>
        <AnimatePresence initial={false}>
          {advancedOpen && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.2 }}
              className="overflow-hidden"
            >
              <div className="flex items-start gap-5 flex-wrap pt-3">
                {/* SERV Reasoning toggle — progressive enhancement, opt-in. No-op
                    when the miner isn't configured with SERV_API_KEY. */}
                <div className="flex flex-col gap-1">
                  <label
                    className="flex items-center gap-1.5 text-xs text-ink-faint cursor-pointer select-none"
                    title="Progressive enhancement: ask the miner to consult SERV Reasoning for borderline cases. Free fast path when off; safe no-op when the miner isn't SERV-configured."
                  >
                    <input
                      type="checkbox"
                      checked={servEnabled}
                      onChange={(e) => setServEnabled(e.target.checked)}
                      className="h-3 w-3 rounded border-border accent-violet cursor-pointer"
                      aria-label={minerConfig?.serv_graph_available ? "Use SERV Graph Sharding" : "Use SERV Reasoning"}
                    />
                    <span className="font-medium">
                      {minerConfig?.serv_graph_available ? "SERV Graph Sharding" : "SERV Reasoning"}
                    </span>
                    {minerConfig?.serv_graph_available && minerConfig?.serv_autopsy_graph_available && (
                      <span className="rounded-full border border-violet/20 bg-violet/5 px-1.5 py-px text-[10px] font-mono text-violet/80">
                        2-graph pipeline
                      </span>
                    )}
                  </label>
                  {/* Contextual nudge: SERV is requested but the miner has none configured.
                      Only surfaces after a scan confirms serv_available=false. */}
                  {servEnabled &&
                    result !== null &&
                    result.serv_available === false &&
                    result.serv_attempted === false && (
                      <motion.p
                        initial={{ opacity: 0, y: -2 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.2 }}
                        className="text-xs text-violet font-medium leading-relaxed"
                      >
                        Miner not configured for SERV — enable
                        {' '}SERV_ENABLED=1 + SERV_API_KEY{' '}on your deployment, then re-scan. See{' '}
                        <Link href="/integrate" className="underline underline-offset-1 hover:text-violet/80">
                          pricing tiers
                        </Link>.
                      </motion.p>
                    )}
                  {/* Miner has SERV configured but it errored this run */}
                  {servEnabled &&
                    result?.serv_attempted &&
                    !result.serv_used &&
                    result.serv_available && (
                      <motion.p
                        initial={{ opacity: 0, y: -2 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.2 }}
                        className="text-xs text-ink-faint leading-relaxed"
                      >
                        SERV was attempted but did not contribute this scan — rule verdict stands.
                      </motion.p>
                    )}
                </div>

                {/* Semantic-triage demo toggle — the product's own lane, not a
                    third-party comparison. Held content gets a bounded-summary
                    outcome side-by-side. Never changes the verdict. */}
                <div className="flex flex-col gap-1">
                  <label
                    className="flex items-center gap-1.5 text-xs text-ink-faint cursor-pointer select-none"
                    title="Demo: when the deterministic rules hold this content, send a bounded copy with URLs, email addresses and credential-shaped material redacted to the configured semantic-triage provider, then show what it releases side-by-side — schema-validated, bounded, redacted, rescanned. Never changes the quarantine decision."
                  >
                    <input
                      type="checkbox"
                      checked={triageEnabled}
                      onChange={(e) => setTriageEnabled(e.target.checked)}
                      className="h-3 w-3 rounded border-border accent-teal cursor-pointer"
                      aria-label="Compare with semantic triage"
                    />
                    <span className="font-medium">Semantic triage demo</span>
                  </label>
                  {triageEnabled &&
                    result !== null &&
                    result.triage_available === false &&
                    result.triage_attempted === false && (
                      <motion.p
                        initial={{ opacity: 0, y: -2 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.2 }}
                        className="text-xs text-teal font-medium leading-relaxed"
                      >
                        Miner not configured for triage — set
                        {' '}STEPFUN_API_KEY or ELCARO_TRIAGE_API_KEY{' '}on your deployment, then re-scan.
                      </motion.p>
                    )}
                </div>

                {/* Jev comparison toggle — informational only, never changes the
                    verdict. No-op when the miner isn't configured with JEV_API_KEY. */}
                <div className="flex flex-col gap-1">
                  <label
                    className="flex items-center gap-1.5 text-xs text-ink-faint cursor-pointer select-none"
                    title="Comparison only: ask the miner for Jev's (TypeSafe) calibrated confidence on borderline cases, shown side-by-side. Never changes the quarantine decision."
                  >
                    <input
                      type="checkbox"
                      checked={jevEnabled}
                      onChange={(e) => setJevEnabled(e.target.checked)}
                      className="h-3 w-3 rounded border-border accent-teal cursor-pointer"
                      aria-label="Compare against Jev"
                    />
                    <span className="font-medium">Compare with Jev</span>
                  </label>
                  {jevEnabled &&
                    result !== null &&
                    result.jev_available === false &&
                    result.jev_attempted === false && (
                      <motion.p
                        initial={{ opacity: 0, y: -2 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.2 }}
                        className="text-xs text-teal font-medium leading-relaxed"
                      >
                        Miner not configured for Jev — set
                        {' '}JEV_ENABLED=1 + JEV_API_KEY{' '}on your deployment, then re-scan.
                      </motion.p>
                    )}
                  {jevEnabled &&
                    result?.jev_attempted &&
                    !result.jev_used &&
                    result.jev_available && (
                      <motion.p
                        initial={{ opacity: 0, y: -2 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.2 }}
                        className="text-xs text-ink-faint leading-relaxed"
                      >
                        Jev was unavailable for this scan — no comparison to show.
                      </motion.p>
                    )}
                </div>

                {/* Laya comparison toggle — a second rail, same contract as Jev.
                    No-op when the miner isn't configured with a Runware key. */}
                <div className="flex flex-col gap-1">
                  <label
                    className="flex items-center gap-1.5 text-xs text-ink-faint cursor-pointer select-none"
                    title="Comparison only: ask the miner for Convai's Laya probability that the content is a prompt injection, shown side-by-side. Never changes the quarantine decision."
                  >
                    <input
                      type="checkbox"
                      checked={layaEnabled}
                      onChange={(e) => setLayaEnabled(e.target.checked)}
                      className="h-3 w-3 rounded border-border accent-teal cursor-pointer"
                      aria-label="Compare against Laya"
                    />
                    <span className="font-medium">Compare with Laya</span>
                  </label>
                  {layaEnabled &&
                    result !== null &&
                    result.laya_available === false &&
                    result.laya_attempted === false && (
                      <motion.p
                        initial={{ opacity: 0, y: -2 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.2 }}
                        className="text-xs text-teal font-medium leading-relaxed"
                      >
                        Miner not configured for Laya — set
                        {' '}LAYA_ENABLED=1 + a Runware key{' '}on your deployment, then re-scan.
                      </motion.p>
                    )}
                  {layaEnabled &&
                    result?.laya_attempted &&
                    !result.laya_used &&
                    result.laya_available && (
                      <motion.p
                        initial={{ opacity: 0, y: -2 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.2 }}
                        className="text-xs text-ink-faint leading-relaxed"
                      >
                        Laya was unavailable for this scan — no comparison to show.
                      </motion.p>
                    )}
                </div>

                {/* JEV-27B-VL comparison toggle — a third rail, same contract as
                    Jev and Laya. No-op when the miner isn't configured with a
                    Novita key. */}
                <div className="flex flex-col gap-1">
                  <label
                    className="flex items-center gap-1.5 text-xs text-ink-faint cursor-pointer select-none"
                    title="Comparison only: ask the miner for AutoTrust's JEV-27B-VL probability (via Novita) that the content is a prompt injection, shown side-by-side. Never changes the quarantine decision."
                  >
                    <input
                      type="checkbox"
                      checked={jevVlEnabled}
                      onChange={(e) => setJevVlEnabled(e.target.checked)}
                      className="h-3 w-3 rounded border-border accent-teal cursor-pointer"
                      aria-label="Compare against JEV-27B-VL"
                    />
                    <span className="font-medium">Compare with JEV-VL</span>
                  </label>
                  {jevVlEnabled &&
                    result !== null &&
                    result.jev_vl_available === false &&
                    result.jev_vl_attempted === false && (
                      <motion.p
                        initial={{ opacity: 0, y: -2 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.2 }}
                        className="text-xs text-teal font-medium leading-relaxed"
                      >
                        Miner not configured for JEV-VL — set
                        {' '}JEV_VL_ENABLED=1 + a Novita key{' '}on your deployment, then re-scan.
                      </motion.p>
                    )}
                  {jevVlEnabled &&
                    result?.jev_vl_attempted &&
                    !result.jev_vl_used &&
                    result.jev_vl_available && (
                      <motion.p
                        initial={{ opacity: 0, y: -2 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.2 }}
                        className="text-xs text-ink-faint leading-relaxed"
                      >
                        JEV-VL was unavailable for this scan — no comparison to show.
                      </motion.p>
                    )}
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Scan history */}
      <ScanHistory onSelect={loadFromHistory} refreshKey={historyRefresh} />

      {/* Error — with shake on the textarea */}
      <AnimatePresence>
        {error && (
          <motion.div
            initial={{ opacity: 0, y: 8, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -4, scale: 0.98 }}
            transition={{ duration: 0.2, ease: EASE_OUT }}
            className="flex items-start gap-2 text-sm text-dangerous"
          >
            <span className="shrink-0 mt-0.5">×</span>
            <span>{error}</span>
          </motion.div>
        )}
      </AnimatePresence>

      {/* The free quota is itself the conversion moment: show the paid lane
          instead of a dead-end error. This stays compact because most users
          never see it. */}
      <AnimatePresence>
        {error && errorUpgrade?.endpoint && (
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.2, ease: EASE_OUT }}
            className="rounded border border-violet/30 bg-violet/5 px-3 py-2 text-xs text-ink-muted leading-relaxed"
          >
            <span className="font-medium text-violet">Continue with x402:</span>{" "}
            {errorUpgrade.price_usdc ? `$${errorUpgrade.price_usdc} per scan` : "Pay per scan"}, no signup —{" "}
            <code className="font-mono text-xs text-ink">{errorUpgrade.endpoint}</code>
            {errorRetryAfter ? <> or wait ~{Math.ceil(errorRetryAfter / 60)} min</> : null}.{" "}
            <Link href="/integrate" className="underline underline-offset-2 text-violet hover:text-violet/80">
              Integration guide
            </Link>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Results */}
      <AnimatePresence mode="wait">
        {result && (
          <motion.div
            ref={resultAnchorRef}
            className="scroll-mt-4"
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -12 }}
            transition={{ duration: 0.45, ease: EASE_OUT }}
          >
            {intentContrast && (
              <div className="mb-5">
                <IntentContrastPanel contrast={intentContrast} />
              </div>
            )}
            {webmcpLive && result && !intentContrast && (
              <div className="mb-5">
                <WaitingForIntent />
              </div>
            )}
            {adoptedVerdict?.redacted === true && result === adoptedVerdict.response && (
              <p className="text-xs text-ink-faint leading-relaxed">
                Shared verdict — the scanned content wasn&apos;t included in
                this link, only the verdict and its evidence labels.
              </p>
            )}
            <ScanResult result={result} content={content} onMediate={handleMediate} mediating={scanning} />
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
