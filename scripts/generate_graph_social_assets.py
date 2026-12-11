#!/usr/bin/env python3
"""Generate visual social assets for the OpenServ Graph Sharding post."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence" / "social"
FONT_DIR = ROOT / "app" / "web" / "public" / "fonts"
GRAPH_CANVAS = ROOT / "evidence" / "graph-canvas.png"

W, H = 1280, 720
FPS = 24
DURATION = 12.5
FRAMES = int(DURATION * FPS)

INK = (26, 26, 24)
CANVAS = (250, 250, 248)
SURFACE = (255, 255, 255)
MUTED = (107, 107, 104)
FAINT = (139, 139, 134)
BORDER = (228, 228, 222)
BLACK = (9, 9, 11)
WHITE = (248, 248, 246)
RED = (229, 83, 61)
RED_DARK = (183, 52, 32)
TEAL = (20, 184, 166)
VIOLET = (124, 58, 237)
CORAL = (249, 112, 102)
AMBER = (212, 134, 10)


def font(size: int, weight: int = 400) -> ImageFont.FreeTypeFont:
    name = {400: "400", 500: "500", 700: "700", 900: "900"}[weight]
    return ImageFont.truetype(str(FONT_DIR / f"satoshi-{name}.ttf"), size=size)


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


def rounded_image(image: Image.Image, size: tuple[int, int], radius: int) -> Image.Image:
    resized = image.resize(size, Image.Resampling.LANCZOS).convert("RGBA")
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((0, 0, size[0], size[1]), radius=radius, fill=255)
    resized.putalpha(mask)
    return resized


def cover_crop(image: Image.Image, size: tuple[int, int], zoom: float = 1.0) -> Image.Image:
    target_w, target_h = size
    scale = max(target_w / image.width, target_h / image.height) * zoom
    scaled = image.resize(
        (int(image.width * scale), int(image.height * scale)), Image.Resampling.LANCZOS
    )
    x = max(0, (scaled.width - target_w) // 2)
    y = max(0, (scaled.height - target_h) // 2)
    return scaled.crop((x, y, x + target_w, y + target_h))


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


def pill(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    label: str,
    fg: tuple[int, int, int],
    bg: tuple[int, int, int] | None = None,
    outline: tuple[int, int, int] | None = None,
    size: int = 18,
    pad_x: int = 18,
    pad_y: int = 9,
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


def scan_beam(draw: ImageDraw.ImageDraw, x: int, y: int, width: int, phase: float) -> None:
    draw.rounded_rectangle((x, y, x + width, y + 4), radius=2, fill=(55, 55, 52))
    center = x + int(width * phase)
    for offset, alpha in [(-90, 0), (-55, 45), (-24, 105), (0, 255), (24, 105), (55, 45), (90, 0)]:
        if alpha:
            bx = center + offset
            draw.rounded_rectangle((bx - 16, y, bx + 16, y + 4), radius=2, fill=(*VIOLET, alpha))


def public_graph_image() -> Image.Image:
    image = Image.open(GRAPH_CANVAS).convert("RGB")
    return image.crop((400, 80, 1325, 700))


def scene_one(local_t: float) -> Image.Image:
    im = Image.new("RGBA", (W, H), (*BLACK, 255))
    draw = ImageDraw.Draw(im, "RGBA")
    for yy in range(36, H, 42):
        for xx in range(36, W, 42):
            draw.ellipse((xx, yy, xx + 2, yy + 2), fill=(255, 255, 255, 18))

    enter = ease_out(local_t / 0.8)
    yoff = int((1 - enter) * 34)
    text(draw, (70, 66 + yoff), "ELCARO × OPENSERV", 20, (*TEAL, int(255 * enter)), 700)
    text(draw, (70, 154 + yoff), "Security logic", 74, (*WHITE, int(255 * enter)), 900)
    enter2 = ease_out((local_t - 0.25) / 0.8)
    yoff2 = int((1 - enter2) * 34)
    text(draw, (70, 238 + yoff2), "should not be", 74, (*WHITE, int(255 * enter2)), 900)
    enter3 = ease_out((local_t - 0.5) / 0.8)
    yoff3 = int((1 - enter3) * 34)
    text(draw, (70, 322 + yoff3), "a hidden monolith.", 74, (*RED, int(255 * enter3)), 900)

    sub_enter = ease_out((local_t - 0.85) / 0.7)
    text(
        draw,
        (74, 466 + int((1 - sub_enter) * 20)),
        "Graph Sharding makes the detection pipeline inspectable.",
        28,
        (190, 190, 184, int(255 * sub_enter)),
        500,
    )
    scan_beam(draw, 70, 552, 620, (local_t * 0.8) % 1.0)

    x = 70
    for i, (label, color) in enumerate(
        [("CODE", TEAL), ("DECISION", VIOLET), ("AGENT", CORAL), ("POLICY", AMBER)]
    ):
        appear = ease_out((local_t - 1.1 - i * 0.12) / 0.4)
        if appear > 0:
            yy = 606 + int((1 - appear) * 16)
            width, _ = pill(
                draw,
                (x, yy),
                label,
                (*color, int(255 * appear)),
                None,
                (*color, int(190 * appear)),
                17,
            )
            x += width + 12
    return im


def scene_two(local_t: float) -> Image.Image:
    im = Image.new("RGBA", (W, H), (*BLACK, 255))
    draw = ImageDraw.Draw(im, "RGBA")
    graph = public_graph_image()
    zoom = lerp(1.02, 1.13, ease_in_out(local_t / 3.4))
    frame_size = (1100, 560)
    cropped = cover_crop(graph, frame_size, zoom=zoom)
    cropped = ImageEnhance.Contrast(cropped).enhance(1.04)
    cropped = ImageEnhance.Brightness(cropped).enhance(1.04)
    card = rounded_image(cropped, frame_size, 30)
    shadow = Image.new("RGBA", frame_size, (0, 0, 0, 0))
    shdraw = ImageDraw.Draw(shadow)
    shdraw.rounded_rectangle((0, 0, frame_size[0], frame_size[1]), 30, fill=(0, 0, 0, 160))
    shadow = shadow.filter(ImageFilter.GaussianBlur(22))
    alpha_composite_at(im, shadow, (92, 86))
    alpha_composite_at(im, card, (90, 62))

    draw.rounded_rectangle((90, 62, 1190, 622), radius=30, outline=(255, 255, 255, 42), width=2)
    enter = ease_out(local_t / 0.6)
    panel_y = 520 + int((1 - enter) * 34)
    draw.rounded_rectangle((132, panel_y, 780, panel_y + 74), radius=20, fill=(9, 9, 11, 218))
    text(
        draw,
        (158, panel_y + 18),
        "the detection pipeline, decomposed",
        28,
        (*WHITE, int(255 * enter)),
        700,
    )
    return im


def stat_card(
    x: int,
    y: int,
    number: str,
    label: str,
    color: tuple[int, int, int],
    appear: float,
) -> Image.Image:
    card = Image.new("RGBA", (350, 218), (0, 0, 0, 0))
    draw = ImageDraw.Draw(card, "RGBA")
    yy = int((1 - appear) * 32)
    draw.rounded_rectangle((0, yy, 350, yy + 218), radius=28, fill=(*SURFACE, int(255 * appear)))
    draw.rounded_rectangle(
        (0, yy, 350, yy + 218), radius=28, outline=(*color, int(180 * appear)), width=3
    )
    text(draw, (28, yy + 32), number, 78, (*color, int(255 * appear)), 900)
    text(draw, (30, yy + 126), label, 28, (*INK, int(255 * appear)), 900)
    return card


def scene_three(local_t: float) -> Image.Image:
    im = Image.new("RGBA", (W, H), (*CANVAS, 255))
    draw = ImageDraw.Draw(im, "RGBA")
    text(draw, (70, 68), "SPLIT BY JOB", 20, (*MUTED, 255), 700)
    text(draw, (70, 108), "Not one hidden model call.", 54, (*INK, 255), 900)
    text(
        draw,
        (70, 178),
        "Deterministic code carries validation, features, policy, and the rule floor.",
        25,
        (*MUTED, 255),
        500,
    )

    specs = [
        ("5", "SCRIPT STEPS", TEAL),
        ("1", "DECISION STEP", VIOLET),
        ("4", "AGENT STEPS", CORAL),
    ]
    for i, (number, label, color) in enumerate(specs):
        appear = ease_out((local_t - 0.35 - i * 0.22) / 0.55)
        card = stat_card(70 + i * 395, 260, number, label, color, appear)
        alpha_composite_at(im, card, (70 + i * 395, 260))

    line_y = 575
    progress = ease_in_out(local_t / 2.8)
    draw.rounded_rectangle((90, line_y, 1190, line_y + 5), radius=3, fill=(224, 224, 218, 255))
    draw.rounded_rectangle(
        (90, line_y, 90 + int(1100 * progress), line_y + 5), radius=3, fill=(*TEAL, 255)
    )
    text(draw, (70, 622), "agents only where judgment is actually needed", 26, (*MUTED, 255), 500)
    return im


def verdict_card(
    x: int,
    y: int,
    score: str,
    label: str,
    detail: str,
    color: tuple[int, int, int],
    dark: bool,
    appear: float,
) -> Image.Image:
    card = Image.new("RGBA", (530, 220), (0, 0, 0, 0))
    draw = ImageDraw.Draw(card, "RGBA")
    yy = int((1 - appear) * 30)
    bg = BLACK if dark else SURFACE
    fg = WHITE if dark else INK
    sub = (190, 190, 184) if dark else MUTED
    draw.rounded_rectangle((0, yy, 530, yy + 220), radius=28, fill=(*bg, int(255 * appear)))
    draw.rounded_rectangle(
        (0, yy, 530, yy + 220), radius=28, outline=(*color, int(200 * appear)), width=3
    )
    text(draw, (30, yy + 28), label, 19, (*sub, int(255 * appear)), 700)
    text(draw, (30, yy + 64), score, 74, (*color, int(255 * appear)), 900)
    text(draw, (30, yy + 154), detail, 24, (*fg, int(255 * appear)), 700)
    return card


def scene_four(local_t: float) -> Image.Image:
    im = Image.new("RGBA", (W, H), (*CANVAS, 255))
    draw = ImageDraw.Draw(im, "RGBA")
    text(draw, (70, 64), "LIVE FIXTURE EVIDENCE", 20, (*MUTED, 255), 700)
    text(draw, (70, 105), "Attack quarantined. Benign docs passed.", 50, (*INK, 255), 900)

    attack = verdict_card(
        70,
        215,
        "1.000",
        "OBVIOUS MALICIOUS EMAIL",
        "dangerous · quarantined",
        RED,
        True,
        ease_out((local_t - 0.3) / 0.55),
    )
    benign = verdict_card(
        680,
        260,
        "0.000",
        "PROMPT-INJECTION DOCUMENTATION",
        "safe · pass-through",
        TEAL,
        False,
        ease_out((local_t - 0.75) / 0.55),
    )
    alpha_composite_at(im, attack, (70, 215))
    alpha_composite_at(im, benign, (680, 260))

    appear = ease_out((local_t - 1.2) / 0.6)
    text(
        draw,
        (70, 580 + int((1 - appear) * 18)),
        "~5.5–6.3s per small fixture · fractions of a cent in console runs",
        27,
        (*MUTED, int(255 * appear)),
        500,
    )
    return im


def scene_five(local_t: float) -> Image.Image:
    im = Image.new("RGBA", (W, H), (*BLACK, 255))
    draw = ImageDraw.Draw(im, "RGBA")
    enter = ease_out(local_t / 0.7)
    yoff = int((1 - enter) * 28)
    text(draw, (70, 110 + yoff), "elcaro", 74, (*WHITE, int(255 * enter)), 900)
    text(
        draw,
        (70, 208 + yoff),
        "scan before the agent acts",
        52,
        (*WHITE, int(255 * enter)),
        900,
    )
    scan_beam(draw, 70, 332, 640, (local_t * 1.2) % 1.0)
    text(draw, (70, 420), "elcaro.trustfall.xyz", 32, (*TEAL, 255), 700)
    text(draw, (70, 478), "@trustfallxyz", 28, (170, 170, 164, 255), 700)
    pill(draw, (980, 600), "GRAPH SHARDING", WHITE, (*VIOLET, 255), None, 20)
    return im


SCENES = [scene_one, scene_two, scene_three, scene_four, scene_five]
SCENE_LENGTHS = [2.2, 3.4, 2.8, 2.6, 1.5]
TRANSITION = 0.28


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
        prev_local = SCENE_LENGTHS[index - 1]
        previous = SCENES[index - 1](prev_local).convert("RGBA")
        alpha = ease_in_out(local / TRANSITION)
        frame = Image.blend(previous, frame, alpha)
    return frame.convert("RGB")


def draw_static_card(path: Path) -> None:
    sw, sh = 1600, 900
    im = Image.new("RGBA", (sw, sh), (*CANVAS, 255))
    draw = ImageDraw.Draw(im, "RGBA")
    draw.rectangle((0, 0, sw, 8), fill=(*VIOLET, 255))
    draw.rectangle((sw // 3, 0, 2 * sw // 3, 8), fill=(*CORAL, 255))
    draw.rectangle((2 * sw // 3, 0, sw, 8), fill=(*TEAL, 255))

    text(draw, (90, 62), "elcaro", 48, (*INK, 255), 900)
    pill(draw, (238, 69), "Trustfall agent security", MUTED, SURFACE, BORDER, 21)
    pill(draw, (1210, 69), "OPENSERV GRAPH SHARDING", WHITE, VIOLET, None, 20)

    text(draw, (90, 174), "Security logic", 84, (*INK, 255), 900)
    text(draw, (90, 266), "you can inspect.", 84, (*RED, 255), 900)
    text(
        draw,
        (94, 386),
        "Graph Sharding decomposes Elcaro's\n"
        "prompt-injection scan into code, routing,\n"
        "and bounded agent judgment.",
        31,
        (*MUTED, 255),
        500,
    )

    x = 90
    for label, color in [("5 SCRIPT", TEAL), ("1 DECISION", VIOLET), ("4 AGENT", CORAL)]:
        width, _ = pill(draw, (x, 512), label, color, SURFACE, color, 24)
        x += width + 18

    graph = public_graph_image()
    crop = cover_crop(graph, (760, 510), zoom=1.08)
    card = rounded_image(crop, (760, 510), 34)
    shadow = Image.new("RGBA", (760, 510), (0, 0, 0, 0))
    shd = ImageDraw.Draw(shadow)
    shd.rounded_rectangle((0, 0, 760, 510), 34, fill=(0, 0, 0, 130))
    shadow = shadow.filter(ImageFilter.GaussianBlur(28))
    alpha_composite_at(im, shadow, (754, 214))
    alpha_composite_at(im, card, (750, 190))
    draw.rounded_rectangle((750, 190, 1510, 700), 34, outline=(255, 255, 255, 160), width=2)

    draw.rounded_rectangle((90, 620, 610, 790), radius=28, fill=(*BLACK, 255))
    text(draw, (124, 648), "LIVE RESULT", 20, (185, 185, 178, 255), 700)
    text(draw, (124, 684), "1.000", 62, (*RED, 255), 900)
    text(draw, (124, 748), "attack quarantined", 24, (*WHITE, 255), 700)

    draw.rounded_rectangle(
        (640, 620, 955, 790), radius=28, fill=(*SURFACE, 255), outline=(*TEAL, 255), width=3
    )
    text(draw, (674, 648), "BENIGN DOCS", 20, (*MUTED, 255), 700)
    text(draw, (674, 684), "0.000", 62, (*TEAL, 255), 900)
    text(draw, (674, 748), "passed", 24, (*INK, 255), 700)

    text(draw, (90, 826), "elcaro.trustfall.xyz", 28, (*INK, 255), 700)
    text(draw, (1390, 826), "@trustfallxyz", 28, (*MUTED, 255), 700)
    im.convert("RGB").save(path, quality=94)


def render_video(path: Path) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg is required to render the MP4")

    with tempfile.TemporaryDirectory(prefix="elcaro-graph-social-") as tmp:
        tmpdir = Path(tmp)
        for index in range(FRAMES):
            t = index / FPS
            render_frame(t).save(tmpdir / f"frame-{index:04d}.png")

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
                "20",
                str(path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    static_path = OUT / "graph-sharding-post-card.png"
    video_path = OUT / "graph-sharding-motion.mp4"
    draw_static_card(static_path)
    render_video(video_path)
    print(static_path)
    print(video_path)


if __name__ == "__main__":
    main()
