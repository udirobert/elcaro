#!/usr/bin/env python3
"""Generate Dec 6 two-graph OpenServ Expansion Round social assets."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence" / "social"
FONT_DIR = ROOT / "app" / "web" / "public" / "fonts"
GRAPH1_HEATMAP = ROOT / "evidence" / "graph1-v3-cost-heatmap.png"
GRAPH2_HEATMAP = ROOT / "evidence" / "graph2-autopsy-cost-heatmap.png"
FRAME_OUT = Path("/tmp/v2-frames")  # noqa: S108 - explicit inspection artifact location

W, H = 1280, 720
FPS = 24
SCENE_LENGTHS = [2.4, 3.4, 3.2, 3.0, 2.0]
TRANSITION = 0.28
FRAMES = int(sum(SCENE_LENGTHS) * FPS)

# The public graph canvas begins at x≈293 in the 1438×724 captures. The
# requested x=340 crop excludes the workspace sidebar but clips the NODE
# HEATMAP legend, so this crop starts just inside the public canvas instead.
PUBLIC_CROP = (295, 75, 1380, 705)

INK = (26, 26, 24)
CANVAS = (250, 250, 248)
SURFACE = (255, 255, 255)
MUTED = (107, 107, 104)
BORDER = (228, 228, 222)
BLACK = (9, 9, 11)
WHITE = (248, 248, 246)
RED = (229, 83, 61)
TEAL = (20, 184, 166)
VIOLET = (124, 58, 237)
CORAL = (249, 112, 102)
AMBER = (212, 134, 10)


@lru_cache(maxsize=64)
def font(size: int, weight: int = 400) -> ImageFont.FreeTypeFont:
    name = {400: "400", 500: "500", 700: "700", 900: "900"}[weight]
    ttf = FONT_DIR / f"satoshi-{name}.ttf"
    if ttf.exists():
        return ImageFont.truetype(str(ttf), size=size)
    return ImageFont.truetype(str(FONT_DIR / f"satoshi-{name}.woff2"), size=size)


def ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def ease_in_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def alpha_composite_at(base: Image.Image, overlay: Image.Image, xy: tuple[int, int]) -> None:
    base.alpha_composite(overlay, xy)


def text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[float, float],
    value: str,
    size: int,
    fill: tuple[int, int, int] | tuple[int, int, int, int],
    weight: int = 400,
    anchor: str | None = None,
) -> None:
    draw.text(xy, value, font=font(size, weight), fill=fill, anchor=anchor)


def text_width(draw: ImageDraw.ImageDraw, value: str, size: int, weight: int = 400) -> int:
    bbox = draw.textbbox((0, 0), value, font=font(size, weight))
    return bbox[2] - bbox[0]


def pill(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    label: str,
    fg: tuple[int, int, int] | tuple[int, int, int, int],
    bg: tuple[int, int, int] | None = None,
    outline: tuple[int, int, int] | tuple[int, int, int, int] | None = None,
    size: int = 18,
    pad_x: int = 16,
    pad_y: int = 8,
) -> tuple[int, int]:
    x, y = xy
    f = font(size, 700)
    bbox = draw.textbbox((0, 0), label, font=f)
    width = bbox[2] - bbox[0] + pad_x * 2
    height = bbox[3] - bbox[1] + pad_y * 2
    draw.rounded_rectangle(
        (x, y, x + width, y + height),
        radius=height // 2,
        fill=bg,
        outline=outline,
        width=2 if outline else 1,
    )
    draw.text((x + pad_x, y + pad_y - 2), label, font=f, fill=fg)
    return width, height


def rounded_image(image: Image.Image, size: tuple[int, int], radius: int) -> Image.Image:
    resized = image.resize(size, Image.Resampling.LANCZOS).convert("RGBA")
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((0, 0, size[0], size[1]), radius=radius, fill=255)
    resized.putalpha(mask)
    return resized


def fit_rounded_image(
    image: Image.Image,
    size: tuple[int, int],
    radius: int,
    zoom: float = 1.0,
) -> Image.Image:
    """Fit the full image inside a rounded dark frame without cropping it."""
    frame = Image.new("RGBA", size, (*BLACK, 255))
    scale = min((size[0] - 18) / image.width, (size[1] - 18) / image.height) * zoom
    resized_size = (int(image.width * scale), int(image.height * scale))
    resized = image.resize(resized_size, Image.Resampling.LANCZOS).convert("RGBA")
    x = (size[0] - resized.width) // 2
    y = (size[1] - resized.height) // 2
    frame.alpha_composite(resized, (x, y))
    mask = Image.new("L", size, 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.rounded_rectangle((0, 0, size[0], size[1]), radius=radius, fill=255)
    frame.putalpha(mask)
    return frame


def shadowed_card(
    base: Image.Image,
    card: Image.Image,
    xy: tuple[int, int],
    radius: int,
    blur: int = 22,
) -> None:
    shadow = Image.new("RGBA", card.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(shadow)
    draw.rounded_rectangle((0, 0, card.width, card.height), radius, fill=(0, 0, 0, 145))
    shadow = shadow.filter(ImageFilter.GaussianBlur(blur))
    alpha_composite_at(base, shadow, (xy[0] + 5, xy[1] + 12))
    alpha_composite_at(base, card, xy)


@lru_cache(maxsize=2)
def heatmap(path: str) -> Image.Image:
    image = Image.open(path).convert("RGB")
    cropped = image.crop(PUBLIC_CROP)
    cropped = ImageEnhance.Contrast(cropped).enhance(1.05)
    return ImageEnhance.Brightness(cropped).enhance(1.05)


def graph1() -> Image.Image:
    return heatmap(str(GRAPH1_HEATMAP))


def graph2() -> Image.Image:
    return heatmap(str(GRAPH2_HEATMAP))


def draw_label_chip(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    title: str,
    detail: str,
    color: tuple[int, int, int],
) -> None:
    x, y = xy
    draw.rounded_rectangle((x, y, x + 330, y + 54), radius=17, fill=(9, 9, 11, 225))
    draw.rounded_rectangle((x, y, x + 5, y + 54), radius=3, fill=(*color, 255))
    text(draw, (x + 18, y + 9), title, 18, (*WHITE, 255), 900)
    text(draw, (x + 18, y + 33), detail, 14, (178, 178, 172, 255), 500)


def scene_one(local_t: float) -> Image.Image:
    im = Image.new("RGBA", (W, H), (*BLACK, 255))
    draw = ImageDraw.Draw(im, "RGBA")
    for yy in range(34, H, 42):
        for xx in range(34, W, 42):
            draw.ellipse((xx, yy, xx + 2, yy + 2), fill=(255, 255, 255, 17))

    enter = ease_out(local_t / 0.7)
    yoff = int((1 - enter) * 30)
    text(draw, (70, 62 + yoff), "ELCARO × OPENSERV", 20, (*TEAL, int(255 * enter)), 900)
    text(draw, (70, 142 + yoff), "Two composed graphs.", 66, (*WHITE, int(255 * enter)), 900)
    enter2 = ease_out((local_t - 0.22) / 0.7)
    text(
        draw,
        (70, 222 + int((1 - enter2) * 30)),
        "Code where possible.",
        66,
        (*CORAL, int(255 * enter2)),
        900,
    )
    sub_enter = ease_out((local_t - 0.55) / 0.55)
    text(
        draw,
        (72, 350 + int((1 - sub_enter) * 18)),
        "Jev routes. Agents reason only on the branches that need judgment.",
        27,
        (190, 190, 184, int(255 * sub_enter)),
        500,
    )

    x = 70
    labels = [
        ("10 SCRIPTS ($0)", TEAL),
        ("2 JEV DECISIONS", VIOLET),
        ("5 AGENTS", CORAL),
        ("ED25519 RECEIPT", AMBER),
    ]
    for i, (label, color) in enumerate(labels):
        appear = ease_out((local_t - 0.85 - i * 0.1) / 0.4)
        if appear > 0:
            yy = 560 + int((1 - appear) * 15)
            width, _ = pill(
                draw,
                (x, yy),
                label,
                (*color, int(255 * appear)),
                None,
                (*color, int(190 * appear)),
                16,
                15,
                8,
            )
            x += width + 12
    return im


def scaled_card(card: Image.Image, scale: float) -> Image.Image:
    size = (int(card.width * scale), int(card.height * scale))
    return card.resize(size, Image.Resampling.LANCZOS)


def scene_two(local_t: float) -> Image.Image:
    im = Image.new("RGBA", (W, H), (*BLACK, 255))
    draw = ImageDraw.Draw(im, "RGBA")
    text(draw, (70, 54), "PUBLIC GRAPH CANVAS · NODE HEATMAP COST VIEW", 18, (*TEAL, 255), 900)
    text(draw, (70, 88), "The DAG is inspectable before it is executable.", 36, (*WHITE, 255), 900)

    zoom = lerp(1.0, 1.025, ease_in_out(local_t / SCENE_LENGTHS[1]))
    base_size = (560, 330)
    card1 = fit_rounded_image(graph1(), base_size, 24)
    card2 = fit_rounded_image(graph2(), base_size, 24)
    card1 = scaled_card(card1, zoom)
    card2 = scaled_card(card2, zoom)
    x1 = 62 - int((card1.width - base_size[0]) / 2)
    y1 = 178 - int((card1.height - base_size[1]) / 2)
    x2 = 658 - int((card2.width - base_size[0]) / 2)
    y2 = 214 - int((card2.height - base_size[1]) / 2)
    shadowed_card(im, card1, (x1, y1), 24, 18)
    shadowed_card(im, card2, (x2, y2), 24, 18)

    draw_label_chip(draw, (72, 132), "GRAPH 1 · DETECTION", "6 scripts · 1 Jev · 2 agents", TEAL)
    draw_label_chip(draw, (668, 168), "GRAPH 2 · AUTOPSY", "4 scripts · 1 Jev · 3 agents", VIOLET)

    arrow_alpha = int(220 * ease_out((local_t - 0.5) / 0.7))
    cx, cy = 640, 384
    draw.line((cx - 24, cy, cx + 24, cy), fill=(*VIOLET, arrow_alpha), width=5)
    draw.polygon(
        [(cx + 24, cy - 10), (cx + 42, cy), (cx + 24, cy + 10)],
        fill=(*VIOLET, arrow_alpha),
    )
    pill(
        draw,
        (492, 610),
        "flagged ≥ 0.3 → Graph 2",
        WHITE,
        (*VIOLET, 235),
        None,
        18,
        18,
        9,
    )
    return im


def cost_stat_card(
    number: str,
    label: str,
    detail: str,
    color: tuple[int, int, int],
    appear: float,
    number_size: int = 54,
) -> Image.Image:
    card = Image.new("RGBA", (350, 272), (0, 0, 0, 0))
    draw = ImageDraw.Draw(card, "RGBA")
    yy = int((1 - appear) * 28)
    draw.rounded_rectangle((0, yy, 350, yy + 272), radius=28, fill=(*SURFACE, int(255 * appear)))
    draw.rounded_rectangle(
        (0, yy, 350, yy + 272), radius=28, outline=(*color, int(190 * appear)), width=3
    )
    text(draw, (28, yy + 30), number, number_size, (*color, int(255 * appear)), 900)
    text(draw, (28, yy + 112), label, 22, (*INK, int(255 * appear)), 900)
    text(draw, (28, yy + 154), detail, 19, (*MUTED, int(255 * appear)), 500)
    return card


def scene_three(local_t: float) -> Image.Image:
    im = Image.new("RGBA", (W, H), (*CANVAS, 255))
    draw = ImageDraw.Draw(im, "RGBA")
    text(draw, (70, 58), "CONSOLE-VERIFIED COST SPLIT", 20, (*MUTED, 255), 900)
    text(draw, (70, 98), "Obvious paths stay in code.", 52, (*INK, 255), 900)
    text(
        draw,
        (70, 164),
        "The expensive reasoning branch is reserved for genuinely borderline content.",
        24,
        (*MUTED, 255),
        500,
    )

    specs = [
        ("0.027¢", "OBVIOUS ROUTE", "pure JS script · 2.3–2.9s", TEAL, 54),
        ("0.140¢", "BORDERLINE ROUTE", "Jev → Nano · 0.584→0.593", VIOLET, 54),
        ("0.065–0.189¢", "GRAPH 2 AUTOPSY", "prompt patch + containment", CORAL, 40),
    ]
    for i, (number, label, detail, color, number_size) in enumerate(specs):
        appear = ease_out((local_t - 0.35 - i * 0.2) / 0.55)
        card = cost_stat_card(number, label, detail, color, appear, number_size)
        alpha_composite_at(im, card, (70 + i * 395, 245))

    appear = ease_out((local_t - 1.3) / 0.6)
    text(
        draw,
        (70, 612 + int((1 - appear) * 14)),
        "~5× lower cost on obvious inputs · 5–8× cheaper than the Dec 1 all-agent prototype",
        25,
        (*MUTED, int(255 * appear)),
        500,
    )
    return im


def scene_four(local_t: float) -> Image.Image:
    im = Image.new("RGBA", (W, H), (*BLACK, 255))
    draw = ImageDraw.Draw(im, "RGBA")
    enter = ease_out(local_t / 0.6)
    text(draw, (70, 56), "LIVE GATEWAY PROOF", 20, (*TEAL, int(255 * enter)), 900)
    text(draw, (70, 96), "One deep scan executed both graphs.", 42, (*WHITE, int(255 * enter)), 900)

    yy = 176 + int((1 - enter) * 28)
    draw.rounded_rectangle((70, yy, 1210, yy + 386), radius=28, fill=(17, 17, 20, 255))
    draw.rounded_rectangle((70, yy, 1210, yy + 386), radius=28, outline=(70, 70, 76, 255), width=2)
    draw.ellipse((100, yy + 28, 116, yy + 44), fill=(*CORAL, 255))
    draw.ellipse((126, yy + 28, 142, yy + 44), fill=(*AMBER, 255))
    draw.ellipse((152, yy + 28, 168, yy + 44), fill=(*TEAL, 255))
    text(draw, (190, yy + 23), "receipted gateway response", 18, (160, 160, 154, 255), 700)

    lines = [
        ("x-elcaro-engine: graph_sharding", TEAL),
        (
            "x-elcaro-graphs: gr_4e40934357b18b3b,gr_2b79e8f0f207d123",
            VIOLET,
        ),
        ("x-elcaro-verdict: dangerous · quarantined", CORAL),
        ("POST /verify → valid: true (Ed25519)", AMBER),
    ]
    for i, (line, color) in enumerate(lines):
        appear = ease_out((local_t - 0.35 - i * 0.22) / 0.45)
        if appear <= 0:
            continue
        ly = yy + 82 + i * 64 + int((1 - appear) * 12)
        text(draw, (110, ly), "›", 26, (*color, int(255 * appear)), 900)
        text(draw, (142, ly), line, 24, (*WHITE, int(255 * appear)), 700)

    text(
        draw,
        (70, 632),
        "graph_autopsy stored on the incident · signing keys never enter either graph",
        23,
        (174, 174, 168, 255),
        500,
    )
    return im


def scene_five(local_t: float) -> Image.Image:
    im = Image.new("RGBA", (W, H), (*BLACK, 255))
    draw = ImageDraw.Draw(im, "RGBA")
    enter = ease_out(local_t / 0.65)
    yoff = int((1 - enter) * 24)
    text(draw, (70, 116 + yoff), "elcaro", 74, (*WHITE, int(255 * enter)), 900)
    text(
        draw,
        (70, 214 + yoff),
        "scan before the agent acts",
        50,
        (*WHITE, int(255 * enter)),
        900,
    )
    draw.rounded_rectangle((70, 326, 650, 331), radius=3, fill=(55, 55, 52, 255))
    progress = ease_in_out(min(1.0, local_t / 1.4))
    draw.rounded_rectangle((70, 326, 70 + int(580 * progress), 331), radius=3, fill=(*VIOLET, 255))
    text(draw, (70, 420), "elcaro.trustfall.xyz", 32, (*TEAL, 255), 700)
    text(draw, (70, 478), "@trustfallxyz", 28, (170, 170, 164, 255), 700)
    pill(draw, (968, 594), "2-GRAPH SHARDING", WHITE, (*VIOLET, 255), None, 20)
    return im


SCENES = [scene_one, scene_two, scene_three, scene_four, scene_five]


def scene_at(t: float) -> tuple[int, float]:
    cursor = 0.0
    for index, length in enumerate(SCENE_LENGTHS):
        if t < cursor + length:
            return index, t - cursor
        cursor += length
    return len(SCENE_LENGTHS) - 1, SCENE_LENGTHS[-1]


def render_frame(t: float) -> Image.Image:
    index, local = scene_at(t)
    frame = SCENES[index](local).convert("RGBA")
    if index > 0 and local < TRANSITION:
        previous = SCENES[index - 1](SCENE_LENGTHS[index - 1]).convert("RGBA")
        frame = Image.blend(previous, frame, ease_in_out(local / TRANSITION))
    return frame.convert("RGB")


def draw_metric_box(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    size: tuple[int, int],
    number: str,
    label: str,
    detail: str,
    color: tuple[int, int, int],
    dark: bool,
) -> None:
    x, y = xy
    w, h = size
    bg = BLACK if dark else SURFACE
    fg = WHITE if dark else INK
    sub = (178, 178, 172) if dark else MUTED
    draw.rounded_rectangle((x, y, x + w, y + h), radius=28, fill=(*bg, 255))
    draw.rounded_rectangle((x, y, x + w, y + h), radius=28, outline=(*color, 230), width=3)
    text(draw, (x + 28, y + 24), number, 54, (*color, 255), 900)
    text(draw, (x + 28, y + 94), label, 19, (*fg, 255), 900)
    text(draw, (x + 28, y + 126), detail, 16, (*sub, 255), 500)


def draw_static_card(path: Path) -> None:
    sw, sh = 1600, 900
    im = Image.new("RGBA", (sw, sh), (*CANVAS, 255))
    draw = ImageDraw.Draw(im, "RGBA")
    draw.rectangle((0, 0, sw // 3, 8), fill=(*VIOLET, 255))
    draw.rectangle((sw // 3, 0, 2 * sw // 3, 8), fill=(*CORAL, 255))
    draw.rectangle((2 * sw // 3, 0, sw, 8), fill=(*TEAL, 255))

    text(draw, (90, 54), "elcaro", 46, (*INK, 255), 900)
    pill(draw, (232, 61), "Trustfall agent security", MUTED, SURFACE, BORDER, 19)
    pill(draw, (1125, 61), "OPENSERV GRAPH SHARDING · 2 GRAPHS", WHITE, VIOLET, None, 18)

    text(draw, (90, 158), "Two graphs.", 68, (*INK, 255), 900)
    text(draw, (90, 235), "5× cheaper obvious scans.", 48, (*RED, 255), 900)
    text(
        draw,
        (94, 330),
        "Code for deterministic rules & obvious paths.\n"
        "Jev for routing. Agents only where\n"
        "judgment is needed.",
        28,
        (*MUTED, 255),
        500,
    )

    x = 90
    for label, color in [
        ("10 SCRIPTS · $0", TEAL),
        ("2 JEV DECISIONS", VIOLET),
        ("5 AGENTS", CORAL),
    ]:
        width, _ = pill(draw, (x, 505), label, color, SURFACE, color, 20)
        x += width + 14

    graph1_card = fit_rounded_image(graph1(), (740, 430), 32)
    shadowed_card(im, graph1_card, (735, 158), 32, 28)
    draw.rounded_rectangle((735, 158, 1475, 588), 32, outline=(255, 255, 255, 170), width=2)
    draw_label_chip(
        draw, (760, 178), "GRAPH 1 · DETECTION SHARD", "6 scripts · 1 Jev · 2 agents", TEAL
    )

    graph2_card = fit_rounded_image(graph2(), (520, 302), 28)
    shadowed_card(im, graph2_card, (950, 510), 28, 24)
    draw.rounded_rectangle((950, 510, 1470, 812), 28, outline=(255, 255, 255, 170), width=2)
    draw_label_chip(
        draw, (972, 528), "GRAPH 2 · AUTOPSY SHARD", "4 scripts · 1 Jev · 3 agents", VIOLET
    )

    pill(
        draw,
        (805, 588),
        "flagged ≥ 0.3 → Graph 2",
        WHITE,
        (*VIOLET, 245),
        None,
        18,
        17,
        8,
    )

    draw_metric_box(
        draw,
        (90, 622),
        (285, 164),
        "0.027¢",
        "OBVIOUS SCRIPT ROUTE",
        "pure JS · 0 reasoning tokens",
        TEAL,
        True,
    )
    draw_metric_box(
        draw,
        (398, 622),
        (300, 164),
        "0.140¢",
        "BORDERLINE + AUTOPSY",
        "Jev → Nano · Graph 2 patch",
        CORAL,
        False,
    )

    text(draw, (90, 835), "elcaro.trustfall.xyz", 25, (*INK, 255), 700)
    text(
        draw,
        (430, 835),
        "Ed25519 receipts verified outside both graphs",
        23,
        (*MUTED, 255),
        500,
    )
    text(draw, (1390, 835), "@trustfallxyz", 25, (*MUTED, 255), 700)
    im.convert("RGB").save(path, quality=94)


def save_scene_frames(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    cursor = 0.0
    for index, length in enumerate(SCENE_LENGTHS, start=1):
        mid = cursor + length / 2
        render_frame(mid).save(path / f"scene-{index}.png")
        cursor += length


def render_video(path: Path) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg is required to render the MP4")

    with tempfile.TemporaryDirectory(prefix="elcaro-graph-v2-social-") as tmp:
        tmpdir = Path(tmp)
        for index in range(FRAMES):
            render_frame(index / FPS).save(tmpdir / f"frame-{index:04d}.png")

        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-framerate",
                str(FPS),
                "-i",
                str(tmpdir / "frame-%04d.png"),
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                "-crf",
                "19",
                str(path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    static_path = OUT / "graph-sharding-v2-card.png"
    video_path = OUT / "graph-sharding-v2-motion.mp4"
    draw_static_card(static_path)
    save_scene_frames(FRAME_OUT)
    render_video(video_path)
    print(static_path)
    print(video_path)
    for index in range(1, len(SCENE_LENGTHS) + 1):
        print(FRAME_OUT / f"scene-{index}.png")


if __name__ == "__main__":
    main()
