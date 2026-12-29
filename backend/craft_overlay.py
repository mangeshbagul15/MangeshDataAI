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


_PUNCT_ONLY_RE = re.compile(r"^[\s—–\-•·.,!?;:'\"()]+$")


def _is_spoken_token(tok: str) -> bool:
    return bool(tok) and not _PUNCT_ONLY_RE.match(tok)


def _active_karaoke_chunk(
    beat: dict[str, Any],
    local_t: float,
    beat_dur: float,
    all_words: list[dict[str, Any]] | None = None,
    global_t: float | None = None,
) -> tuple[list[str], int]:
    """Return a tight 4-word karaoke window synced to EXACT spoken timestamps (never lagging!)."""
    chunk_size = 4
    # Priority 1: Use exact TTS word timestamps with a tiny +0.08s anticipation so highlight hits ON the beat!
    if all_words and global_t is not None:
        b_start = float(beat.get("start", 0.0))
        b_end = float(beat.get("end", b_start + beat_dur))
        b_words = [
            w for w in all_words
            if _is_spoken_token(str(w.get("word") or "").strip())
            and float(w.get("end", 0.0)) > b_start - 0.02
            and float(w.get("start", 0.0)) < b_end + 0.02
        ]
        if b_words:
            probe_t = global_t + 0.08
            active_global = 0
            for wi, w in enumerate(b_words):
                ws = float(w.get("start", 0.0))
                we = float(w.get("end", ws + 0.05))
                if probe_t >= ws:
                    active_global = wi
                if ws <= probe_t <= we:
                    active_global = wi
                    break
            c_start = (active_global // chunk_size) * chunk_size
            chunk = [str(w.get("word") or "").strip() for w in b_words[c_start : c_start + chunk_size]]
            return (chunk, active_global - c_start)

    # Priority 2: Smart char-weighted fallback (strips em-dashes & excludes trailing breath pause!)
    text = str(beat.get("spoken_text") or "").strip()
    words = [w for w in text.split() if _is_spoken_token(w)]
    if not words:
        return ([], -1)
    weights = [max(2.0, float(len(re.sub(r"[^A-Za-z0-9]", "", w)))) for w in words]
    total_w = sum(weights)
    speech_dur = max(0.3, beat_dur * 0.92)
    target = max(0.0, min(speech_dur - 0.001, local_t + 0.06)) * (total_w / speech_dur)
    acc = 0.0
    active_global = len(words) - 1
    for wi, wt in enumerate(weights):
        acc += wt
        if target < acc:
            active_global = wi
            break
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
    fg_image: Image.Image | None = None,
    all_words: list[dict[str, Any]] | None = None,
    global_t: float | None = None,
) -> Image.Image:
    """Composite one transparent 3D Blender frame over live Palette Mode + viral UI overlays."""
    s = width / 360.0  # Scale everything cleanly across 540p, 1080p, and 4K!
    bg = build_palette_background(palette_key, width, height)
    fg = fg_image.copy() if fg_image is not None else Image.open(fg_rgba_path).convert("RGBA")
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

    f_wm   = _get_font(True, max(11, int(round(11.5 * s))))
    f_kar  = _get_font(True, max(16, int(round(18 * s))))
    f_cta  = _get_font(True, max(11, int(round(12 * s))))

    # Subtle `@MangeshDataAI` watermark only (progress bar & step/status pills removed per user request)
    px = int(18 * s)
    wm = "@MangeshDataAI"
    wbb = d.textbbox((0, 0), wm, font=f_wm)
    d.text((width - px - (wbb[2] - wbb[0]), int(20 * s)), wm, fill=(255, 255, 255, 175), font=f_wm)

    # 4. Optional Comment / Save CTA on final beat (positioned cleanly between footer pill & karaoke!)
    if cta_text and beat_idx == total_beats - 1:
        cbb = d.textbbox((0, 0), cta_text, font=f_cta)
        cw = cbb[2] - cbb[0] + int(28 * s)
        ch = int(24 * s)
        cx = (width - cw) // 2
        cy = height - int(112 * s)
        d.rounded_rectangle((cx, cy, cx + cw, cy + ch), radius=ch // 2, fill=(14, 18, 28, 232), outline=(250, 204, 21, 225), width=max(1, int(s * 1.3)))
        d.text((cx + int(14 * s), cy + int(4 * s)), cta_text, fill=(250, 204, 21, 255), font=f_cta)

    # 5. Bold Bottom Safe-Zone Karaoke Captions (synced to real TTS word timestamps!)
    beat_dur = max(0.5, float(beat.get("end", 4.5)) - float(beat.get("start", 0.0)))
    words, hi = _active_karaoke_chunk(beat, local_t, beat_dur, all_words=all_words, global_t=global_t)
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
