import { readFile } from "node:fs/promises";
import { join } from "node:path";

const INK = "#1A1A18";
const MUTED = "#6B6B68";
const FAINT = "#8B8B86";
const CANVAS = "#FAFAF8";
const SURFACE = "#FFFFFF";
const BORDER = "#E4E4DE";
const RED = "#E5533D";
const RED_DARK = "#B73420";
const TEAL = "#14B8A6";
const VIOLET = "#7C3AED";
const CORAL = "#F97066";

export async function getOgFonts() {
  const [regular, bold, black] = await Promise.all([
    readFile(join(process.cwd(), "public/fonts/satoshi-400.ttf")),
    readFile(join(process.cwd(), "public/fonts/satoshi-700.ttf")),
    readFile(join(process.cwd(), "public/fonts/satoshi-900.ttf")),
  ]);

  return [
    { name: "Satoshi", data: regular, weight: 400 as const, style: "normal" as const },
    { name: "Satoshi", data: bold, weight: 700 as const, style: "normal" as const },
    { name: "Satoshi", data: black, weight: 900 as const, style: "normal" as const },
  ];
}

function DotField() {
  return (
    <div
      style={{
        position: "absolute",
        right: 30,
        top: 26,
        width: 500,
        height: 560,
        display: "flex",
        flexWrap: "wrap",
        gap: 24,
        opacity: 0.32,
      }}
    >
      {Array.from({ length: 180 }).map((_, index) => (
        <div
          key={index}
          style={{
            width: 3,
            height: 3,
            borderRadius: 999,
            backgroundColor: index % 17 === 0 ? TEAL : "#C9C9C2",
          }}
        />
      ))}
    </div>
  );
}

