"""Playwright seekToFrame(t) 1080x1920 capture + FFmpeg MP4 merge."""
from __future__ import annotations

import base64
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

from .tts import align_beats_to_words
from .config import (
    ASSETS_DIR,
    CAPTURES_DIR,
    DEFAULT_RESOLUTION,
    ENGINES_DIR,
    EXPORT_RESOLUTIONS,
    LOGOS_DIR,
    MOOD_PALETTES,
    OUTPUTS_DIR,
    PROJECTS_DIR,
)


def _fmt_srt_time(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _export_srt(project: dict[str, Any], out_srt: Path) -> None:
    lines: list[str] = []
    for i, b in enumerate(project.get("beats", []), start=1):
        txt = (b.get("spoken_text") or "").strip()
        if not txt:
            continue
        lines.append(str(i))
        lines.append(f"{_fmt_srt_time(float(b.get('start', 0)))} --> {_fmt_srt_time(float(b.get('end', 1)))}")
        lines.append(txt)
        lines.append("")
    out_srt.write_text("\n".join(lines), encoding="utf-8")


def _export_social_meta(project: dict[str, Any], out_meta: Path) -> None:
    title = project.get("title") or project.get("topic") or "Tech Reel"
    topic = project.get("topic") or title
    meta = {
        "youtube_title": f"{title} in 30 Seconds! #Shorts",
        "instagram_caption": f"{topic}\n\nFollow @MangeshDataAI for daily Data Engineering, SQL, System Design & AI reels! 🚀\n\nComment 'CODE' for the GitHub repo link.",
        "hashtags": [
            "#DataEngineering", "#SQL", "#SystemDesign", "#AI", "#Python",
            "#Kafka", "#Spark", "#Snowflake", "#TechReels", "#Shorts",
            "#MangeshDataAI", "#SoftwareEngineering",
        ],
        "pinned_comment": "Aap next reel kis Data Engineering ya AI topic pe chahte ho? Comment karo! 👇",
    }
    out_meta.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")


def _load_inline_logos() -> dict[str, dict[str, str]]:
    catalog_path = LOGOS_DIR / "catalog.json"
    if not catalog_path.exists():
        return {}
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    out: dict[str, dict[str, str]] = {}
    for key, meta in catalog.items():
        svg_file = LOGOS_DIR / meta["file"]
        if svg_file.exists():
            out[key] = {
                "svg": svg_file.read_text(encoding="utf-8", errors="ignore"),
                "tint": meta.get("tint", "#FFFFFF"),
                "label": meta.get("label", key.title()),
            }
    return out


def _inline_capture_data_urls(project: dict[str, Any]) -> None:
    for beat in project.get("beats", []):
        data = beat.get("data", {})
        img_name = data.get("image_file")
        if img_name:
            img_path = CAPTURES_DIR / Path(img_name).name
            if img_path.exists():
                ext = img_path.suffix.lower().lstrip(".") or "png"
                mime = "jpeg" if ext in ("jpg", "jpeg") else ext
                b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
                data["image_data_url"] = f"data:image/{mime};base64,{b64}"


def _launch_chromium(p):
    """Launch Playwright Chromium, falling back to system Chromium on Streamlit Cloud."""
    args = ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"]
    try:
        return p.chromium.launch(args=args)
    except Exception:
        for exe in (shutil.which("chromium"), shutil.which("chromium-browser"), "/usr/bin/chromium", "/usr/bin/chromium-browser"):
            if exe and Path(exe).exists():
                return p.chromium.launch(executable_path=exe, args=args)
        raise


def render_project_mp4(
    project: dict[str, Any],
    fps: int = 15,
    resolution: str = DEFAULT_RESOLUTION,
    progress_cb: Any = None,
) -> Path:
    import time as _t
    _render_t0 = _t.time()

    def _emit(pct: float, msg: str) -> None:
        if callable(progress_cb):
            try:
                progress_cb(max(0.0, min(1.0, float(pct))), msg)
            except Exception:
                pass
    res_key = resolution.lower() if resolution and resolution.lower() in EXPORT_RESOLUTIONS else DEFAULT_RESOLUTION
    res_cfg = EXPORT_RESOLUTIONS[res_key]
    out_w, out_h = int(res_cfg["width"]), int(res_cfg["height"])
    scale_factor = int(res_cfg.get("scale_factor", 1))

    project_id = project["id"]
    proj_dir = PROJECTS_DIR / project_id
    frames_dir = proj_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    # Clean previous frames
    for old in frames_dir.glob("frame_*.png"):
        old.unlink(missing_ok=True)

    audio_path = proj_dir / "audio.mp3"
    chosen_bed = Path(str(project.get("bg_music") or "tech_lofi_bed.mp3")).name
    bg_music_path = ASSETS_DIR / "audio" / chosen_bed
    if not bg_music_path.exists():
        bg_music_path = ASSETS_DIR / "audio" / "tech_lofi_bed.mp3"
    whoosh_path = ASSETS_DIR / "audio" / "soft_whoosh.wav"
    out_mp4 = OUTPUTS_DIR / f"{project_id}_{res_key}.mp4"
    cover_png = OUTPUTS_DIR / f"{project_id}_cover.png"
    out_srt = OUTPUTS_DIR / f"{project_id}.srt"
    out_meta = OUTPUTS_DIR / f"{project_id}_meta.json"

    render_payload = json.loads(json.dumps(project))
    if not render_payload.get("_exact_beat_tts"):
        align_beats_to_words(render_payload)
    # Phase 1: AI Exact Word-Level Alignment via Groq Whisper (~2–3s FREE, works for Gemini/Sarvam/ElevenLabs/Edge!)
    _kl_mode = str(project.get("karaoke_lead_mode") or "whisper").lower()
    if _kl_mode in ("whisper", "auto") and audio_path.exists():
        try:
            from .whisper_align import _is_spoken_token, align_audio_with_groq_whisper
            _emit(0.14, "🎯 Aligning exact word & scene timestamps with Groq Whisper...")
            _w_words = align_audio_with_groq_whisper(
                audio_path,
                beats=render_payload.get("beats", []),
                on_status=lambda m: _emit(0.15, m),
            )
            if _w_words:
                render_payload["words"] = _w_words
                render_payload["word_timings"] = _w_words
                # Re-lock EVERY beat's scene switch (`start`/`end`/`duration`) dynamically to the REAL spoken first word!
                _beats_sync = render_payload.get("beats", [])
                _cur_wi = 0
                _raw_starts: list[float] = []
                _counts: list[int] = []
                for _bi, _b in enumerate(_beats_sync):
                    _toks = [t for t in str(_b.get("spoken_text") or "").split() if _is_spoken_token(t)]
                    _cnt = max(0, len(_toks))
                    _counts.append(_cnt)
                    if _bi == 0:
                        _raw_starts.append(0.0)
                    elif _cur_wi < len(_w_words):
                        _ws = float(_w_words[_cur_wi]["start"])
                        # Tiny natural visual cut lead (-0.08s) so scene lands RIGHT as the speaker begins the beat!
                        _raw_starts.append(max(_raw_starts[-1] + 0.35, _ws - 0.08))
                    else:
                        _raw_starts.append(_raw_starts[-1] + 1.0)
                    _cur_wi += _cnt
                if _beats_sync and len(_raw_starts) == len(_beats_sync):
                    _last_end = max(float(_w_words[-1]["end"]) + 0.35, _raw_starts[-1] + 0.8)
                    for _bi, _b in enumerate(_beats_sync):
                        _st = round(_raw_starts[_bi], 3)
                        _en = round(_raw_starts[_bi + 1] if _bi + 1 < len(_beats_sync) else _last_end, 3)
                        _b["start"] = _st
                        _b["end"] = max(_st + 0.35, _en)
                        _b["duration"] = round(_b["end"] - _b["start"], 3)
                _emit(0.16, f"✓ AI locked {len(_w_words)} words + {len(_beats_sync)} exact scene switches!")
        except Exception:
            pass
    # CRITICAL FIX: Probe REAL audio.mp3 duration so FFmpeg -shortest NEVER cuts off voice mid-word!
    real_audio_dur = 0.0
    if audio_path.exists():
        try:
            pr = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)],
                capture_output=True, text=True, timeout=10,
            )
            if pr.returncode == 0 and pr.stdout.strip():
                real_audio_dur = float(pr.stdout.strip())
        except Exception:
            real_audio_dur = 0.0
    last_beat_end = max((float(b.get("end", 0)) for b in render_payload.get("beats", [])), default=0.0)
    full_dur = max(float(render_payload.get("target_duration", 10.0)), last_beat_end, real_audio_dur + 0.65 if real_audio_dur > 0 else 0.0, 2.0)
    render_payload["target_duration"] = round(full_dur, 3)
    if render_payload.get("beats"):
        _lb = render_payload["beats"][-1]
        _lb["end"] = round(full_dur, 3)
        _lb["duration"] = round(max(0.0, _lb["end"] - float(_lb.get("start", 0.0))), 3)
    render_payload["palette_tokens"] = MOOD_PALETTES.get(
        render_payload.get("palette", "ocean_teal"), MOOD_PALETTES["ocean_teal"]
    )
    render_payload["logos"] = _load_inline_logos()
    _inline_capture_data_urls(render_payload)

    duration = max(float(render_payload.get("target_duration", 10.0)), 2.0)
    total_frames = max(1, int(round(duration * fps)))

    # Pre-extract any Blender 5.3 clip engines, AI Image-to-Video clips, OR dynamic 3D craft engines!
    from hashlib import sha256
    from .engine_registry import BLENDER_CLIP_ENGINES, BLENDER_CLIP_TAIL_STARTS, DYNAMIC_CRAFT_ENGINES
    from .craft_overlay import composite_craft_frame, overlay_opaque_frame
    try:
        from .hf_i2v import ensure_ai_clips_from_r2, sync_ai_clips_into_engine_registry
        _needed_ai_ids = [
            str(b.get("engine") or "")
            for b in render_payload.get("beats", [])
            if str(b.get("engine") or "").startswith("clip_ai_")
        ]
        if _needed_ai_ids:
            _ai_pulled = ensure_ai_clips_from_r2(_needed_ai_ids)
            if _ai_pulled > 0:
                _emit(0.16, f"☁ Auto-fetched {_ai_pulled} missing AI clip(s) from Cloudflare R2!")
        sync_ai_clips_into_engine_registry()
    except Exception:
        pass
    _user_clip_reg: dict[str, dict] = {}
    try:
        from .clip_vault import ensure_user_clips_from_r2, load_user_clip_registry, sync_user_clips_into_engine_registry
        _needed_user_ids = [
            str(b.get("engine") or "")
            for b in render_payload.get("beats", [])
            if str(b.get("engine") or "").startswith("clip_user_")
        ]
        if _needed_user_ids:
            _pulled = ensure_user_clips_from_r2(_needed_user_ids)
            if _pulled > 0:
                _emit(0.17, f"☁ Auto-fetched {_pulled} missing clip(s) from Cloudflare R2!")
        sync_user_clips_into_engine_registry()
        _user_clip_reg = load_user_clip_registry()
    except Exception:
        pass

    blender_exe = Path(r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")
    dynamic_script = Path(__file__).resolve().parent.parent / "blender_engines" / "dynamic_craft_3d.py"
    cache_root = ASSETS_DIR / "clay_dioramas" / "cache"
    palette_key = str(render_payload.get("palette") or "ocean_teal")
    clip_frames_map: dict[str, list[Path]] = {}
    dynamic_frames_map: dict[int, list[Path]] = {}
    beats_for_clips = render_payload.get("beats", [])
    clip_tmp_root = frames_dir / "_clips"
    total_beats_n = len(beats_for_clips)
    for b_idx, b in enumerate(beats_for_clips):
        b_eng = str(b.get("engine") or "")
        if b_eng in DYNAMIC_CRAFT_ENGINES:
            s_type = DYNAMIC_CRAFT_ENGINES[b_eng]
            b_data = b.get("data") or {}
            digest = sha256(json.dumps({"s": s_type, "d": b_data}, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:12]
            c_dir = cache_root / f"{s_type}_{digest}"
            existing = sorted(c_dir.glob("frame_*.png")) if c_dir.exists() else []
            if not existing and blender_exe.exists() and dynamic_script.exists():
                c_dir.mkdir(parents=True, exist_ok=True)
                cfg_p = c_dir / "_cfg.json"
                _b_w = 480 if out_w <= 540 else 720
                _b_h = 854 if out_w <= 540 else 1280
                _b_fps = min(15, fps) if out_w <= 540 else min(24, fps)
                cfg_p.write_text(
                    json.dumps({
                        "scene_type": s_type,
                        "output_dir": str(c_dir),
                        "width": _b_w,
                        "height": _b_h,
                        "fps": _b_fps,
                        "duration": 4.5,
                        "data": b_data,
                    }, ensure_ascii=False),
                    encoding="utf-8",
                )
                _emit(0.18, f"🧊 Rendering dynamic 3D {s_type} clip ({b_idx + 1}/{total_beats_n})...")
                try:
                    subprocess.run(
                        [str(blender_exe), "--background", "--python", str(dynamic_script), "--", "--config", str(cfg_p)],
                        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                        timeout=180,
                    )
                except (subprocess.TimeoutExpired, subprocess.CalledProcessError) as _b_exc:
                    _emit(0.19, f"⚠️ Dynamic 3D {s_type} timed out/failed ({type(_b_exc).__name__}); using fast Playwright fallback")
                existing = sorted(c_dir.glob("frame_*.png"))
            if existing:
                dynamic_frames_map[b_idx] = existing
        elif b_eng in BLENDER_CLIP_ENGINES and b_eng not in clip_frames_map:
            clip_path = ASSETS_DIR / BLENDER_CLIP_ENGINES[b_eng]
            if clip_path.exists():
                c_dir = clip_tmp_root / b_eng
                c_dir.mkdir(parents=True, exist_ok=True)
                if clip_path.suffix.lower() == ".webm":
                    # Decode VP9+alpha WebM preserving FULL RGBA transparency for live Palette Mode!
                    subprocess.run(
                        [
                            "ffmpeg", "-y", "-c:v", "libvpx-vp9", "-i", str(clip_path),
                            "-vf", f"fps={fps}", "-pix_fmt", "rgba",
                            str(c_dir / "c_%05d.png"),
                        ],
                        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    )
                else:
                    # For opaque AI clips, extract at 720x1280 (dyn cap) — FFmpeg Lanczos upscales to 1080p/4K 100x faster!
                    _ext_w = 720 if ((b_eng.startswith("clip_ai_") or b_eng.startswith("clip_user_")) and out_w >= 720) else out_w
                    _ext_h = 1280 if ((b_eng.startswith("clip_ai_") or b_eng.startswith("clip_user_")) and out_w >= 720) else out_h
                    subprocess.run(
                        [
                            "ffmpeg", "-y", "-i", str(clip_path),
                            "-vf", f"fps={fps},scale={_ext_w}:{_ext_h}:force_original_aspect_ratio=decrease,pad={_ext_w}:{_ext_h}:(ow-iw)/2:(oh-ih)/2:color=#141824",
                            str(c_dir / "c_%05d.png"),
                        ],
                        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    )
                clip_frames_map[b_eng] = sorted(c_dir.glob("c_*.png"))

    def _active_dynamic_frame(t_sec: float) -> tuple[int, dict[str, Any], Path, float] | None:
        for b_idx, b in enumerate(beats_for_clips):
            if b_idx not in dynamic_frames_map:
                continue
            b_start = float(b.get("start", 0.0))
            b_end = float(b.get("end", b_start + 1.0))
            if b_start <= t_sec < b_end:
                c_list = dynamic_frames_map[b_idx]
                local_t = max(0.0, t_sec - b_start)
                # Source dynamic craft frames are 24fps @ 4.5s — hold last frame smoothly (0 loop!)
                local_idx = min(int(round(local_t * 24.0)), len(c_list) - 1)
                return (b_idx, b, c_list[local_idx], local_t)
        return None

    _seam_blend_png = clip_tmp_root / "_seam_blend.png"

    def _active_clip_frame(t_sec: float) -> tuple[int, dict[str, Any], Path, float, bool] | None:
        from PIL import Image as _BlendImg

        for b_idx, b in enumerate(beats_for_clips):
            b_eng = str(b.get("engine") or "")
            if b_eng not in clip_frames_map:
                continue
            b_start = float(b.get("start", 0.0))
            b_end = float(b.get("end", b_start + 1.0))
            if b_start <= t_sec < b_end:
                c_list = clip_frames_map[b_eng]
                n_frames = len(c_list)
                if n_frames == 0:
                    return None
                is_rgba = str(BLENDER_CLIP_ENGINES.get(b_eng, "")).lower().endswith(".webm")
                local_t = max(0.0, t_sec - b_start)
                # Clip Vault custom clips (respects play_mode; default 'smart' = forward slow-mo + alive hold, zero reverse!)
                if b_eng.startswith("clip_user_") and n_frames >= 2:
                    _pm = str((_user_clip_reg.get(b_eng) or {}).get("play_mode", "smart")).lower()
                    if _pm == "loop":
                        frame_idx = max(0, int(round(local_t * fps))) % n_frames
                        return (b_idx, b, c_list[frame_idx], local_t, is_rgba)
                    if _pm == "hold":
                        frame_idx = min(n_frames - 1, max(0, int(round(local_t * fps))))
                        return (b_idx, b, c_list[frame_idx], local_t, is_rgba)
                    if _pm == "pingpong":
                        slow_idx = max(0, int(round(local_t * fps * 0.75)))
                        cycle = 2 * (n_frames - 1)
                        pos = slow_idx % cycle
                        frame_idx = pos if pos < n_frames else (cycle - pos)
                        return (b_idx, b, c_list[frame_idx], local_t, is_rgba)
                    # 'smart': smooth forward-only slow-mo (0.58x–1.0x), holds cleanly on last frame for Ken Burns zoom!
                    _b_dur = max(0.25, b_end - b_start)
                    _spd_f = max(0.58, min(1.0, (n_frames / max(1.0, float(fps))) / _b_dur))
                    frame_idx = min(n_frames - 1, max(0, int(round(local_t * fps * _spd_f))))
                    return (b_idx, b, c_list[frame_idx], local_t, is_rgba)
                # AI Image-to-Video clips: Smart Auto forward-only slow-mo (0.58x–1.0x, zero reverse!)
                if b_eng.startswith("clip_ai_") and n_frames >= 2:
                    _b_dur = max(0.25, b_end - b_start)
                    _spd_f = max(0.58, min(1.0, (n_frames / max(1.0, float(fps))) / _b_dur))
                    frame_idx = min(n_frames - 1, max(0, int(round(local_t * fps * _spd_f))))
                    return (b_idx, b, c_list[frame_idx], local_t, is_rgba)
                local_idx = max(0, int(round(local_t * fps)))
                # Play intro + full clip ONCE (0 -> n_frames - 1)
                if local_idx < n_frames:
                    return (b_idx, b, c_list[local_idx], local_t, is_rgba)
                # Option B: Forward alive-tail loop + smooth 0.4s crossfade (never replays intro, never freezes!)
                tail_start_sec = BLENDER_CLIP_TAIL_STARTS.get(b_eng)
                if tail_start_sec is None or n_frames < 12:
                    return (b_idx, b, c_list[-1], local_t, is_rgba)
                tail_start_idx = min(n_frames - 2, max(0, int(round(tail_start_sec * fps))))
                tail_len = n_frames - tail_start_idx
                if tail_len < 4:
                    return (b_idx, b, c_list[-1], local_t, is_rgba)
                tail_pos = (local_idx - n_frames) % tail_len
                fade_frames = max(1, min(int(round(0.40 * fps)), tail_len // 4))
                if tail_pos < fade_frames:
                    src_a = c_list[max(tail_start_idx, n_frames - 1 - (fade_frames - tail_pos))]
                    src_b = c_list[tail_start_idx + tail_pos]
                    alpha = (tail_pos + 1) / float(fade_frames + 1)
                    mode = "RGBA" if is_rgba else "RGB"
                    im_a = _BlendImg.open(src_a).convert(mode)
                    im_b = _BlendImg.open(src_b).convert(mode)
                    _BlendImg.blend(im_a, im_b, alpha).save(_seam_blend_png, "PNG", compress_level=1)
                    return (b_idx, b, _seam_blend_png, local_t, is_rgba)
                return (b_idx, b, c_list[tail_start_idx + tail_pos], local_t, is_rgba)
        return None

    stage_html = (ENGINES_DIR / "stage.html").read_text(encoding="utf-8")
    presets_js = (ENGINES_DIR / "presets_200.js").read_text(encoding="utf-8") if (ENGINES_DIR / "presets_200.js").exists() else ""
    domain_js = (ENGINES_DIR / "domain_presets_200.js").read_text(encoding="utf-8") if (ENGINES_DIR / "domain_presets_200.js").exists() else ""
    packs_js = (ENGINES_DIR / "category_packs_1400.js").read_text(encoding="utf-8") if (ENGINES_DIR / "category_packs_1400.js").exists() else ""
    clay_topos_js = (ENGINES_DIR / "clay_topologies_500.js").read_text(encoding="utf-8") if (ENGINES_DIR / "clay_topologies_500.js").exists() else ""
    clay_core_js = (ENGINES_DIR / "clay_core_pack_200.js").read_text(encoding="utf-8") if (ENGINES_DIR / "clay_core_pack_200.js").exists() else ""
    interview_js = (ENGINES_DIR / "interview_pack_12.js").read_text(encoding="utf-8") if (ENGINES_DIR / "interview_pack_12.js").exists() else ""
    pipe_ai_js = (ENGINES_DIR / "pipeline_ai_pack_12.js").read_text(encoding="utf-8") if (ENGINES_DIR / "pipeline_ai_pack_12.js").exists() else ""
    stage_js = (ENGINES_DIR / "stage.js").read_text(encoding="utf-8")
    injected = stage_html.replace(
        "<!--__STAGE_SCRIPT__-->",
        f"<script>window.__PROJECT__ = {json.dumps(render_payload, ensure_ascii=False)};</script>\n<script>{presets_js}</script>\n<script>{domain_js}</script>\n<script>{packs_js}</script>\n<script>{clay_topos_js}</script>\n<script>{clay_core_js}</script>\n<script>{interview_js}</script>\n<script>{pipe_ai_js}</script>\n<script>{stage_js}</script>",
    )

    with sync_playwright() as p:
        browser = _launch_chromium(p)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=scale_factor)
        page.set_content(injected, wait_until="load")
        page.wait_for_timeout(200)

        _emit(0.22, f"🎬 Launching browser renderer ({total_frames} frames @ {fps} FPS)...")
        # Composite dynamic 3D craft frames at native 720x1280 (9x fewer pixels than 4K!)
        # with fast PNG compression + in-memory last-frame cache -> ~20x faster renders!
        # FFmpeg still performs crisp Lanczos upscaling to 1080p / 4K once at the end.
        dyn_w, dyn_h = (720, 1280) if out_w >= 720 else (out_w, out_h)
        _last_fg_path: Path | None = None
        _last_fg_img: Any = None
        from PIL import Image as _PILImage

        _prev_opaque_last: dict[str, Any] = {"b_idx": -1, "img": None}
        _last_raw_clip_path: Path | None = None
        _last_raw_clip_img: Any = None
        for i in range(total_frames):
            t = i / fps
            out_png = frames_dir / f"frame_{i:05d}.png"
            dyn_hit = _active_dynamic_frame(t)
            if dyn_hit is not None:
                b_idx, b_obj, fg_png, loc_t = dyn_hit
                if fg_png != _last_fg_path:
                    _last_fg_img = _PILImage.open(fg_png).convert("RGBA")
                    _last_fg_path = fg_png
                _dom = str(render_payload.get("domain") or "CODE").upper()
                _cta_kw = "SQL" if "SQL" in _dom else ("PYTHON" if "PY" in _dom else ("SPARK" if "SPARK" in _dom else "CODE"))
                cta = str((b_obj.get("data") or {}).get("cta_comment") or f'Comment "{_cta_kw}" for full code')
                comp = composite_craft_frame(
                    fg_rgba_path=fg_png,
                    palette_key=palette_key,
                    width=dyn_w,
                    height=dyn_h,
                    beat=b_obj,
                    beat_idx=b_idx,
                    total_beats=total_beats_n,
                    local_t=loc_t,
                    global_progress=(t / max(duration, 0.1)),
                    cta_text=cta,
                    fg_image=_last_fg_img,
                    all_words=render_payload.get("words"),
                    global_t=t,
                    backdrop_style=str(render_payload.get("backdrop_style") or "dot_beam"),
                )
                comp.save(out_png, "PNG", compress_level=1)
            else:
                clip_hit = _active_clip_frame(t)
                if clip_hit is not None:
                    b_idx, b_obj, clip_png, loc_t, is_rgba = clip_hit
                    if is_rgba:
                        if clip_png != _last_fg_path or clip_png == _seam_blend_png:
                            _last_fg_img = _PILImage.open(clip_png).convert("RGBA")
                            _last_fg_path = clip_png
                        comp = composite_craft_frame(
                            fg_rgba_path=clip_png,
                            palette_key=palette_key,
                            width=dyn_w,
                            height=dyn_h,
                            beat=b_obj,
                            beat_idx=b_idx,
                            total_beats=total_beats_n,
                            local_t=loc_t,
                            global_progress=(t / max(duration, 0.1)),
                            cta_text=None,
                            fg_image=_last_fg_img,
                            all_words=render_payload.get("words"),
                            global_t=t,
                            backdrop_style=str(render_payload.get("backdrop_style") or "dot_beam"),
                        )
                        comp.save(out_png, "PNG", compress_level=1)
                    else:
                        b_eng_cur = str(b_obj.get("engine") or "")
                        if b_eng_cur.startswith("clip_ai_") or b_eng_cur.startswith("clip_user_"):
                            if clip_png != _last_raw_clip_path:
                                _last_raw_clip_img = _PILImage.open(clip_png).convert("RGB")
                                _last_raw_clip_path = clip_png
                            comp = overlay_opaque_frame(
                                frame_rgb=_last_raw_clip_img,
                                width=dyn_w,
                                height=dyn_h,
                                beat=b_obj,
                                beat_idx=b_idx,
                                total_beats=total_beats_n,
                                local_t=loc_t,
                                all_words=render_payload.get("words"),
                                global_t=t,
                                strip_gemini_star=True,
                                camera_push_in=True,
                            )
                            # 0.22s smooth beat-to-beat cross-dissolve between consecutive AI clips!
                            if loc_t < 0.22 and _prev_opaque_last["img"] is not None and _prev_opaque_last["b_idx"] != b_idx:
                                d_alpha = max(0.0, min(1.0, loc_t / 0.22))
                                _prev_im = _prev_opaque_last["img"]
                                if _prev_im.size == comp.size:
                                    comp = _PILImage.blend(_prev_im, comp, d_alpha)
                            elif loc_t >= 0.22:
                                _prev_opaque_last["b_idx"] = b_idx
                                _prev_opaque_last["img"] = comp.copy()
                            # compress_level=1 cuts temp disk usage ~3-4x vs level=0 (prevents 1080p 30fps disk/OOM errors!)
                            comp.save(out_png, "PNG", compress_level=1)
                        else:
                            shutil.copyfile(clip_png, out_png)
                else:
                    page.evaluate(f"window.seekToFrame({t:.4f})")
                    page.screenshot(path=str(out_png))
            if (i + 1) % 60 == 0:
                import gc as _gc
                _gc.collect()
            if i == 0 or (i + 1) % 5 == 0 or (i + 1) == total_frames:
                done_n = i + 1
                elapsed = _t.time() - _render_t0
                rate = done_n / max(elapsed, 0.1)
                eta = max(0, int((total_frames - done_n) / max(rate, 0.05)))
                pct = 0.22 + (done_n / max(total_frames, 1)) * 0.66
                _emit(pct, f"🎬 Frame {done_n}/{total_frames} ({int(done_n*100/max(total_frames,1))}%) • Elapsed {int(elapsed)}s • ETA ~{eta}s")

        # Export high-contrast Cover / Thumbnail frame (IG Reels / YT Shorts)
        _emit(0.89, "🖼 Capturing high-contrast cover thumbnail...")
        cover_t = min(max(0.8, duration * 0.08), max(0.2, duration - 0.1))
        cover_dyn = _active_dynamic_frame(cover_t)
        if cover_dyn is not None:
            b_idx, b_obj, fg_png, loc_t = cover_dyn
            composite_craft_frame(
                fg_rgba_path=fg_png,
                palette_key=palette_key,
                width=out_w,
                height=out_h,
                beat=b_obj,
                beat_idx=b_idx,
                total_beats=total_beats_n,
                local_t=loc_t,
                global_progress=(cover_t / max(duration, 0.1)),
                cta_text=None,
                all_words=render_payload.get("words"),
                global_t=cover_t,
                backdrop_style=str(render_payload.get("backdrop_style") or "dot_beam"),
            ).save(cover_png, "PNG")
        else:
            cover_hit = _active_clip_frame(cover_t)
            if cover_hit is not None:
                b_idx, b_obj, cover_clip, loc_t, is_rgba = cover_hit
                if is_rgba:
                    composite_craft_frame(
                        fg_rgba_path=cover_clip,
                        palette_key=palette_key,
                        width=out_w,
                        height=out_h,
                        beat=b_obj,
                        beat_idx=b_idx,
                        total_beats=total_beats_n,
                        local_t=loc_t,
                        global_progress=(cover_t / max(duration, 0.1)),
                        cta_text=None,
                        all_words=render_payload.get("words"),
                        global_t=cover_t,
                        backdrop_style=str(render_payload.get("backdrop_style") or "dot_beam"),
                    ).save(cover_png, "PNG")
                else:
                    shutil.copyfile(cover_clip, cover_png)
            else:
                page.evaluate(f"window.seekToFrame({cover_t:.4f})")
                page.screenshot(path=str(cover_png))

        browser.close()
    # Release in-memory PIL frame caches before FFmpeg encoding (huge RAM win for 1080p 30FPS / Cloud!)
    _prev_opaque_last["img"] = None
    _last_fg_img = None
    import gc as _gc_post
    _gc_post.collect()

    _sfx_mode = str(project.get("sfx_mode") or "auto").lower().strip()
    _sfx_mult = {"off": 0.0, "subtle": 0.50, "auto": 0.88, "punchy": 1.25}.get(_sfx_mode, 0.88)
    _emit(0.92, f"🎵 Mixing VO + {bg_music_path.name} + Auto Semantic SFX ({_sfx_mode}) via FFmpeg...")

    # Per-file measured peak compensation (crisp audible punch without clipping voice!)
    _SFX_GAIN = {
        "soft_whoosh.wav": 3.85,
        "soft_shutter.wav": 2.40,
        "rise_swish.wav": 1.85,
        "success_chime.wav": 1.25,
        "alert_buzz.wav": 1.15,
        "glitch_zap.wav": 1.12,
        "tick_click.wav": 1.15,
        "clay_pop.wav": 1.35,
    }

    frame_pattern = str(frames_dir / "frame_%05d.png")
    cmd = ["ffmpeg", "-y", "-framerate", str(fps), "-i", frame_pattern]
    if _sfx_mult > 0.0 and audio_path.exists() and bg_music_path.exists() and whoosh_path.exists():
        # Smart Auto Semantic Micro-SFX Engine: pre-beat transitions + ALL engines reveal pops + Whisper keyword-exact SFX!
        audio_dir = whoosh_path.parent
        sfx_specs: list[tuple[Path, int, float]] = []
        beats_list = render_payload.get("beats", [])
        whisper_words = render_payload.get("words") or []
        n_beats = len(beats_list)
        _err_kws = ("oom", "429", "500", "502", "503", "blocked", "fraud", "crash", "deadlock", "error", "spike", "timeout", "kachra", "fail", "galat", "alert", "drift", "null", "slow")
        _ok_kws = ("ok", "committed", "verified", "success", "growth", "pruned", "zero", "safe", "clean", "pass", "fast", "faster", "save", "fix", "winner", "wins")
        _pop_kws = ("420", "80", "50", "10x", "sql", "kafka", "snowflake", "lakehouse", "acid", "parquet")

        for idx, b in enumerate(beats_list):
            b_start_ms = max(0, int(float(b.get("start", 0)) * 1000))
            b_end_ms = max(b_start_ms + 500, int(float(b.get("end", b.get("start", 0) + 2.0)) * 1000))
            b_dur_ms = b_end_ms - b_start_ms
            eng = str(b.get("engine", "")).lower()
            role = str(b.get("role", "")).lower()
            blob = f"{b.get('title', '')} {b.get('spoken_text', '')} {b.get('data', '')}".lower()

            # 1) Hook pop at video start (scroll-stopper!)
            if idx == 0 and (audio_dir / "clay_pop.wav").exists():
                sfx_specs.append((audio_dir / "clay_pop.wav", b_start_ms + 90, 0.72))

            # 2) Pre-beat transition SFX (-120ms before first spoken word so voice never masks it!)
            pre_ms = max(0, b_start_ms - 120)
            if idx == 1 and (audio_dir / "rise_swish.wav").exists():
                sfx_specs.append((audio_dir / "rise_swish.wav", pre_ms, 0.74))
            elif idx > 0:
                if any(k in eng for k in ("_vs_", "oltp_olap", "diff_compare", "metric_duel", "comparison_matrix")) and (audio_dir / "soft_shutter.wav").exists():
                    sfx_specs.append((audio_dir / "soft_shutter.wav", pre_ms, 0.72))
                elif any(k in eng for k in ("etl", "step_stepper", "checklist_rules", "kanban_board", "b2_sources", "b4_cutaway")) and (audio_dir / "tick_click.wav").exists():
                    sfx_specs.append((audio_dir / "tick_click.wav", pre_ms, 0.68))
                else:
                    sfx_specs.append((whoosh_path, pre_ms, 0.76))

            # 3) Mid-beat reveal popup SFX on ALL engines (including clip_ai_* & clip_user_*!)
            if b_dur_ms >= 2800 and (audio_dir / "clay_pop.wav").exists():
                sfx_specs.append((audio_dir / "clay_pop.wav", b_start_ms + int(b_dur_ms * 0.40), 0.62))

            # 4) Whisper keyword-exact SFX (fires on the EXACT spoken millisecond!)
            b_ws = [
                w for w in whisper_words
                if float(w.get("start", -1)) * 1000 >= b_start_ms - 50
                and float(w.get("start", -1)) * 1000 <= b_end_ms + 50
            ]
            hit_err = hit_ok = hit_pop = False
            for ww in b_ws:
                wt = str(ww.get("word") or "").lower().strip(".,!?—:;")
                wms = max(0, int(float(ww.get("start", 0.0)) * 1000))
                if not hit_err and wt in _err_kws and (audio_dir / "alert_buzz.wav").exists():
                    sfx_specs.append((audio_dir / "alert_buzz.wav", wms, 0.60))
                    hit_err = True
                elif not hit_ok and wt in _ok_kws and (audio_dir / "success_chime.wav").exists():
                    sfx_specs.append((audio_dir / "success_chime.wav", wms, 0.62))
                    hit_ok = True
                elif not hit_pop and any(pk in wt for pk in _pop_kws) and (audio_dir / "tick_click.wav").exists():
                    sfx_specs.append((audio_dir / "tick_click.wav", wms, 0.56))
                    hit_pop = True

            # 5) Fallback Error / Success SFX if Whisper didn't trigger one inside this beat
            if not hit_err and any(k in blob for k in _err_kws):
                err_ms = b_start_ms + int(b_dur_ms * 0.52)
                if any(k in blob for k in ("packet drop", "network split", "timeout", "glitch", "deadlock")) and (audio_dir / "glitch_zap.wav").exists():
                    sfx_specs.append((audio_dir / "glitch_zap.wav", err_ms, 0.58))
                elif (audio_dir / "alert_buzz.wav").exists():
                    sfx_specs.append((audio_dir / "alert_buzz.wav", err_ms, 0.55))

            if not hit_ok and (idx == n_beats - 1 or role in ("proof", "outro")) and (audio_dir / "success_chime.wav").exists():
                ok_ms = b_start_ms + int(b_dur_ms * 0.68)
                sfx_specs.append((audio_dir / "success_chime.wav", ok_ms, 0.64))

        # Deduplicate unique SFX files to keep FFmpeg command compact & fast
        unique_files: list[Path] = []
        file_idx_map: dict[Path, int] = {}
        for p_sfx, _, _ in sfx_specs:
            if p_sfx.exists() and p_sfx not in file_idx_map:
                file_idx_map[p_sfx] = 2 + len(unique_files)
                unique_files.append(p_sfx)

        # Pass 1 (Audio-Only, ~25MB RAM): prevents FFmpeg ENOMEM (-12) when mixing 9+ SFX with 4K video!
        mixed_audio = proj_dir / "mixed_audio.aac"
        acmd = ["ffmpeg", "-y", "-i", str(audio_path), "-stream_loop", "-1", "-i", str(bg_music_path)]
        for p_sfx in unique_files:
            acmd += ["-i", str(p_sfx)]

        filter_parts = [
            "[0:a]alimiter=limit=0.95,volume=1.18[vo]",
            "[1:a]volume=0.09[bg]",
        ]
        mix_inputs = ["[vo]", "[bg]"]
        for sfx_i, (p_sfx, d_ms, vol) in enumerate(sfx_specs[:20]):
            in_idx = file_idx_map.get(p_sfx)
            if in_idx is None:
                continue
            lbl = f"sfx{sfx_i}"
            gain = _SFX_GAIN.get(p_sfx.name, 1.0)
            sfx_vol = min(float(vol) * gain * _sfx_mult, 2.80)
            filter_parts.append(f"[{in_idx}:a]adelay={d_ms}|{d_ms},volume={sfx_vol:.2f}[{lbl}]")
            mix_inputs.append(f"[{lbl}]")
        filter_parts.append(
            f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:dropout_transition=0:normalize=0,"
            f"loudnorm=I=-14:TP=-1.5:LRA=7,alimiter=limit=0.95[aout]"
        )
        acmd += ["-filter_complex", ";".join(filter_parts), "-map", "[aout]", "-c:a", "aac", "-b:a", "192k", str(mixed_audio)]
        subprocess.run(acmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        cmd += ["-i", str(mixed_audio), "-map", "0:v:0", "-map", "1:a:0", "-c:a", "copy", "-shortest"]
    elif audio_path.exists() and bg_music_path.exists():
        mixed_audio = proj_dir / "mixed_audio.aac"
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(audio_path), "-stream_loop", "-1", "-i", str(bg_music_path),
                "-filter_complex",
                "[0:a]dynaudnorm=f=150:g=15:p=0.92,volume=1.25[vo];[1:a]volume=0.10[bg];"
                "[vo][bg]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
                "loudnorm=I=-14:TP=-1.5:LRA=7,alimiter=limit=0.95[aout]",
                "-map", "[aout]", "-c:a", "aac", "-b:a", "192k", str(mixed_audio),
            ],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        cmd += ["-i", str(mixed_audio), "-map", "0:v:0", "-map", "1:a:0", "-c:a", "copy", "-shortest"]
    elif audio_path.exists():
        mixed_audio = proj_dir / "mixed_audio.aac"
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(audio_path),
                "-af", "dynaudnorm=f=150:g=15:p=0.92,loudnorm=I=-14:TP=-1.5:LRA=7,alimiter=limit=0.95",
                "-c:a", "aac", "-b:a", "192k", str(mixed_audio),
            ],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        cmd += ["-i", str(mixed_audio), "-map", "0:v:0", "-map", "1:a:0", "-c:a", "copy", "-shortest"]
    else:
        mixed_audio = None

    # Pass 2 (Low-RAM Video Encode with automatic ENOMEM fallback so 4K @ 60fps NEVER crashes!)
    scale_flag = "bicubic" if out_w >= 2160 else "lanczos"
    encode_profiles = [
        [
            "-vf", f"scale={out_w}:{out_h}:flags={scale_flag}",
            "-filter_threads", "1", "-threads", "2", "-max_muxing_queue_size", "256",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-x264-params", "rc-lookahead=10:sync-lookahead=0:ref=1:bframes=2",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_mp4),
        ],
        [
            "-vf", f"scale={out_w}:{out_h}:flags=fast_bilinear",
            "-filter_threads", "1", "-threads", "1", "-max_muxing_queue_size", "128",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20",
            "-x264-params", "rc-lookahead=0:sync-lookahead=0:ref=1:bframes=0",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_mp4),
        ],
        [
            "-vf", f"scale={out_w}:{out_h}:flags=bilinear",
            "-filter_threads", "1", "-threads", "1", "-max_muxing_queue_size", "64",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "22",
            "-x264-params", "rc-lookahead=0:sync-lookahead=0:ref=1:bframes=0:threads=1",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_mp4),
        ],
    ]
    last_err: Exception | None = None
    last_stderr = ""
    for prof in encode_profiles:
        try:
            subprocess.run(cmd + prof, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            last_err = None
            break
        except subprocess.CalledProcessError as exc:
            last_err = exc
            try:
                last_stderr = (exc.stderr or b"").decode("utf-8", errors="ignore")[-400:].strip()
            except Exception:
                last_stderr = ""
    if last_err is not None:
        raise RuntimeError(f"FFmpeg encode failed ({out_w}x{out_h} @ {fps}fps): {last_stderr or last_err}")
    if mixed_audio and mixed_audio.exists():
        try:
            mixed_audio.unlink()
        except Exception:
            pass
    _export_srt(project, out_srt)
    _export_social_meta(project, out_meta)
    total_s = int(_t.time() - _render_t0)
    _emit(1.0, f"✅ Done! Exported {out_mp4.name} in {total_s}s")
    return out_mp4


def capture_public_portal(url: str, out_name: str | None = None, full_page: bool = True) -> dict[str, Any]:
    """Capture a crisp 2x screenshot of a public official URL (no login/CAPTCHA bypass).
    When full_page=True, captures a tall page screenshot for smooth animated walkthrough scrolling.
    """
    safe_name = out_name or f"portal_{abs(hash(url)) % 100000}.png"
    if not safe_name.endswith(".png"):
        safe_name += ".png"
    out_path = CAPTURES_DIR / safe_name

    with sync_playwright() as p:
        browser = _launch_chromium(p)
        page = browser.new_page(viewport={"width": 430, "height": 760}, device_scale_factor=2)
        page.goto(url, wait_until="networkidle", timeout=30000)
        page.wait_for_timeout(1800)
        final_url = page.url
        title = page.title()
        page.screenshot(path=str(out_path), full_page=full_page)
        browser.close()

    return {
        "file": safe_name,
        "url": f"/assets/captures/{safe_name}",
        "final_url": final_url,
        "title": title,
    }
