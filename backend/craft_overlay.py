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
def _base_palette_arrays(palette_key: str, width: int, height: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Precompute base gradient + accent colors + coordinate grids for ultra-fast animated frames."""
    pal = MOOD_PALETTES.get(palette_key) or MOOD_PALETTES.get("oled_obsidian") or {}
    css = str(pal.get("bg") or "linear-gradient(165deg, #06080A 0%, #0D0F14 52%, #13161F 100%)")
    hexes = _HEX_RE.findall(css)
    if len(hexes) >= 3:
        c1, c2, c3 = (_hex_to_rgb(h) for h in hexes[:3])
    elif len(hexes) == 2:
        c1, c3 = (_hex_to_rgb(h) for h in hexes[:2])
        c2 = tuple((a + b) // 2 for a, b in zip(c1, c3))
    else:
        c1, c2, c3 = (6, 8, 10), (13, 15, 20), (19, 22, 31)

    # Extract vibrant accent colors from palette tokens (fallback to cyan/violet glow!)
    acc1 = _hex_to_rgb(str(pal.get("accent") or pal.get("primary") or "#22D3EE")) if str(pal.get("accent") or pal.get("primary") or "").startswith("#") else (34, 211, 238)
    acc2 = _hex_to_rgb(str(pal.get("accent2") or pal.get("secondary") or "#8B5CF6")) if str(pal.get("accent2") or pal.get("secondary") or "").startswith("#") else (139, 92, 246)

    y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]
    x = np.linspace(0.0, 1.0, width, dtype=np.float32)[None, :]
    t = np.clip(0.92 * y + 0.22 * x - 0.05, 0.0, 1.0)
    mid = 0.52
    m1 = t <= mid
    f1 = np.where(m1, t / mid, 0.0)[..., None]
    f2 = np.where(~m1, (t - mid) / (1.0 - mid), 0.0)[..., None]
    a1, a2, a3 = (np.array(c, dtype=np.float32) for c in (c1, c2, c3))
    base = np.where(m1[..., None], a1 * (1.0 - f1) + a2 * f1, a2 * (1.0 - f2) + a3 * f2)

    # Subtle architectural dot grid so dark backgrounds feel like a tactile tech studio!
    step = max(18, int(round(width / 22.0)))
    gy = (np.arange(height) % step) == (step // 2)
    gx = (np.arange(width) % step) == (step // 2)
    grid = (gy[:, None] & gx[None, :]).astype(np.float32)[..., None]
    base = base + grid * 22.0

    # Soft center spotlight lift behind main clay content so subjects POP on dark!
    spot = np.exp(-(((x - 0.50) ** 2) / 0.16 + ((y - 0.46) ** 2) / 0.18))[..., None]
    base = base + spot * np.array(acc1, dtype=np.float32) * 0.16
    return (
        np.clip(base, 0, 255).astype(np.float32),
        x,
        y,
        np.array(acc1, dtype=np.float32),
        np.array(acc2, dtype=np.float32),
        np.array((56.0, 189.0, 248.0), dtype=np.float32),
    )


def build_palette_background(
    palette_key: str,
    width: int,
    height: int,
    anim_t: float = 0.0,
    backdrop_style: str = "dot_beam",
) -> Image.Image:
    """Render a clean monochrome animated MangeshDataAI MOOD_PALETTES backdrop (no waves!):
    supports: dot_beam (default), haze, grid, spotlight, pure.
    """
    base, x, y, acc1, acc2, _wave_col = _base_palette_arrays(palette_key, width, height)
    rgb = base.copy()
    st_key = (backdrop_style or "dot_beam").lower().strip()

    if st_key == "dot_beam":
        # Breathing dot matrix (subtle center glow) + sleek diagonal silver light beam sweep!
        step = max(16, int(round(width / 20.0)))
        gy = (np.arange(height) % step) == (step // 2)
        gx = (np.arange(width) % step) == (step // 2)
        dots = (gy[:, None] & gx[None, :]).astype(np.float32)
        pulse = 0.72 + 0.28 * np.sin(anim_t * 1.1)
        fade = np.exp(-(((x - 0.50) ** 2) / 0.22 + ((y - 0.48) ** 2) / 0.26))
        rgb += (dots * fade * pulse)[..., None] * np.array([78.0, 84.0, 98.0], dtype=np.float32)
        sweep = 0.44 + 0.24 * np.sin(anim_t * 0.48)
        diag = (x * 0.78 + y * 0.42) - sweep
        beam = np.exp(-(diag ** 2) / 0.032)
        rgb += beam[..., None] * np.array([34.0, 38.0, 48.0], dtype=np.float32)
    elif st_key == "haze":
        h1x = 0.26 + 0.14 * np.sin(anim_t * 0.36)
        h2x = 0.74 + 0.14 * np.cos(anim_t * 0.32 + 1.1)
        h1 = np.exp(-(((x - h1x) ** 2) / 0.16 + ((y - 0.78) ** 2) / 0.08))
        h2 = np.exp(-(((x - h2x) ** 2) / 0.18 + ((y - 0.62) ** 2) / 0.10))
        h3 = np.exp(-(((x - 0.50) ** 2) / 0.24 + ((y - 0.28) ** 2) / 0.12))
        rgb += h1[..., None] * np.array([34.0, 38.0, 48.0], dtype=np.float32)
        rgb += h2[..., None] * np.array([28.0, 32.0, 42.0], dtype=np.float32)
        rgb += h3[..., None] * np.array([18.0, 20.0, 28.0], dtype=np.float32)
    elif st_key == "grid":
        step = max(28, int(round(width / 10.0)))
        shift = int(round(anim_t * 6.0)) % step
        g_line = ((((np.arange(height)[:, None] + shift) % step) == 0) | ((np.arange(width)[None, :] % step) == 0)).astype(np.float32)
        fade = np.exp(-(((x - 0.50) ** 2) / 0.24 + ((y - 0.48) ** 2) / 0.28))
        pulse = 0.78 + 0.22 * np.sin(anim_t * 0.95)
        rgb += (g_line * fade * pulse)[..., None] * np.array([42.0, 48.0, 62.0], dtype=np.float32)
        rgb += fade[..., None] * np.array([14.0, 16.0, 22.0], dtype=np.float32)
    elif st_key == "spotlight":
        cx = 0.50 + 0.10 * np.sin(anim_t * 0.42)
        cone_w = 0.14 + 0.34 * y
        cone = np.exp(-(((x - cx) ** 2) / (cone_w ** 2))) * (1.0 - 0.24 * y)
        rgb += cone[..., None] * np.array([44.0, 48.0, 58.0], dtype=np.float32)

    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


_PUNCT_ONLY_RE = re.compile(r"^[\s—–\-•·.,!?;:'\"()]+$")


def _is_spoken_token(tok: str) -> bool:
    return bool(tok) and not _PUNCT_ONLY_RE.match(tok)


def compute_auto_karaoke_lead(speed: float = 1.0, has_word_timings: bool = False) -> float:
    """Compute optimal karaoke lead (seconds) from TTS provider timing availability and voice speed."""
    if has_word_timings:
        return 0.08
    spd = float(speed or 1.0)
    if spd <= 0.90:
        return 0.08
    if spd <= 1.05:
        return 0.12
    if spd <= 1.15:
        return 0.16
    return 0.20


def _active_karaoke_chunk(
    beat: dict[str, Any],
    local_t: float,
    beat_dur: float,
    all_words: list[dict[str, Any]] | None = None,
    global_t: float | None = None,
) -> tuple[list[str], int]:
    """Return a tight 4-word karaoke window synced to EXACT spoken timestamps (zero lag / drift!)."""
    chunk_size = 4
    _mode = str(beat.get("karaoke_lead_mode") or "auto").lower()
    _spd = float(beat.get("voice_speed", 1.0) or 1.0)
    # Priority 1: Use exact TTS word timestamps with Auto (+0.08s) or Manual lead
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
            if _mode == "manual":
                try:
                    lead_s = float(beat.get("karaoke_offset", 0.08))
                except Exception:
                    lead_s = 0.08
            else:
                lead_s = compute_auto_karaoke_lead(_spd, has_word_timings=True)
            probe_t = global_t + lead_s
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

    # Priority 2: Smart phonetic + punctuation-weighted fallback (no lag on non-Edge TTS!)
    text = str(beat.get("spoken_text") or "").strip()
    words = [w for w in text.split() if _is_spoken_token(w)]
    if not words:
        return ([], -1)
    weights: list[float] = []
    for w in words:
        core = re.sub(r"[^A-Za-z0-9]", "", w)
        base = max(2.0, float(len(core)))
        # Acronyms & digits take longer to pronounce in Hindi/Hinglish TTS
        if core.isdigit():
            base = max(base, 2.2 * len(core))
        elif core.isupper() and 2 <= len(core) <= 5:
            base = max(base, 2.1 * len(core))
        # Natural punctuation micro-pauses
        if any(p in w for p in (".", "!", "?", "—")):
            base += 2.4
        elif any(p in w for p in (",", ";", ":")):
            base += 1.6
        weights.append(base)
    total_w = sum(weights)
    if _mode == "manual":
        try:
            lead_fb = float(beat.get("karaoke_offset", 0.12))
        except Exception:
            lead_fb = 0.12
    else:
        lead_fb = compute_auto_karaoke_lead(_spd, has_word_timings=False)
    speech_dur = max(0.3, beat_dur * 0.88)
    target = max(0.0, min(speech_dur - 0.001, local_t + lead_fb)) * (total_w / speech_dur)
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


def _draw_clay_watermark(d: ImageDraw.ImageDraw, width: int, s: float, y_pad: int = 10, x_pad: int = 12) -> None:
    """Draw a tactile glossy 3D Clay `@MangeshDataAI` watermark pill with coral play dot & specular rim."""
    wm = "@MangeshDataAI"
    f_wm = _get_font(True, max(10, int(round(9.8 * s))))
    wbb = d.textbbox((0, 0), wm, font=f_wm)
    tw = wbb[2] - wbb[0]
    th = wbb[3] - wbb[1]
    dot_r = max(3, int(round(3.6 * s)))
    dot_gap = int(round(5.0 * s))
    pad_x = int(round(9.0 * s))
    pad_y = int(round(4.5 * s))

    pill_w = pad_x * 2 + dot_r * 2 + dot_gap + tw
    pill_h = max(th + pad_y * 2, int(round(19 * s)))
    rad = pill_h // 2

    rx2 = width - int(round(x_pad * s))
    rx1 = rx2 - pill_w
    ry1 = int(round(y_pad * s))
    ry2 = ry1 + pill_h

    # Soft 3D clay drop shadow
    sh_off = max(2, int(round(2.4 * s)))
    d.rounded_rectangle((rx1, ry1 + sh_off, rx2, ry2 + sh_off), radius=rad, fill=(4, 6, 14, 150))
    # Main puffy 3D dark-clay pill body
    d.rounded_rectangle(
        (rx1, ry1, rx2, ry2),
        radius=rad,
        fill=(32, 36, 58, 238),
        outline=(176, 190, 255, 135),
        width=max(1, int(round(0.95 * s))),
    )
    # Top inner specular gloss arc/line
    gloss_m = max(4, rad // 2 + 2)
    d.line(
        [(rx1 + gloss_m, ry1 + max(1, int(round(1.6 * s)))), (rx2 - gloss_m, ry1 + max(1, int(round(1.6 * s))))],
        fill=(255, 255, 255, 118),
        width=max(1, int(round(1.0 * s))),
    )
    # Bottom inner depth shade line
    d.line(
        [(rx1 + gloss_m, ry2 - max(1, int(round(1.8 * s)))), (rx2 - gloss_m, ry2 - max(1, int(round(1.8 * s))))],
        fill=(10, 12, 24, 140),
        width=max(1, int(round(1.1 * s))),
    )
    # Tiny glossy coral clay status dot (matches MangeshDataAI Studio logo!)
    dcx = rx1 + pad_x + dot_r
    dcy = (ry1 + ry2) // 2
    d.ellipse((dcx - dot_r, dcy - dot_r, dcx + dot_r, dcy + dot_r), fill=(255, 118, 86, 255))
    hr = max(1, dot_r // 2)
    d.ellipse((dcx - hr, dcy - dot_r + 1, dcx + hr - 1, dcy), fill=(255, 224, 210, 210))
    # Crisp white bold handle text
    tx = dcx + dot_r + dot_gap
    ty = ry1 + (pill_h - th) // 2 - int(round(1.0 * s))
    d.text((tx, ty), wm, fill=(248, 247, 255, 255), font=f_wm)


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
    backdrop_style: str = "dot_beam",
) -> Image.Image:
    """Composite one transparent 3D Blender frame over live Palette Mode + viral UI overlays."""
    s = width / 360.0  # Scale everything cleanly across 540p, 1080p, and 4K!
    bg = build_palette_background(
        palette_key,
        width,
        height,
        anim_t=float(global_t if global_t is not None else local_t),
        backdrop_style=backdrop_style,
    )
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

    # Tactile 3D Clay `@MangeshDataAI` watermark pill
    _draw_clay_watermark(d, width, s, y_pad=18, x_pad=16)

    # 4. Optional Comment / Save CTA on final beat (positioned cleanly above safe-zone karaoke!)
    if cta_text and beat_idx == total_beats - 1:
        cbb = d.textbbox((0, 0), cta_text, font=f_cta)
        cw = cbb[2] - cbb[0] + int(28 * s)
        ch = int(24 * s)
        cx = (width - cw) // 2
        cy = height - int(204 * s)
        d.rounded_rectangle((cx, cy, cx + cw, cy + ch), radius=ch // 2, fill=(14, 18, 28, 232), outline=(250, 204, 21, 225), width=max(1, int(s * 1.3)))
        d.text((cx + int(14 * s), cy + int(4 * s)), cta_text, fill=(250, 204, 21, 255), font=f_cta)

    # 5. Bold Reels/Shorts Safe-Zone Karaoke Captions (~20%–27% above bottom — clears Channel Name & Caption!)
    beat_dur = max(0.5, float(beat.get("end", 4.5)) - float(beat.get("start", 0.0)))
    words, hi = _active_karaoke_chunk(beat, local_t, beat_dur, all_words=all_words, global_t=global_t)
    if words:
        ky = height - int(162 * s)
        d.rounded_rectangle((int(26 * s), height - int(172 * s), width - int(26 * s), height - int(124 * s)), radius=int(14 * s), fill=(8, 10, 18, 196))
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


def overlay_opaque_frame(
    frame_rgb: Image.Image,
    width: int,
    height: int,
    beat: dict[str, Any],
    beat_idx: int,
    total_beats: int,
    local_t: float,
    all_words: list[dict[str, Any]] | None = None,
    global_t: float | None = None,
    strip_gemini_star: bool = True,
    camera_push_in: bool = True,
) -> Image.Image:
    """Apply live Top-Right @MangeshDataAI watermark, synced yellow Karaoke,
    subtle cinematic camera push-in, and bottom-right Gemini star crop to opaque .mp4 clips.
    """
    s = width / 360.0
    img = frame_rgb.convert("RGB")
    if img.size != (width, height):
        img = img.resize((width, height), Image.Resampling.LANCZOS)

    beat_dur = max(0.5, float(beat.get("end", 4.5)) - float(beat.get("start", 0.0)))
    prog = max(0.0, min(1.0, local_t / beat_dur))

    # Smooth eased camera push-in + strong top-left crop (1.12x) to cleanly eliminate 100% of bottom-right Gemini star!
    if camera_push_in or strip_gemini_star:
        base_zoom = 1.12 if strip_gemini_star else 1.00
        dyn_zoom = (0.04 * (0.5 - 0.5 * np.cos(prog * np.pi))) if camera_push_in else 0.0
        zoom = base_zoom + dyn_zoom
        nw, nh = int(round(width * zoom)), int(round(height * zoom))
        # BILINEAR is ~3x faster than BICUBIC on CPU and visually identical for smooth motion push-in
        img_z = img.resize((nw, nh), Image.Resampling.BILINEAR)
        if strip_gemini_star:
            # Anchor top-left so bottom-right Gemini sparkle star (at ~7–10% inset) is 100% cropped out!
            ox = int(round((nw - width) * 0.04))
            oy = int(round((nh - height) * 0.01))
        else:
            ox = (nw - width) // 2
            oy = (nh - height) // 2
        img = img_z.crop((ox, oy, ox + width, oy + height))

    # Draw semi-transparent overlays directly in RGBA mode on the RGB image (no extra full-frame alloc/composite!)
    d = ImageDraw.Draw(img, "RGBA")

    f_kar = _get_font(True, max(14, int(round(15.5 * s))))

    # Top-Right tactile 3D Clay `@MangeshDataAI` watermark pill
    _draw_clay_watermark(d, width, s, y_pad=10, x_pad=12)

    # Reels/Shorts Safe-Zone Yellow Karaoke Pill (~20%–26% above bottom — clears Channel Name, Caption & Buttons!)
    words, hi = _active_karaoke_chunk(beat, local_t, beat_dur, all_words=all_words, global_t=global_t)
    if words:
        ky = height - int(158 * s)
        d.rounded_rectangle(
            (int(26 * s), height - int(166 * s), width - int(26 * s), height - int(129 * s)),
            radius=int(12 * s),
            fill=(8, 10, 18, 210),
            outline=(255, 255, 255, 58),
            width=max(1, int(round(0.8 * s))),
        )
        pad_x = int(6 * s)
        gap_w = int(7 * s)
        items = []
        total_w = 0
        for wi, wd in enumerate(words):
            wb = d.textbbox((0, 0), wd, font=f_kar)
            tw = wb[2] - wb[0]
            ww = tw + (pad_x * 2 if wi == hi else int(3 * s))
            items.append((wd, ww))
            total_w += ww + gap_w
        total_w -= gap_w
        wx = (width - total_w) // 2
        for wi, (wd, ww) in enumerate(items):
            if wi == hi:
                d.rounded_rectangle(
                    (wx, ky - int(3 * s), wx + ww, ky + int(22 * s)),
                    radius=int(7 * s),
                    fill=(250, 204, 21, 255),
                )
                d.text((wx + pad_x, ky), wd, fill=(14, 16, 24, 255), font=f_kar)
            else:
                d.text((wx + int(2 * s), ky + int(1 * s)), wd, fill=(10, 12, 18, 230), font=f_kar)
                d.text((wx + int(2 * s), ky), wd, fill=(255, 255, 255, 255), font=f_kar)
            wx += ww + gap_w

    return img
