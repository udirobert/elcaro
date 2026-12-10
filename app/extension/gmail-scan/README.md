# Elcaro IPI Guard — Gmail extension

One-click scan of the open Gmail message for **indirect prompt injection**. The
message text goes to Elcaro's deterministic scanner; the overlay shows
SAFE / CAUTION / BLOCK with a risk score, the techniques that fired, and a
plain-language next step. No build step, no account, no wallet.

## Load it

1. Chrome → `chrome://extensions` → enable **Developer mode**.
2. **Load unpacked** → select `app/extension/gmail-scan/`.
3. Open Gmail and open a message. The **Scan** button appears in the thread
   toolbar (a `MutationObserver` re-mounts it as Gmail re-renders; reload the
   tab if it is missing).
4. Click the toolbar icon for the service status card and how-to.

## What the user sees

- **Instant feedback.** The overlay opens the moment you click Scan, with an
  animated progress bar while the scanner runs. Nothing spins silently.
- **A verdict, not a score.** Each band carries a one-line next action —
  *"Don't act on this message. It contains instructions aimed at an AI agent."*
  A proportional risk meter sits under the header, and flagged techniques
  render as chips rather than a comma-joined string.
- **SAFE gets out of the way** — it dismisses itself after 8s. CAUTION and
  BLOCK stay until dismissed, by button, click-outside, or `Escape`.
- **Failures explain themselves.** Every error is a human headline plus an
  explanation, with the failure code tucked behind a **Details** disclosure.
  Retryable errors get a **Scan again** button.
- **The toolbar badge** carries the result (`!` red, `?` amber) for six
  seconds, then settles into the day's running count of BLOCKed messages —
  the number someone actually wants to glance at. Zero blocks, no badge.
- **Re-scanning is instant.** Verdicts are cached in the service worker for 5
  minutes; cached verdicts say so.
- **Scan without the mouse.** `⌘⇧S` (macOS) / `Alt+S` — rebindable at
  <kbd>chrome://extensions/shortcuts</kbd>. The shortcut lands in the same
  content-script path as a click and hits the same cache.
- **Today, at a glance.** The popup opens on a proportional bar of the day's
  scans — clear / caution / blocked — with a "Clear history" button.
  History lives in `chrome.storage.local` and never leaves the machine, the
  same stance as the site's `/supervise` page. It is erasable on purpose.
- **One tip, once.** The first scan mentions the keyboard shortcut; after
  that the overlay never nags.

### What it deliberately does not do

It never trims quoted replies or signatures out of the message before
scanning. It would cut noise and false positives, and it would also be a
bypass: an attacker who wants their instructions ignored just writes
`-----Original Message-----` above them. Everything visible in the open
message is scanned.

## How it works

`content.js` extracts the open message (`.ii.gt` / `.a3s` heuristics, with a
selection-aware fallback) when the user clicks Scan or presses the shortcut.
`background.js` posts it to Elcaro's scanner:

```
POST https://api.elcaro.trustfall.xyz/scan
{ "content": "<message text>", "content_type": "email" }
```

The response is normalized (`risk_score`, `risk_level`, `flagged_techniques`,
`quarantined`, `summary`) and banded exactly as the `/integrate` page
prescribes: `risk_score ≥ 0.5` → BLOCK, `≥ 0.3` → CAUTION, else SAFE. A 200
with no score is shown as *NO VERDICT*, never dressed up as a risk score.

`background.js` also owns the 15s client timeout, the verdict cache, badge
state, local history, and a single `ERROR_COPY` map from failure modes to
human sentences. `content.js` renders whatever `ui` object it is handed and
never sees an HTTP status.

Message text goes to Elcaro only: there is no third-party miner network in the
shipping path, no payment, no wallet, and no daily quota. The scanner processes
the text for the response and does not store it.

## Permissions

```json
"permissions": ["storage"],
"host_permissions": ["https://api.elcaro.trustfall.xyz/*"],
"content_scripts": [{ "matches": ["https://mail.google.com/*"] }]
```

`storage` keeps the local scan history and first-run flag. The host permission
is the scan service. The content script reads the open message only when the
user asks for a scan — not the inbox, not the mail list, not in the background.

## History (2026-12-10)

Earlier builds routed scans through Telegraph's engine via a paid bridge
(`app/web/src/app/api/engine-ask/route.ts`) to count toward Telegraph Season II.
Season II closed 2026-12-01 with no Elcaro entry, so counted volume no longer
matters, and the auto-router sometimes returned a signal rather than an
injection verdict. The store build now calls Elcaro's deterministic `/scan`
directly. The bridge remains for other clients; its configuration is documented
in the route's own docstring.

## Tests

`app/extension/tests/` drives the extension in jsdom against a Gmail-shaped
fixture and the real popup HTML:

- `content.test.mjs` — button mount, extraction, the progress state, each
  band's copy, the shortcut path, the no-verdict path, the error path,
  `Escape`/Dismiss, and a guard that no env var name or protocol jargon leaks
  into the overlay.
- `popup.test.mjs` — renders the popup against stubbed worker replies (live,
  unreachable, empty history) and asserts what the user reads. The popup's
  loudest failure mode is a null element, so every `$("id")` is checked
  against a rendered panel.

```bash
cd app/extension/tests && npm install && npm test
```

They have already earned their keep: the content test caught the message body
being read with `innerText` only, which jsdom (and some other engines) do not
implement, so every scan shipped an empty message.

## Known gaps

- **Gmail extraction hardening** — `.ii.gt` / `.a3s` heuristics will need
  iteration; test with plain, quoted, and HTML-heavy mail.
- **Full-report deep link** — the overlay stops at a summary while the API
  already returns evidence, offsets and TTP mappings.
- **Accessibility** — `aria-live` and focus management exist; a pass with a
  screen reader is still owed.
- **Outlook web** and the "agent reads email" checkpoint (same verdict via
  middleware / MCP).
