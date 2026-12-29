"""Dynamic Live Palette Mode & Viral Reel Overlay Compositor for 3D Blender Crafts.

Composites transparent Blender 5.3 RGBA frames directly onto MangeshDataAI's live
`MOOD_PALETTES` gradient background — zero hardcoded Blender backgrounds! — plus:
  - Thin animated top progress bar
  - Top-left Step Progress Pill (e.g. `1/4 • PROMPT`, `2/4 • CODE`)
  - Top-right Hook / Series / Save Badge + `@MangeshDataAI` watermark
  - Subtle alive breathing zoom (1.0 -> 1.022) during hold frames (ZERO looping!)
  - Bottom safe-zone bold yellow-highlight Karaoke Captions
  - Optional Comment/Save CTA pill on the final beat
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .config import MOOD_PALETTES

_HEX_RE = re.compile(r"#([0-9a-fA-F]{6})")
_FONT_CACHE: dict[tuple[bool, int], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}


def _get_font(bold: bool, size: int):
    key = (bold, int(size))
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    font = None
    for path in candidates:
        if Path(path).exists():
            try:
                font = ImageFont.truetype(path, int(size))
                break
            except Exception:
                pass
    if font is None:
        font = ImageFont.load_default()
    _FONT_CACHE[key] = font
    return font


def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


@lru_cache(maxsize=24)
def build_palette_background(palette_key: str, width: int, height: int) -> Image.Image:
    """Render a smooth 165-deg gradient directly from MangeshDataAI MOOD_PALETTES."""
    pal = MOOD_PALETTES.get(palette_key) or MOOD_PALETTES.get("ocean_teal") or {}
    css = str(pal.get("bg") or "linear-gradient(165deg, #0D3344 0%, #146B78 52%, #24A982 100%)")
    hexes = _HEX_RE.findall(css)
    if len(hexes) >= 3:
        c1, c2, c3 = (_hex_to_rgb(h) for h in hexes[:3])
    elif len(hexes) == 2:
        c1, c3 = (_hex_to_rgb(h) for h in hexes[:2])
        c2 = tuple((a + b) // 2 for a, b in zip(c1, c3))
    else:
        c1, c2, c3 = (13, 51, 68), (20, 107, 120), (36, 169, 130)

    y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]
    x = np.linspace(0.0, 1.0, width, dtype=np.float32)[None, :]
    t = np.clip(0.92 * y + 0.22 * x - 0.05, 0.0, 1.0)
    mid = 0.52
    m1 = t <= mid
    f1 = np.where(m1, t / mid, 0.0)[..., None]
    f2 = np.where(~m1, (t - mid) / (1.0 - mid), 0.0)[..., None]
    a1, a2, a3 = (np.array(c, dtype=np.float32) for c in (c1, c2, c3))
    rgb = np.where(m1[..., None], a1 * (1.0 - f1) + a2 * f1, a2 * (1.0 - f2) + a3 * f2)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def _active_karaoke_chunk(beat: dict[str, Any], local_t: float, beat_dur: float) -> tuple[list[str], int]:
    """Return a clean 4-word window and active highlighted word index."""
    text = str(beat.get("spoken_text") or "").strip()
    words = [w for w in text.split() if w]
    if not words:
        return ([], -1)
    frac = max(0.0, min(0.999, local_t / max(beat_dur, 0.2)))
    active_global = int(frac * len(words))
    chunk_size = 4
    c_start = (active_global // chunk_size) * chunk_size
    chunk = words[c_start : c_start + chunk_size]
    return (chunk, active_global - c_start)


def composite_craft_frame(
    fg_rgba_path: Path,
    palette_key: str,
    width: int,
    height: int,
    beat: dict[str, Any],
    beat_idx: int,
    total_beats: int,
    local_t: float,
    global_progress: float,
    cta_text: str | None = None,
) -> Image.Image:
    """Composite one transparent 3D Blender frame over live Palette Mode + viral UI overlays."""
    s = width / 360.0  # Scale everything cleanly across 540p, 1080p, and 4K!
    bg = build_palette_background(palette_key, width, height)
    fg = Image.open(fg_rgba_path).convert("RGBA")
    if fg.size != (width, height):
        fg = fg.resize((width, height), Image.Resampling.LANCZOS)

    # Subtle alive breathing zoom (1.0 -> 1.022) after 4.5s reveal so hold NEVER feels frozen!
    if local_t > 4.2:
        zoom = 1.0 + 0.018 * (0.5 - 0.5 * np.cos(min(1.0, (local_t - 4.2) / 6.0) * np.pi))
        nw, nh = int(round(width * zoom)), int(round(height * zoom))
        fg_z = fg.resize((nw, nh), Image.Resampling.BILINEAR)
        ox, oy = (nw - width) // 2, (nh - height) // 2
        fg = fg_z.crop((ox, oy, ox + width, oy + height))

    panel = Image.alpha_composite(bg, fg)
    ov = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    f_pill = _get_font(True, max(12, int(round(12 * s))))
    f_hook = _get_font(True, max(12, int(round(12.5 * s))))
    f_wm   = _get_font(True, max(10, int(round(10.5 * s))))
    f_kar  = _get_font(True, max(16, int(round(18 * s))))
    f_cta  = _get_font(True, max(11, int(round(12 * s))))

    # 1. Top thin yellow progress bar
    px = int(16 * s)
    py = int(12 * s)
    bar_h = max(3, int(5 * s))
    bar_w = width - 2 * px
    d.rounded_rectangle((px, py, px + bar_w, py + bar_h), radius=bar_h, fill=(255, 255, 255, 58))
    fill_w = max(bar_h * 2, int(bar_w * max(0.02, min(1.0, global_progress))))
    d.rounded_rectangle((px, py, px + fill_w, py + bar_h), radius=bar_h, fill=(250, 204, 21, 255))

    # 2. Top-left Step Pill (e.g. `1/4 • PROMPT`)
    role_short = str(beat.get("role") or "STEP").upper()
    role_map = {"HOOK": "PROMPT", "DATA": "DATA", "CODE": "CODE", "CONCEPT": "LOGIC", "PROOF": "VERIFY", "TRAP_FIX": "TWIST", "OUTRO": "SAVE"}
    step_lbl = f"{beat_idx + 1}/{max(1, total_beats)} • {role_map.get(role_short, role_short[:6])}"
    bb = d.textbbox((0, 0), step_lbl, font=f_pill)
    sw = bb[2] - bb[0] + int(22 * s)
    sh = int(26 * s)
    sy = int(26 * s)
    d.rounded_rectangle((px, sy, px + sw, sy + sh), radius=sh // 2, fill=(14, 18, 30, 212), outline=(250, 204, 21, 195), width=max(1, int(s * 0.8)))
    d.text((px + int(11 * s), sy + int(5 * s)), step_lbl, fill=(250, 204, 21, 255), font=f_pill)

    # 3. Top-right Hook / Series / Save Badge
    if beat_idx == 0:
        b_lbl, b_col = "70% FAIL", (239, 68, 68, 238)
    elif beat_idx == total_beats - 1:
        b_lbl, b_col = "SAVE THIS", (16, 185, 129, 238)
    else:
        b_lbl, b_col = "LIVE 3D", (255, 255, 255, 48)
    bbb = d.textbbox((0, 0), b_lbl, font=f_hook)
    bw = bbb[2] - bbb[0] + int(24 * s)
    bx = width - px - bw
    d.rounded_rectangle((bx, sy, width - px, sy + sh), radius=sh // 2, fill=b_col)
    d.text((bx + int(12 * s), sy + int(5 * s)), b_lbl, fill=(255, 255, 255, 255), font=f_hook)

    # Subtle handle watermark under right badge
    wm = "@MangeshDataAI"
    wbb = d.textbbox((0, 0), wm, font=f_wm)
    d.text((width - px - (wbb[2] - wbb[0]), sy + sh + int(6 * s)), wm, fill=(255, 255, 255, 165), font=f_wm)

    # 4. Optional Comment / Save CTA on final beat
    if cta_text and beat_idx == total_beats - 1:
        cbb = d.textbbox((0, 0), cta_text, font=f_cta)
        cw = cbb[2] - cbb[0] + int(32 * s)
        ch = int(28 * s)
        cx = (width - cw) // 2
        cy = height - int(124 * s)
        d.rounded_rectangle((cx, cy, cx + cw, cy + ch), radius=ch // 2, fill=(14, 18, 28, 224), outline=(250, 204, 21, 225), width=max(1, int(s * 1.4)))
        d.text((cx + int(16 * s), cy + int(6 * s)), cta_text, fill=(250, 204, 21, 255), font=f_cta)

    # 5. Bold Bottom Safe-Zone Karaoke Captions
    beat_dur = max(0.5, float(beat.get("end", 4.5)) - float(beat.get("start", 0.0)))
    words, hi = _active_karaoke_chunk(beat, local_t, beat_dur)
    if words:
        ky = height - int(74 * s)
        d.rounded_rectangle((int(18 * s), height - int(84 * s), width - int(18 * s), height - int(36 * s)), radius=int(14 * s), fill=(8, 10, 18, 160))
        pad_x = int(7 * s)
        gap_w = int(8 * s)
        items = []
        total_w = 0
        for wi, wd in enumerate(words):
            wb = d.textbbox((0, 0), wd, font=f_kar)
            tw = wb[2] - wb[0]
            ww = tw + (pad_x * 2 if wi == hi else int(4 * s))
            items.append((wd, ww))
            total_w += ww + gap_w
        total_w -= gap_w
        wx = (width - total_w) // 2
        for wi, (wd, ww) in enumerate(items):
            if wi == hi:
                d.rounded_rectangle((wx, ky - int(3 * s), wx + ww, ky + int(27 * s)), radius=int(8 * s), fill=(250, 204, 21, 255))
                d.text((wx + pad_x, ky), wd, fill=(14, 16, 24, 255), font=f_kar)
            else:
                d.text((wx + int(3 * s), ky + int(1 * s)), wd, fill=(10, 12, 18, 220), font=f_kar)
                d.text((wx + int(2 * s), ky), wd, fill=(255, 255, 255, 255), font=f_kar)
            wx += ww + gap_w

    return Image.alpha_composite(panel, ov).convert("RGB")