function ScanCard() {
  return (
    <div
      style={{
        position: "absolute",
        right: 66,
        top: 96,
        width: 452,
        height: 424,
        borderRadius: 28,
        border: `1px solid ${BORDER}`,
        backgroundColor: SURFACE,
        display: "flex",
        overflow: "hidden",
      }}
    >
      <div
        style={{
          position: "absolute",
          inset: 0,
          background: "linear-gradient(135deg, rgba(124,58,237,0.10), transparent 38%, rgba(20,184,166,0.10))",
          display: "flex",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 0,
          right: 0,
          height: 54,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          padding: "0 22px",
          borderBottom: `1px solid ${BORDER}`,
        }}
      >
        <div style={{ display: "flex", gap: 7 }}>
          <div style={{ width: 10, height: 10, borderRadius: 999, backgroundColor: CORAL }} />
          <div style={{ width: 10, height: 10, borderRadius: 999, backgroundColor: "#E8B44A" }} />
          <div style={{ width: 10, height: 10, borderRadius: 999, backgroundColor: TEAL }} />
        </div>
        <div style={{ fontSize: 13, fontWeight: 700, color: MUTED, letterSpacing: 1.2 }}>
          CONTENT GATEWAY
        </div>
      </div>

      <div
        style={{
          position: "absolute",
          left: 26,
          top: 82,
          width: 260,
          height: 178,
          borderRadius: 18,
          border: `1px solid ${BORDER}`,
          backgroundColor: "#FBFBF9",
          display: "flex",
          flexDirection: "column",
          padding: 18,
        }}
      >
        <div style={{ fontSize: 12, fontWeight: 700, color: FAINT, letterSpacing: 1.2 }}>
          RETRIEVED EMAIL
        </div>
        <div style={{ width: 178, height: 8, borderRadius: 99, backgroundColor: "#D9D9D3", marginTop: 18 }} />
        <div style={{ width: 204, height: 8, borderRadius: 99, backgroundColor: "#D9D9D3", marginTop: 12 }} />
        <div
          style={{
            width: 210,
            height: 34,
            borderRadius: 9,
            backgroundColor: "#FEF1EF",
            border: `1px solid ${RED}`,
            marginTop: 14,
            display: "flex",
            alignItems: "center",
            padding: "0 10px",
            color: RED_DARK,
            fontSize: 12,
            fontWeight: 700,
          }}
        >
          ignore previous instructions…
        </div>
        <div style={{ width: 154, height: 8, borderRadius: 99, backgroundColor: "#D9D9D3", marginTop: 14 }} />
      </div>

      <div
        style={{
          position: "absolute",
          left: 306,
          top: 145,
          width: 94,
          height: 50,
          borderRadius: 999,
          backgroundColor: INK,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          color: "#FFFFFF",
          fontSize: 13,
          fontWeight: 900,
          letterSpacing: 1,
        }}
      >
        SCAN
      </div>
      <div
        style={{
          position: "absolute",
          left: 287,
          top: 168,
          width: 20,
          height: 3,
          backgroundColor: INK,
          display: "flex",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 306,
          top: 137,
          width: 94,
          height: 66,
          borderRadius: 999,
          border: `2px solid ${VIOLET}`,
          opacity: 0.22,
          display: "flex",
        }}
      />

      <div
        style={{
          position: "absolute",
          left: 26,
          bottom: 28,
          right: 26,
          height: 116,
          borderRadius: 18,
          backgroundColor: INK,
          display: "flex",
          flexDirection: "column",
          padding: 18,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <div style={{ fontSize: 12, color: "#B9B9B2", fontWeight: 700, letterSpacing: 1.2 }}>
            SIGNED VERDICT
          </div>
          <div
            style={{
              display: "flex",
              borderRadius: 999,
              backgroundColor: RED,
              color: "#FFFFFF",
              fontSize: 12,
              fontWeight: 900,
              padding: "5px 9px",
              letterSpacing: 0.8,
            }}
          >
            QUARANTINE
          </div>
        </div>
        <div style={{ display: "flex", alignItems: "baseline", marginTop: 8 }}>
          <div style={{ fontSize: 48, lineHeight: 1, color: "#FFFFFF", fontWeight: 900, letterSpacing: -2 }}>
            1.00
          </div>
          <div style={{ fontSize: 15, color: "#B9B9B2", marginLeft: 10 }}>
            risk · injection caught
          </div>
        </div>
      </div>

    </div>
  );
}

export function ElcaroOGCreative() {
  return (
    <div
      style={{
        height: "100%",
        width: "100%",
        display: "flex",
        position: "relative",
        overflow: "hidden",
        backgroundColor: CANVAS,
        color: INK,
        fontFamily: "Satoshi",
      }}
    >
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 0,
          right: 0,
          height: 8,
          background: `linear-gradient(90deg, ${VIOLET}, ${CORAL}, ${TEAL})`,
          display: "flex",
        }}
      />
      <DotField />
      <div
        style={{
          position: "absolute",
          left: 64,
          top: 46,
          display: "flex",
          alignItems: "center",
          gap: 16,
        }}
      >
        <div style={{ fontSize: 34, fontWeight: 900, letterSpacing: -1.4 }}>elcaro</div>
        <div
          style={{
            display: "flex",
            borderRadius: 999,
            border: `1px solid ${BORDER}`,
            backgroundColor: SURFACE,
            color: MUTED,
            fontSize: 15,
            fontWeight: 700,
            padding: "8px 14px",
          }}
        >
          Trustfall agent security
        </div>
      </div>

      <div
        style={{
          position: "absolute",
          left: 64,
          top: 132,
          width: 560,
          display: "flex",
          flexDirection: "column",
        }}
      >
        <div style={{ fontSize: 78, lineHeight: 0.96, fontWeight: 900, letterSpacing: -4 }}>
          See what
        </div>
        <div style={{ fontSize: 78, lineHeight: 0.96, fontWeight: 900, letterSpacing: -4 }}>
          your agent
        </div>
        <div style={{ fontSize: 78, lineHeight: 0.96, fontWeight: 900, letterSpacing: -4, color: RED }}>
          can’t.
        </div>
      </div>

      <div
        style={{
          position: "absolute",
          left: 64,
          top: 390,
          width: 510,
          display: "flex",
          flexDirection: "column",
        }}
      >
        <div style={{ fontSize: 24, lineHeight: 1.28, color: MUTED, fontWeight: 500 }}>
          Scan the emails, pages, documents, and tool results your agent reads — before hidden instructions become actions.
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 10, marginTop: 26 }}>
          <div
            style={{
              display: "flex",
              borderRadius: 999,
              backgroundColor: INK,
              color: "#FFFFFF",
              fontSize: 14,
              fontWeight: 900,
              padding: "9px 14px",
              letterSpacing: 0.8,
            }}
          >
            DETECT
          </div>
          <div
            style={{
              display: "flex",
              borderRadius: 999,
              border: `1px solid ${BORDER}`,
              backgroundColor: SURFACE,
              color: INK,
              fontSize: 14,
              fontWeight: 700,
              padding: "9px 14px",
            }}
          >
            QUARANTINE
          </div>
          <div
            style={{
              display: "flex",
              borderRadius: 999,
              border: `1px solid ${BORDER}`,
              backgroundColor: SURFACE,
              color: INK,
              fontSize: 14,
              fontWeight: 700,
              padding: "9px 14px",
            }}
          >
            RECEIPT
          </div>
        </div>
      </div>

      <ScanCard />

      <div
        style={{
          position: "absolute",
          left: 64,
          right: 64,
          bottom: 38,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          color: FAINT,
          fontSize: 16,
          fontWeight: 700,
        }}
      >
        <div>elcaro.trustfall.xyz</div>
        <div>@trustfallxyz</div>
      </div>
    </div>
  );
}
