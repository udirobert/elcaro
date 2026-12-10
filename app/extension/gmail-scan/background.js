// Elcaro IPI Guard — background service worker (MV3).
//
// One rail: POST https://api.elcaro.trustfall.xyz/scan
//   { "content": "<message text>", "content_type": "email" }
// Elcaro's deterministic scanner answers with risk_score, risk_level,
// flagged_techniques, a summary and a quarantined payload; the overlay renders
// that. Message text goes to Elcaro only — no third-party miner network — and
// is processed for the answer, not stored.
//
// This worker also owns everything the user should never have to think about:
// request timeouts, a short verdict cache (a re-scan of the same message is
// instant), a local scan history, toolbar badge state, the keyboard shortcut,
// and the single mapping from failure modes to human copy. The content script
// renders what `ui` it is handed and never sees an HTTP status.
//
// A note on what we deliberately do NOT do: we never trim quoted replies or
// signatures out of the message before scanning. It would cut noise and false
// positives, and it would also be a bypass — an attacker who wants their
// instructions ignored just writes "-----Original Message-----" above them.
// Everything the user can see in the open message is scanned.

const SCAN_URL = "https://api.elcaro.trustfall.xyz/scan";
const HEALTH_URL = "https://api.elcaro.trustfall.xyz/health";

// A scan normally answers in milliseconds; this only bounds a dead network,
// so the user gets our copy and a Retry button rather than a hung spinner.
const SCAN_TIMEOUT_MS = 15_000;
const STATUS_TIMEOUT_MS = 5_000;

// Verdict cache. Re-clicking Scan on the message you just scanned should be
// instant. Keyed by content hash, TTL CACHE_TTL_MS, bounded to CACHE_MAX
// entries (oldest evicted first).
const CACHE_TTL_MS = 5 * 60 * 1000;
const CACHE_MAX = 50;
const verdictCache = new Map();

// Local scan history. Stays on this machine (chrome.storage.local) and is the
// only thing the popup reports on — it mirrors the /supervise page's stance
// that scan history is the user's, not ours. Capped, and clearable from the
// popup, because a privacy feature you cannot erase is not a privacy feature.
const HISTORY_KEY = "history";
const HISTORY_MAX = 100;
const BADGE_REVERT_MS = 6_000;

// code -> what the user is told. Keep this the only place infra strings get
// translated; the overlay never sees a status code or an env var name.
const ERROR_COPY = {
  QUERY_TOO_LARGE: {
    headline: "That message is too long to scan",
    detail: "Try it on a shorter message — the scanner stops at 60,000 characters.",
    tone: "error",
    retryable: false,
  },
  RATE_LIMITED: {
    headline: "Too many scans right now",
    detail: "Wait a minute, then try again.",
    tone: "warn",
    retryable: true,
  },
  UPSTREAM: {
    headline: "Scans are temporarily unavailable",
    detail: "The Elcaro service couldn't finish this scan. Try again in a moment.",
    tone: "warn",
    retryable: true,
  },
  TIMEOUT: {
    headline: "That took too long",
    detail: "The Elcaro service didn't answer in 15 seconds. Your message wasn't scanned.",
    tone: "warn",
    retryable: true,
  },
  NETWORK: {
    headline: "Can't reach the Elcaro service",
    detail: "Check your connection and try again.",
    tone: "warn",
    retryable: true,
  },
};

const DEFAULT_ERROR = {
  headline: "Scan failed",
  detail: "Something went wrong on the way to the Elcaro service. Try again.",
  tone: "error",
  retryable: true,
};

function copyFor(code, fallbackMessage) {
  return ERROR_COPY[code] || { ...DEFAULT_ERROR, detail: fallbackMessage || DEFAULT_ERROR.detail };
}

function failWith(ui, code, extra) {
  const err = new Error(ui.headline);
  err.ui = { ...ui, code: code || null };
  if (extra) err.ui.detail_extra = extra;
  return err;
}

