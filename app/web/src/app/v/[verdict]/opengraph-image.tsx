import { ImageResponse } from "next/og";
import { getOgFonts } from "@/components/og-creative";
import { decodeVerdict } from "@/lib/share";

export const alt = "Elcaro scan verdict — what the agent would receive";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

const BAND_COLORS: Record<string, { accent: string; label: string }> = {
  safe: { accent: "#14B8A6", label: "ALLOWED" },
  low: { accent: "#E8A33D", label: "REVIEW" },
  suspicious: { accent: "#E8A33D", label: "REVIEW" },
  dangerous: { accent: "#E5533D", label: "HELD" },
};

// Per-scan OG card — the shareable artifact. Renders the verdict encoded in
// the link path: band, score, evidence labels, scan date. Never any scanned
// content, because the redacted permalink doesn't carry any.
export default async function OGImage({
  params,
}: {
  params: Promise<{ verdict: string }>;
}) {
  const { verdict: encoded } = await params;
  const verdict = decodeVerdict(encoded);

  if (!verdict) {
    return new ImageResponse(
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          backgroundColor: "#FAFAF8",
          color: "#1A1A18",
          fontFamily: "Satoshi",
          fontSize: 40,
        }}
      >
        Elcaro — scan what your agent reads
      </div>,
      { ...size, fonts: await getOgFonts() }
    );
  }

  const { response } = verdict;
  const band = BAND_COLORS[response.risk_level] ?? BAND_COLORS.low;
  const quarantined =
    Boolean((response as unknown as Record<string, unknown>).quarantined) ||
    response.risk_score >= 0.5;
  const outcomeLabel = quarantined
    ? response.triage_outcome?.action === "bounded_summary"
      ? "HELD · MEDIATED TO A SAFE SUMMARY"
      : "HELD — AGENT RECEIVES A NOTICE"
    : band.label;
  const techniques = (response.flagged_techniques ?? []).slice(0, 4);
  const scannedAt = response.scanned_at
    ? new Date(response.scanned_at * 1000).toLocaleDateString("en-US", {
        year: "numeric",
        month: "short",
        day: "numeric",
      })
    : null;

  return new ImageResponse(
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        backgroundColor: "#FAFAF8",
        padding: 64,
        fontFamily: "Satoshi",
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
        <div
          style={{
            width: 14,
            height: 14,
            borderRadius: 7,
            backgroundColor: band.accent,
          }}
        />
        <span style={{ fontSize: 28, color: "#6B6B68", letterSpacing: 4 }}>
          ELCARO SCAN VERDICT
        </span>
      </div>

      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 56,
          marginTop: 48,
        }}
      >
        <span
          style={{
            fontSize: 148,
            fontWeight: 900,
            color: band.accent,
            lineHeight: 1,
            minWidth: 340,
          }}
        >
          {response.risk_score.toFixed(2)}
        </span>
        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          <span
            style={{
              fontSize: 38,
              fontWeight: 700,
              color: "#1A1A18",
            }}
          >
            {outcomeLabel}
          </span>
          <span style={{ fontSize: 28, color: "#6B6B68" }}>
            {quarantined
              ? "Hidden instructions caught before they reached the agent"
              : "Scanned before the content reached the model"}
          </span>
        </div>
      </div>

      <div
        style={{
          display: "flex",
          gap: 12,
          marginTop: 56,
          flexWrap: "wrap",
        }}
      >
        {techniques.map((t) => (
          <span
            key={t}
            style={{
              fontSize: 24,
              color: "#1A1A18",
              border: "2px solid #E4E4DE",
              borderRadius: 8,
              padding: "8px 18px",
              backgroundColor: "#FFFFFF",
            }}
          >
            {String(t).replace(/_/g, " ")}
          </span>
        ))}
        {techniques.length === 0 && (
          <span style={{ fontSize: 24, color: "#6B6B68" }}>
            no injection techniques detected
          </span>
        )}
      </div>

      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          marginTop: "auto",
          alignItems: "center",
        }}
      >
        <span style={{ fontSize: 24, color: "#8B8B86" }}>
          {scannedAt ? `scanned ${scannedAt}` : ""}
          {response.signature ? " · signed by the miner" : ""}
        </span>
        <span style={{ fontSize: 24, color: "#8B8B86" }}>
          elcaro.trustfall.xyz
        </span>
      </div>
    </div>,
    { ...size, fonts: await getOgFonts() }
  );
}
