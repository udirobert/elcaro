# Chrome Web Store submission — Elcaro IPI Guard

Everything the CWS listing form asks for, drafted so submission is a
copy-paste exercise. Items that still need owner action are marked **[owner]**.

## Listing copy

**Name:** Elcaro IPI Guard

**Summary (132 chars max):**
```
Scan the open Gmail message for indirect prompt injection — hidden instructions aimed at your AI agent — before you act on it.
```

**Description:**
```
Elcaro IPI Guard scans the email you're reading for indirect prompt injection: hidden instructions embedded in otherwise normal-looking messages, written to hijack an AI agent that reads them.

One click on the Scan button in the Gmail toolbar (or ⌘⇧S / Alt+S) gives you:

• SAFE / CAUTION / BLOCK — a verdict, not just a score
• The injection techniques that fired, named plainly
• A one-line instruction on what to do next
• The scan's risk score with a proportional meter

Why this exists: agents that read email, browse the web, or process documents can be steered by instructions hidden in that content — to forward data, change payment details, or bypass their own safeguards. You can't see these instructions by reading the message as a human; they are written for the model, not for you. Elcaro reads the way the model reads.

Privacy, in one paragraph: the message text you scan is sent to Elcaro's scan service over HTTPS, processed for the verdict, and never stored — scan history lives only in this browser, in chrome.storage.local, and you can erase it from the popup at any time. No account. No tracking. No analytics. No ads.

Elcaro is open source: github.com/udirobert/elcaro
```

**Category:** Productivity
**Language:** English

## Permission justifications (required per permission/host)

**`storage`**
```
Keeps your scan history and preferences (first-run state) on your own machine
using chrome.storage.local. Nothing is sent to us — the history never leaves
the browser and can be erased from the extension popup.
```

**Host permission: `https://api.elcaro.trustfall.xyz/*`**
```
This is Elcaro's scan service. When you click Scan, the open message's text is
sent here over HTTPS, analyzed for injection techniques, and the verdict is
returned. The text is processed for the response and is not stored, logged, or
shared.
```

**Host permission: `https://mail.google.com/*` (content script)**
```
The extension reads the text of the message you explicitly choose to scan,
and only when you click Scan or press the shortcut. It does not read your
inbox, list mail, or scan in the background.
```

**Remote code:** none — no remotely hosted code, all logic ships in the package.

## Privacy practices answers (data collection form)

Answer the form honestly. Transmitting message text off the device counts as
collection under the store's definition, even though Elcaro does not retain it:

| Question | Answer |
|---|---|
| Collects user data? | **Yes** |
| Data types | **Personal communications** (the text of the message you scan) |
| Purpose | App functionality — analyzing the message for indirect prompt injection |
| Sold to third parties? | No |
| Used for creditworthiness or lending? | No |
| Used for advertising, profiling, or unrelated purposes? | No |
| Retained by the developer? | No — processed for the response; scan history stays in the browser |
| Transferred to third parties? | No |

CWS wording for the single-purpose + data-use disclosure:

```
Single purpose: scanning the open Gmail message for indirect prompt injection.

Data use: the text of a message you explicitly scan is transmitted over HTTPS
to the scan service for analysis and is not stored, sold, or used for any
other purpose. Scan history is stored only locally in your browser and is
erasable. The extension does not use or transfer data for purposes unrelated
to its single purpose, does not use data for creditworthiness or lending,
and does not sell user data.
```

## Privacy policy (hosted)

Live at <https://elcaro.trustfall.xyz/privacy-extension> (verified 2026-12-10).
Paste that URL into the listing. The text hosted there is the draft below.

```
Elcaro IPI Guard — Privacy Policy

What we receive. When you click Scan (or press the shortcut), the text of the
Gmail message currently open in your browser is sent over HTTPS to the Elcaro
scan service (api.elcaro.trustfall.xyz) for analysis.

What we do with it. The text is analyzed in memory for indirect prompt
injection techniques and the verdict is returned to your browser. Message
content is never written to disk, logged, or stored on the server.

What we never do. We do not read your inbox. We do not scan in the
background. We do not sell, share, or mine message content. There is no
account, no tracking, no analytics, and no advertising.

What stays on your machine. Scan history (verdict band, score, date) is kept
in your browser's local storage so the popup can show your day at a glance.
It never leaves your browser and can be erased at any time from the popup
("Clear history").

Contact. github.com/udirobert/elcaro — issues welcome.
```

## Pre-submission checklist

- [x] Icons 16/32/48/128 (violet tile, white "e")
- [x] Minimal permissions — `storage` + the scan host only
- [x] aria-live + focus management on the overlay
- [x] Version bumped to 1.0.1 in manifest.json
- [x] Privacy policy hosted: https://elcaro.trustfall.xyz/privacy-extension — LIVE
- [x] Extension repointed to Elcaro's deterministic scanner (2026-12-10);
      the Telegraph bridge, devnode host permission, rail picker, per-scan
      payment, and daily cap are gone from the shipping build
- [ ] 1280×800 screenshots ×1–3 (scan flow: SAFE example + BLOCK example) **[owner — needs a real Gmail account]**
- [ ] 128×128 store icon = icons/icon-128.png ✓
- [ ] Test account / instructions for reviewers: "Open any email in Gmail,
      click Scan in the thread toolbar. A demo scan is possible on any
      message — no fixtures, account, or payment needed."
- [x] Zip built: `app/extension/gmail-scan.zip` (rebuilt 2026-12-10, v1.0.1).
      Build from inside the extension directory so `manifest.json` is at the
      archive root — the 2026-11-27 zip wrapped everything in a `gmail-scan/`
      folder and the store would reject it:
      `cd app/extension/gmail-scan && zip -r ../gmail-scan.zip . -x '.*' -x '*.md'`

## Known reviewer-friction risks

1. **"Reads your email" sensitivity.** The justifications lean on the explicit
   user-triggered scan. Do not add automatic scanning — it would flip the
   privacy story and likely sink review.
2. **Gmail DOM fragility.** If Gmail changes its markup, the Scan button may
   stop mounting. The extraction is heuristic by necessity; review-time
   breakage is the most likely functional rejection.
3. **No payment or account path.** Scans are free to the user and need no
   sign-in, so there is no billing or credential flow to justify.