// Cheap FNV-1a: enough to key a cache, and it never puts message text in a map
// key we might ever log.
function contentKey(content) {
  let h = 0x811c9dc5;
  for (let i = 0; i < content.length; i++) {
    h ^= content.charCodeAt(i);
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return content.length + ":" + h.toString(16);
}

function cacheGet(key) {
  const hit = verdictCache.get(key);
  if (!hit) return null;
  if (Date.now() - hit.at > CACHE_TTL_MS) {
    verdictCache.delete(key);
    return null;
  }
  return hit.result;
}

function cachePut(key, result) {
  verdictCache.set(key, { at: Date.now(), result });
  while (verdictCache.size > CACHE_MAX) {
    verdictCache.delete(verdictCache.keys().next().value);
  }
}

function codeForStatus(status) {
  if (status === 413) return "QUERY_TOO_LARGE";
  if (status === 429) return "RATE_LIMITED";
  return "UPSTREAM";
}

async function askScan(content, contentType) {
  let resp;
  try {
    resp = await fetch(SCAN_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ content, content_type: contentType }),
      signal: AbortSignal.timeout(SCAN_TIMEOUT_MS),
    });
  } catch (e) {
    const timedOut = e instanceof Error && e.name === "TimeoutError";
    throw failWith(copyFor(timedOut ? "TIMEOUT" : "NETWORK"), timedOut ? "TIMEOUT" : "NETWORK");
  }
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    const code = codeForStatus(resp.status);
    throw failWith(copyFor(code), code, data.detail || data.error || null);
  }
  return data;
}

// Normalize the scanner's answer into the shape the overlay renders.
//
// The deterministic scanner returns one verdict, so these fields are stable;
// the fallbacks only keep a malformed response from being dressed up as a
// risk score. A response with no score and no techniques is not a verdict,
// and the overlay says so rather than inventing one.
function normalize(data) {
  const riskScore = typeof data.risk_score === "number" ? data.risk_score : null;
  const techniques = Array.isArray(data.flagged_techniques) ? data.flagged_techniques : [];
  const riskLevel = data.risk_level || data.label || null;
  const verdict = riskScore !== null || riskLevel !== null || techniques.length > 0;
  return {
    verdict,
    riskScore,
    riskLevel,
    summary: data.summary || data.human_summary || "",
    techniques,
    quarantined: Boolean(data.quarantined),
    signature: data.signature || null,
    raw: data,
  };
}

// Band exactly like the integrate page prescribes: >=0.5 BLOCK,
// >=0.3 CAUTION, else SAFE. Only meaningful for a verdict — a non-verdict
// answer from the auto-router gets UNKNOWN and a neutral presentation.
function band(result) {
  if (result.verdict === false) return "UNKNOWN";
  const s = result.riskScore;
  if (s === null) return "UNKNOWN";
  if (s >= 0.5) return "BLOCK";
  if (s >= 0.3) return "CAUTION";
  return "SAFE";
}

// --- local scan history -----------------------------------------------------

async function readHistory() {
  const got = await chrome.storage.local.get(HISTORY_KEY);
  return Array.isArray(got[HISTORY_KEY]) ? got[HISTORY_KEY] : [];
}

async function recordScan(entry) {
  const history = await readHistory();
  history.unshift(entry);
  await chrome.storage.local.set({ [HISTORY_KEY]: history.slice(0, HISTORY_MAX) });
  return history.slice(0, HISTORY_MAX);
}

async function clearHistory() {
  await chrome.storage.local.remove(HISTORY_KEY);
  verdictCache.clear();
}

function isToday(iso) {
  return new Date(iso).toDateString() === new Date().toDateString();
}

/** Counts + a short recent list, which is all the popup renders. */
async function historySummary() {
  const history = await readHistory();
  const today = history.filter((h) => isToday(h.at));
  const tally = { safe: 0, caution: 0, block: 0, unknown: 0 };
  for (const h of today) tally[String(h.band || "unknown").toLowerCase()] += 1;
  return {
    today: today.length,
    tally,
    blockedToday: tally.block,
    recent: history.slice(0, 4),
    stored: history.length,
  };
}

