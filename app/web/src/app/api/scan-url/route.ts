import { NextResponse } from "next/server";
import {
  minerForwardHeaders,
  rateLimitPassthroughHeaders,
} from "@/lib/miner-proxy";

const MINER_URL = process.env.ELCARO_MINER_URL || "http://localhost:8000";

// Proxy for the scan-any-URL surface. The miner fetches inside its SSRF
// guard, respects robots.txt, and scans what comes back — the browser never
// fetches the target itself, so CORS is irrelevant and the provenance is
// honest: this is a server-side retrieval, disclosed as such.
export async function POST(request: Request) {
  try {
    const body = await request.json();

    if (typeof body.url !== "string" || !body.url.trim()) {
      return NextResponse.json(
        { error: "bad_url", detail: "a URL is required" },
        { status: 400 }
      );
    }

    const minerResponse = await fetch(`${MINER_URL}/scan-url`, {
      method: "POST",
      headers: minerForwardHeaders(request, { premium: false }),
      body: JSON.stringify({
        url: body.url,
        triage_enabled: body.triage_enabled || false,
      }),
    });

    if (!minerResponse.ok) {
      if (minerResponse.status === 429) {
        const rateLimitBody = await minerResponse.json().catch(() => ({
          error: "free_scan_rate_limited",
          message: "Free scan limit reached.",
        }));
        return NextResponse.json(rateLimitBody, {
          status: 429,
          headers: rateLimitPassthroughHeaders(minerResponse),
        });
      }
      const errorBody = await minerResponse.json().catch(() => null);
      return NextResponse.json(
        errorBody ?? { error: "Miner error", detail: "scan-url failed" },
        { status: minerResponse.status }
      );
    }

    const data = await minerResponse.json();
    return NextResponse.json(data);
  } catch (err) {
    console.error("Elcaro miner unreachable:", err);
    return NextResponse.json(
      {
        error: "Scanner unavailable",
        detail: "The detection engine is currently unreachable. Please try again.",
      },
      { status: 503 }
    );
  }
}
