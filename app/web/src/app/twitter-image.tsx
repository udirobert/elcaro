import { ImageResponse } from "next/og";
import { ElcaroOGCreative, getOgFonts } from "@/components/og-creative";

export const alt = "Elcaro — scan what your agent reads before hidden instructions become actions";
export const size = { width: 1200, height: 628 };
export const contentType = "image/png";

export default async function TwitterImage() {
  return new ImageResponse(<ElcaroOGCreative />, {
    ...size,
    fonts: await getOgFonts(),
  });
}