// Toolbar badge: the user gets feedback even when the overlay is off-screen.
// After a few seconds it settles into the day's running count of BLOCKed
// messages, which is the number someone actually wants to glance at.
async function setBadge(text, color) {
  try {
    await chrome.action.setBadgeText({ text: text || "" });
    if (text) await chrome.action.setBadgeBackgroundColor({ color });
  } catch {
    /* action API unavailable in some contexts; the overlay is the real UI */
  }
}

const BAND_BADGE = {
  BLOCK: ["!", "#b91c1c"],
  CAUTION: ["?", "#b45309"],
  UNKNOWN: ["?", "#4b5563"],
  SAFE: ["", "#15803d"],
};

let badgeTimer = null;

async function restBadge() {
  const { blockedToday } = await historySummary();
  if (blockedToday > 0) await setBadge(String(blockedToday), "#b91c1c");
  else await setBadge("", "#15803d");
}

async function announceBand(b) {
  if (badgeTimer) clearTimeout(badgeTimer);
  const [text, color] = BAND_BADGE[b] || BAND_BADGE.UNKNOWN;
  await setBadge(text, color);
  badgeTimer = setTimeout(() => {
    restBadge().catch(() => {});
  }, BADGE_REVERT_MS);
}

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg?.type === "elcaro:history") {
    historySummary()
      .then((summary) => sendResponse({ ok: true, summary }))
      .catch(() => sendResponse({ ok: false }));
    return true;
  }

  if (msg?.type === "elcaro:clear-history") {
    clearHistory()
      .then(() => restBadge())
      .then(() => sendResponse({ ok: true }))
      .catch(() => sendResponse({ ok: false }));
    return true;
  }

  if (msg?.type === "elcaro:status") {
    (async () => {
      try {
        const resp = await fetch(HEALTH_URL, {
          signal: AbortSignal.timeout(STATUS_TIMEOUT_MS),
        });
        const data = await resp.json().catch(() => ({}));
        sendResponse({ ok: resp.ok && data.status === "healthy", status: data });
      } catch {
        sendResponse({ ok: false, status: null });
      }
    })();
    return true;
  }

  if (msg?.type !== "elcaro:scan") return; // async sendResponse used below

  (async () => {
    const { content, contentType } = msg;
    const key = contentKey(content || "");
    const cached = cacheGet(key);
    if (cached) {
      await announceBand(cached.band);
      sendResponse({ ok: true, result: { ...cached, cached: true } });
      return;
    }

    await setBadge("···", "#7c3aed");
    try {
      const result = normalize(await askScan(content, contentType));
      result.band = band(result);
      cachePut(key, result);
      await announceBand(result.band);
      // Only real verdicts enter the history — a failed ask is not a finding,
      // and counting it would make the day's numbers a lie.
      await recordScan({
        at: new Date().toISOString(),
        band: result.band,
        riskScore: result.riskScore,
        techniques: result.techniques.slice(0, 3),
        quarantined: result.quarantined,
      }).catch(() => {});
      sendResponse({ ok: true, result });
    } catch (e) {
      await setBadge("!", "#b91c1c");
      sendResponse({
        ok: false,
        ui: e.ui || copyFor(null, String(e.message || e)),
        code: (e.ui && e.ui.code) || e.code || null,
      });
    }
  })();

  return true; // keep the message channel open for the async reply
});

// Keyboard shortcut (⌘⇧S / Alt+S by default, rebindable at
// chrome://extensions/shortcuts). Asks the active tab's content script to
// scan, so it behaves exactly like clicking the button — same code path, same
// cache. If the active tab isn't Gmail there is no content script
// to answer and the message is simply dropped.
chrome.commands?.onCommand.addListener(async (command) => {
  if (command !== "scan-current") return;
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab?.id) return;
    await chrome.tabs.sendMessage(tab.id, { type: "elcaro:trigger-scan" });
  } catch {
    /* no receiver: not a Gmail tab, or the content script hasn't mounted */
  }
});
