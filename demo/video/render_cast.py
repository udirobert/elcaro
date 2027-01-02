"""Deterministic asciinema-cast renderer for the Elcaro demo film.

Replays a .cast through pyte terminal emulation and renders film-quality
frames with a mono font — resolution-independent, re-renderable, with full
control over font size, crop, and playback-speed segments.

Usage:
    python3 render_cast.py INPUT.cast --out out.mp4 [--fps 30] [--font-size 30]
        [--cols 200] [--rows 50] [--speed 1.0] [--from-seconds N] [--to-seconds N]
        [--scale 2]
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import pyte
from PIL import Image, ImageDraw, ImageFont

# Step-Code-like dark palette
BG = (18, 18, 22)
FG = (210, 210, 215)
ANSI = {
    "black": (40, 42, 54),
    "red": (255, 85, 85),
    "green": (80, 250, 123),
    "yellow": (241, 250, 140),
    "blue": (98, 164, 255),
    "magenta": (255, 121, 198),
    "cyan": (139, 233, 253),
    "white": (248, 248, 242),
    "brightblack": (98, 104, 124),
    "brightred": (255, 110, 110),
    "brightgreen": (105, 255, 148),
    "brightyellow": (255, 255, 165),
    "brightblue": (130, 190, 255),
    "brightmagenta": (255, 146, 213),
    "brightcyan": (164, 255, 255),
    "brightwhite": (255, 255, 255),
    "default": FG,
}


def resolve_color(name: str | None, default: tuple) -> tuple:
    if not name or name == "default":
        return default
    return ANSI.get(name.lower(), default)


def load_events(cast_path: Path):
    lines = cast_path.read_text().splitlines()
    header = json.loads(lines[0])
    events = [json.loads(line) for line in lines[1:] if line.strip()]
    if header.get("version", 2) >= 3:
        # v3 timestamps are deltas since the previous event — accumulate
        elapsed = 0.0
        for ev in events:
            elapsed += ev[0]
            ev[0] = elapsed
    return header, events


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cast")
    ap.add_argument("--out", required=True)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--font-size", type=int, default=30)
    ap.add_argument("--cols", type=int, default=200)
    ap.add_argument("--rows", type=int, default=50)
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--from-seconds", type=float, default=0.0)
    ap.add_argument("--to-seconds", type=float, default=None)
    ap.add_argument("--pad-x", type=int, default=28)
    ap.add_argument("--pad-y", type=int, default=22)
    args = ap.parse_args()

    cast_path = Path(args.cast)
    header, events = load_events(cast_path)
    cols = args.cols or header.get("width", 200)
    rows = args.rows or header.get("height", 50)

    screen = pyte.Screen(cols, rows)
    stream = pyte.ByteStream(screen)

    font_path = "/System/Library/Fonts/Menlo.ttc"
    font = ImageFont.truetype(font_path, args.font_size, index=0)
    bold_font = ImageFont.truetype(font_path, args.font_size, index=1)
    # measure cell
    probe = font.getbbox("M")
    cell_w = int(font.getlength("M"))
    cell_h = int((probe[3] - probe[1]) * 1.32)
    width = cols * cell_w + args.pad_x * 2
    height = rows * cell_h + args.pad_y * 2

    total_time = events[-1][0] if events else 0
    end_time = min(args.to_seconds, total_time) if args.to_seconds else total_time
    start_time = args.from_seconds
    duration = max(0.0, end_time - start_time) / args.speed
    n_frames = int(duration * args.fps) + 1

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = subprocess.Popen(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{width}x{height}",
            "-r",
            str(args.fps),
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "18",
            "-preset",
            "medium",
            "-movflags",
            "+faststart",
            str(out_path),
        ],
        stdin=subprocess.PIPE,
    )

    # glyph cache: (char, fg, bold) -> rendered tile overlay params
    glyph_cache: dict = {}

    def glyph_tile(ch, color, bold):
        key = (ch, color, bold)
        tile = glyph_cache.get(key)
        if tile is None:
            f = bold_font if bold else font
            tile = f, color
            glyph_cache[key] = tile
        return tile

    def render_frame() -> bytes:
        img = Image.new("RGB", (width, height), BG)
        draw = ImageDraw.Draw(img)
        for y in range(rows):
            row = screen.buffer.get(y)
            if row is None:
                continue
            for x in range(cols):
                cell = row.get(x)
                if cell is None or cell.data == " ":
                    continue
                fg = resolve_color(cell.fg, FG)
                if cell.reverse:
                    bg = fg
                    fg = resolve_color(cell.bg, BG)
                    draw.rectangle(
                        [
                            args.pad_x + x * cell_w,
                            args.pad_y + y * cell_h,
                            args.pad_x + (x + 1) * cell_w,
                            args.pad_y + (y + 1) * cell_h,
                        ],
                        fill=bg,
                    )
                elif cell.bg not in (None, "default"):
                    draw.rectangle(
                        [
                            args.pad_x + x * cell_w,
                            args.pad_y + y * cell_h,
                            args.pad_x + (x + 1) * cell_w,
                            args.pad_y + (y + 1) * cell_h,
                        ],
                        fill=resolve_color(cell.bg, BG),
                    )
                f, color = glyph_tile(cell.data, fg, bool(cell.bold))
                draw.text(
                    (args.pad_x + x * cell_w, args.pad_y + y * cell_h),
                    cell.data,
                    font=f,
                    fill=color,
                )
        return img.tobytes()

    # walk events; feed bytes up to each frame's cast-time
    event_idx = 0
    n_events = len(events)
    frame = 0
    last_report = -1
    while frame < n_frames:
        video_t = frame / args.fps  # seconds in output video
        cast_t = start_time + video_t * args.speed
        while event_idx < n_events:
            ev = events[event_idx]
            if ev[0] > cast_t:
                break
            if ev[1] == "o":
                stream.feed(ev[2].encode("utf-8", errors="replace"))
            event_idx += 1
        ffmpeg.stdin.write(render_frame())
        pct = int(frame * 100 / n_frames)
        if pct != last_report and pct % 10 == 0:
            print(f"  {pct}%", flush=True)
            last_report = pct
        frame += 1

    ffmpeg.stdin.close()
    ffmpeg.wait()
    print(f"rendered {n_frames} frames -> {out_path} ({width}x{height}@{args.fps})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
