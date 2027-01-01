import type { ContentType, ScanResponse } from "./types";

// Shareable verdicts — encoded in the URL fragment (#v=...) so nothing is
// stored server-side. The miner is stateless (an on-chain requirement) and
// scans never touch a database: the content lives only in the link the user
// chooses to share. See docs/growth-loops.md for the privacy rationale.

export interface SharedVerdict {
  // Null when the link was shared redacted: the verdict travels without the
  // scanned content, so pasted material never ends up in chat logs, link
  // previews, or browser history beyond the sharer's own machine.
  content: string | null;
  content_type: ContentType;
  response: ScanResponse;
  shared_at: number;
  redacted?: boolean;
}

// The redacted response shape: verdict, bands, technique labels, confidence
// and the miner's signature travel; anything embedding the scanned text —
// matched spans, context excerpts, the safe-content-as-original passthrough —
// does not. human_summary is kept when present: it is the triage lane's
// bounded, redacted mediation artifact, designed for release.
export function redactResponseForShare(
  response: ScanResponse,
  originalContent: string
): ScanResponse {
  const clone = JSON.parse(JSON.stringify(response)) as ScanResponse;
  if (clone.safe_content === originalContent) {
    delete (clone as unknown as Record<string, unknown>).safe_content;
  }
  if (Array.isArray(clone.indicators)) {
    for (const ind of clone.indicators) {
      const rec = ind as unknown as Record<string, unknown>;
      delete rec.matched_text;
      delete rec.context_before;
      delete rec.context_after;
      // Slim for link weight: the recipient view needs the evidence labels,
      // not the full threat-card prose. Descriptions, remediation and TTP
      // refs are the bulk of the payload and every byte is URL length.
      delete rec.description;
      delete rec.remediation;
      delete rec.ttp_refs;
    }
  }
  delete (clone as unknown as Record<string, unknown>).summary;
  if (clone.triage_outcome) {
    delete (clone.triage_outcome as unknown as Record<string, unknown>).safe_content;
  }
  return clone;
}

function bytesToBase64Url(bytes: Uint8Array): string {
  let binary = "";
  const chunkSize = 0x8000; // avoid stack overflow on large payloads
  for (let i = 0; i < bytes.length; i += chunkSize) {
    binary += String.fromCharCode(...bytes.subarray(i, i + chunkSize));
  }
  return btoa(binary)
    .replace(/\+/g, "-")
    .replace(/\//g, "_")
    .replace(/=+$/, "");
}

function base64UrlToBytes(encoded: string): Uint8Array {
  const b64 = encoded.replace(/-/g, "+").replace(/_/g, "/");
  const binary = atob(b64 + "=".repeat((4 - (b64.length % 4)) % 4));
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes;
}

export function encodeVerdict(verdict: SharedVerdict): string {
  const json = JSON.stringify(verdict);
  return bytesToBase64Url(new TextEncoder().encode(json));
}

export function decodeVerdict(fragment: string): SharedVerdict | null {
  try {
    const json = new TextDecoder().decode(base64UrlToBytes(fragment));
    const parsed = JSON.parse(json) as SharedVerdict;
    if (
      (typeof parsed?.content === "string" ||
        (parsed?.content === null && parsed?.redacted === true)) &&
      typeof parsed?.content_type === "string" &&
      parsed?.response &&
      typeof parsed.response.risk_score === "number" &&
      typeof parsed.response.risk_level === "string"
    ) {
      return parsed;
    }
    return null;
  } catch {
    return null;
  }
}
