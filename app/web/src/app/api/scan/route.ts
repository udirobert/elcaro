import { NextResponse } from "next/server";
import {
  minerForwardHeaders,
  rateLimitPassthroughHeaders,
} from "@/lib/miner-proxy";

const MINER_URL = process.env.ELCARO_MINER_URL || "http://localhost:8000";

export async function POST(request: Request) {
  try {
    const body = await request.json();

    // Forward ?serv=1 (or =0) as a query param to the miner. Body's
    // serv_enabled wins if the caller didn't pass ?serv, so the UI
    // checkbox stays the canonical toggle.
    const url = new URL(request.url);
    const servQuery = url.searchParams.get("serv");
    const servFromQuery =
      servQuery === "1" || servQuery === "true" ? true
        : servQuery === "0" || servQuery === "false" ? false
          : undefined;

    // Same override pattern for Jev's comparison toggle.
    const jevQuery = url.searchParams.get("jev");
    const jevFromQuery =
      jevQuery === "1" || jevQuery === "true" ? true
        : jevQuery === "0" || jevQuery === "false" ? false
          : undefined;

    // Same override pattern for Laya's comparison toggle.
    const layaQuery = url.searchParams.get("laya");
    const layaFromQuery =
      layaQuery === "1" || layaQuery === "true" ? true
        : layaQuery === "0" || layaQuery === "false" ? false
          : undefined;

    // Same override pattern for the JEV-27B-VL (Novita) comparison toggle.
    const jevVlQuery = url.searchParams.get("jevvl");
    const jevVlFromQuery =
      jevVlQuery === "1" || jevVlQuery === "true" ? true
        : jevVlQuery === "0" || jevVlQuery === "false" ? false
          : undefined;

    // Same override pattern for the semantic-triage demo toggle.
    const triageQuery = url.searchParams.get("triage");
    const triageFromQuery =
      triageQuery === "1" || triageQuery === "true" ? true
        : triageQuery === "0" || triageQuery === "false" ? false
          : undefined;

    const minerResponse = await fetch(`${MINER_URL}/scan`, {
      method: "POST",
      headers: minerForwardHeaders(request, { premium: false }),
      body: JSON.stringify({
        content: body.content,
        content_type: body.content_type || "document",
        deep_analysis: body.deep_analysis || false,
        serv_enabled:
          servFromQuery !== undefined ? servFromQuery : (body.serv_enabled || false),
        jev_enabled:
          jevFromQuery !== undefined ? jevFromQuery : (body.jev_enabled || false),
        laya_enabled:
          layaFromQuery !== undefined ? layaFromQuery : (body.laya_enabled || false),
        jev_vl_enabled:
          jevVlFromQuery !== undefined ? jevVlFromQuery : (body.jev_vl_enabled || false),
        triage_enabled:
          triageFromQuery !== undefined ? triageFromQuery : (body.triage_enabled || false),
      }),
    });

    if (!minerResponse.ok) {
      // The miner's 429 is already a client-actionable upsell payload. Pass it
      // through unchanged (including Retry-After/rate-limit headers) instead
      // of burying it inside a generic proxy error.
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
      const errorText = await minerResponse.text();
      return NextResponse.json(
        { error: "Miner error", detail: errorText },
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
        detail:
          "The detection engine is currently unreachable. Please try again.",
      },
      { status: 503 }
    );
  }
}
