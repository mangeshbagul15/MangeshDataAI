"""Free Hugging Face ZeroGPU Image-to-Video backend + Reusable AI Clip Library.

Generates individual sharp 3D-enhanced vertical .mp4 clips from static Gemini
clay images (₹0, zero signup, 0% laptop GPU load), saves them to
``assets/ai_clips/<pack>/<clip>.mp4``, and auto-registers them so they can be
reused in the existing ``Pre-written Script`` UI via ``[engine: clip_ai_...]``.
"""
from __future__ import annotations

import datetime
import json
import os
import re
import shutil
import subprocess
import time
import urllib.request
from pathlib import Path
from typing import Callable, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
DATA_DIR = ROOT_DIR / "data"
AI_CLIPS_DIR = ASSETS_DIR / "ai_clips"
AI_REGISTRY_PATH = AI_CLIPS_DIR / "registry.json"
HF_QUOTA_PATH = DATA_DIR / "hf_i2v_quota.json"
R2_AI_PREFIX = "mangeshdataai/ai_clips"
R2_AI_REGISTRY_KEY = f"{R2_AI_PREFIX}/registry.json"

HF_SPACES = [
    "Lightricks/ltx-video-distilled",
    "multimodalart/wan2-1-fast",
]
# Hugging Face's real free ZeroGPU daily quota is ~300s (5 min) per logged-in account
# and ~120s anonymous (used only as an estimate until HF's live error reports exact reset).
_EST_DAILY_SEC_ANON = 120.0
_EST_DAILY_SEC_TOKEN = 300.0

MOTION_PROMPTS: dict[str, tuple[str, str]] = {
    "auto": (
        "Dynamic expressive 3D clay diorama animation, lively moving clay characters gesturing and blinking, "
        "active glowing particles rising embers floating icons and light sweeps, gentle cinematic camera push-in, "
        "noticeable 3D depth parallax, vivid saturated matte clay colors, keep main headline text sharp and readable",
        "static frozen image, no motion, blurry text, warped letters, distorted faces, flicker, jitter, watermark",
    ),
    "gentle_text": (
        "Lively ambient 3D clay animation around crisp readable text and code, "
        "animated glowing circuit pulses, floating golden coins sparks and icons moving around the frame, "
        "characters waving and blinking expressively, smooth subtle depth motion, keep code letters sharp",
        "completely static image, camera shake, warped letters, blurry code, distorted text, flicker",
    ),
    "dramatic": (
        "High-energy cinematic 3D clay animation, roaring flames billowing smoke flying sparks tumbling coins, "
        "expressive clay characters reacting strongly with arms and eyes, moving gears scissors clouds and light beams, "
        "smooth dynamic camera push-in with strong 3D parallax, rich vivid studio rim lighting, sharp clay detail",
        "static frozen frame, minimal motion, flat image, blurry, jittery, distorted text, watermark, flicker",
    ),
}

MOTION_MODE_LABELS = {
    "auto": "Auto",
    "gentle_text": "Gentle Text",
    "dramatic": "Dramatic",
}


def slugify(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "_", (name or "").strip().lower()).strip("_")
    return s[:36] or "clip"


def _today_utc() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")


def _get_hf_tokens() -> list[tuple[str, str]]:
    """Return ordered list of ``(key_name, token_value)`` from env / secrets.toml."""
    found: dict[str, str] = {}
    key_names = ["HF_TOKEN", "HUGGINGFACE_TOKEN"] + [f"HF_TOKEN_{i}" for i in range(1, 20)]
    for k in key_names:
        v = os.environ.get(k)
        if v and str(v).strip():
            found[k] = str(v).strip()
    try:
        import streamlit as st
        if hasattr(st, "secrets"):
            for k in key_names:
                v = st.secrets.get(k)
                if v and str(v).strip() and k not in found:
                    found[k] = str(v).strip()
    except Exception:
        pass
    # Fallback: read directly from .streamlit/secrets.toml if outside Streamlit runtime
    if not found:
        sec_p = ROOT_DIR / ".streamlit" / "secrets.toml"
        if sec_p.exists():
            try:
                for line in sec_p.read_text(encoding="utf-8", errors="ignore").splitlines():
                    m = re.match(r'^\s*(HF_TOKEN(?:_\d+)?|HUGGINGFACE_TOKEN)\s*=\s*"([^"]+)"', line)
                    if m and m.group(2).strip():
                        found[m.group(1)] = m.group(2).strip()
            except Exception:
                pass
    return list(found.items())


def _get_hf_token() -> Optional[str]:
    toks = _get_hf_tokens()
    return toks[0][1] if toks else None


def _get_hf_token_present() -> bool:
    """Return True if at least one HF_TOKEN is configured (never returns value)."""
    return bool(_get_hf_tokens())


def _load_quota_state() -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    today = _today_utc()
    default_state = {
        "date_utc": today,
        "clips_ok": 0,
        "gpu_seconds_used": 0.0,
        "last_provider": "",
        "last_ok_at": 0,
        "exhausted_until": 0.0,
        "last_error": "",
        "last_error_at": 0,
        "space_health": {},
        "health_checked_at": 0,
    }
    if not HF_QUOTA_PATH.exists():
        return default_state
    try:
        st_data = json.loads(HF_QUOTA_PATH.read_text(encoding="utf-8"))
        if not isinstance(st_data, dict):
            return default_state
        if st_data.get("date_utc") != today:
            st_data["date_utc"] = today
            st_data["clips_ok"] = 0
            st_data["gpu_seconds_used"] = 0.0
            if float(st_data.get("exhausted_until", 0) or 0) <= time.time():
                st_data["exhausted_until"] = 0.0
                st_data["last_error"] = ""
        for k, v in default_state.items():
            st_data.setdefault(k, v)
        return st_data
    except Exception:
        return default_state


def _save_quota_state(state: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    HF_QUOTA_PATH.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def _parse_reset_seconds(err_msg: str) -> float:
    """Parse HF ZeroGPU 'Try again in HH:MM:SS' or 'X hours Y minutes' into seconds."""
    txt = str(err_msg or "")
    m = re.search(r"(\d{1,2}):(\d{2}):(\d{2})", txt)
    if m:
        return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
    sec = 0.0
    mh = re.search(r"(\d+)\s*(?:hour|hr|h)\b", txt, re.I)
    mm = re.search(r"(\d+)\s*(?:minute|min|m)\b", txt, re.I)
    ms = re.search(r"(\d+)\s*(?:second|sec|s)\b", txt, re.I)
    if mh:
        sec += int(mh.group(1)) * 3600
    if mm:
        sec += int(mm.group(1)) * 60
    if ms:
        sec += int(ms.group(1))
    return sec if sec > 0 else 3600.0  # default 1h cooldown if quota hit without explicit timer


def _is_quota_error(err_msg: str) -> bool:
    low = str(err_msg or "").lower()
    return any(
        k in low
        for k in (
            "zerogpu quota",
            "exceeded your",
            "quota",
            "rate limit",
            "try again in",
            "429",
            "daily limit",
        )
    )


def _format_countdown(seconds: float) -> str:
    s = max(0, int(round(seconds)))
    if s <= 0:
        return "now"
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    if h > 0:
        return f"{h}h {m}m"
    if m > 0:
        return f"{m}m {sec}s"
    return f"{sec}s"


def probe_hf_space_health(timeout: float = 6.0) -> dict[str, dict]:
    """Hit the real Hugging Face Spaces REST API for live runtime state."""
    out: dict[str, dict] = {}
    for sp in HF_SPACES:
        try:
            req = urllib.request.Request(
                f"https://huggingface.co/api/spaces/{sp}",
                headers={"User-Agent": "MangeshDataAI/1.0"},
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            rt = data.get("runtime") or {}
            hw = (rt.get("hardware") or {}).get("current") or "unknown"
            stage = str(rt.get("stage") or "UNKNOWN").upper()
            out[sp] = {"stage": stage, "hardware": hw, "ok": stage == "RUNNING"}
        except Exception as exc:
            out[sp] = {"stage": "UNREACHABLE", "hardware": "-", "ok": False, "error": str(exc)[:100]}
    return out


def get_live_hf_status(force_live: bool = False) -> dict:
    """Return real dynamic status for the AI Clips UI (zero static fake values)."""
    state = _load_quota_state()
    now = time.time()
    checked_at = float(state.get("health_checked_at", 0) or 0)
    if force_live or not state.get("space_health") or (now - checked_at) > 45:
        state["space_health"] = probe_hf_space_health()
        state["health_checked_at"] = int(now)
        _save_quota_state(state)

    spaces = state.get("space_health") or {}
    any_running = any(v.get("ok") for v in spaces.values())
    tokens = _get_hf_tokens()
    has_token = len(tokens) > 0
    key_exhausted = state.get("key_exhausted") or {}
    key_used_sec = state.get("key_seconds_used") or {}
    key_clips = state.get("key_clips_ok") or {}
    chips = []
    healthy_keys = 0
    for kname, _ in tokens:
        k_until = float(key_exhausted.get(kname, 0.0) or 0.0)
        k_sec = float(key_used_sec.get(kname, 0.0) or 0.0)
        k_n = int(key_clips.get(kname, 0) or 0)
        if k_until > now:
            chips.append({"label": kname, "status": f"Wait {_format_countdown(k_until - now)}", "tone": "err", "used_s": round(k_sec, 1), "clips": k_n})
        else:
            chips.append({"label": kname, "status": f"{int(k_sec)}s/{int(_EST_DAILY_SEC_TOKEN)}s", "tone": "ok", "used_s": round(k_sec, 1), "clips": k_n})
            healthy_keys += 1

    est_budget = (len(tokens) * _EST_DAILY_SEC_TOKEN) if has_token else _EST_DAILY_SEC_ANON
    used_sec = float(state.get("gpu_seconds_used", 0.0) or 0.0)
    est_left = max(0.0, est_budget - used_sec)
    exhausted_until = float(state.get("exhausted_until", 0.0) or 0.0)
    is_exhausted = (exhausted_until > now and not has_token) or (has_token and healthy_keys == 0)

    if is_exhausted:
        overall = "exhausted"
        reset_in = _format_countdown(exhausted_until - now)
        est_left = 0.0
    elif any_running:
        overall = "ok"
        reset_in = ""
    else:
        overall = "down"
        reset_in = ""

    return {
        "overall": overall,  # "ok" | "exhausted" | "down"
        "is_exhausted": is_exhausted,
        "reset_in": reset_in,
        "clips_ok_today": int(state.get("clips_ok", 0) or 0),
        "gpu_seconds_used": round(used_sec, 1),
        "est_daily_sec": est_budget,
        "est_left_sec": round(est_left, 1),
        "auth_mode": f"HF_TOKEN ({healthy_keys}/{len(tokens)} keys)" if has_token else "Anonymous",
        "total_keys": len(tokens),
        "healthy_keys": healthy_keys,
        "chips": chips,
        "last_provider": str(state.get("last_provider") or ""),
        "last_error": str(state.get("last_error") or ""),
        "spaces": spaces,
        "checked_at": int(state.get("health_checked_at", 0) or 0),
        "date_utc": state.get("date_utc", _today_utc()),
    }


def _record_hf_success(provider: str, elapsed_s: float, key_name: str = "") -> None:
    st_data = _load_quota_state()
    st_data["clips_ok"] = int(st_data.get("clips_ok", 0) or 0) + 1
    st_data["gpu_seconds_used"] = round(float(st_data.get("gpu_seconds_used", 0.0) or 0.0) + float(elapsed_s), 1)
    if key_name:
        k_sec = st_data.get("key_seconds_used") or {}
        k_sec[key_name] = round(float(k_sec.get(key_name, 0.0) or 0.0) + float(elapsed_s), 1)
        st_data["key_seconds_used"] = k_sec
        k_n = st_data.get("key_clips_ok") or {}
        k_n[key_name] = int(k_n.get(key_name, 0) or 0) + 1
        st_data["key_clips_ok"] = k_n
        ke = st_data.get("key_exhausted") or {}
        ke.pop(key_name, None)
        st_data["key_exhausted"] = ke
    st_data["last_provider"] = f"{key_name}:{provider}" if key_name else provider
    st_data["last_ok_at"] = int(time.time())
    st_data["exhausted_until"] = 0.0
    st_data["last_error"] = ""
    _save_quota_state(st_data)


def _record_hf_error(err_msg: str) -> None:
    st_data = _load_quota_state()
    st_data["last_error"] = str(err_msg)[:280]
    st_data["last_error_at"] = int(time.time())
    if _is_quota_error(err_msg):
        wait_s = _parse_reset_seconds(err_msg)
        st_data["exhausted_until"] = time.time() + wait_s
    _save_quota_state(st_data)


def ensure_library_dirs() -> None:
    AI_CLIPS_DIR.mkdir(parents=True, exist_ok=True)


def load_ai_clip_registry() -> dict[str, dict]:
    """Return dict mapping ``clip_ai_<slug>`` -> metadata dict."""
    ensure_library_dirs()
    if not AI_REGISTRY_PATH.exists():
        return {}
    try:
        data = json.loads(AI_REGISTRY_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_ai_clip_registry(reg: dict[str, dict]) -> None:
    ensure_library_dirs()
    AI_REGISTRY_PATH.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")


def _r2_ai_key(rel_path: str) -> str:
    clean = str(rel_path or "").replace("\\", "/").lstrip("/")
    if clean.startswith("ai_clips/"):
        clean = clean[len("ai_clips/"):]
    return f"{R2_AI_PREFIX}/{clean}"


def _fetch_r2_ai_registry() -> dict[str, dict]:
    try:
        from .r2_storage import r2_get
        raw = r2_get(R2_AI_REGISTRY_KEY)
        if not raw:
            return {}
        data = json.loads(raw.decode("utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _push_r2_ai_registry(reg: dict[str, dict]) -> bool:
    try:
        from .r2_storage import r2_put
        payload = json.dumps(reg, indent=2, ensure_ascii=False).encode("utf-8")
        return r2_put(R2_AI_REGISTRY_KEY, payload, content_type="application/json")
    except Exception:
        return False


def _merge_ai_registries(local_reg: dict[str, dict], remote_reg: dict[str, dict]) -> dict[str, dict]:
    """Conflict-free LWW (`updated_at`) merge preserving `deleted` tombstones."""
    merged: dict[str, dict] = {}
    for eid in set(local_reg.keys()) | set(remote_reg.keys()):
        loc = local_reg.get(eid)
        rem = remote_reg.get(eid)
        if loc and not rem:
            merged[eid] = loc
        elif rem and not loc:
            merged[eid] = rem
        else:
            lt = float(loc.get("updated_at", loc.get("created_at", 0)) or 0)
            rt = float(rem.get("updated_at", rem.get("created_at", 0)) or 0)
            merged[eid] = loc if lt >= rt else rem
    return merged


def get_ai_clips_storage_status() -> dict:
    try:
        from .r2_storage import get_r2_config, is_r2_configured
        ok = is_r2_configured()
        cfg = get_r2_config() if ok else {"bucket": ""}
        return {"r2_enabled": ok, "bucket": cfg.get("bucket", ""), "prefix": R2_AI_PREFIX}
    except Exception:
        return {"r2_enabled": False, "bucket": "", "prefix": R2_AI_PREFIX}


def register_ai_clip(
    engine_id: str,
    rel_path: str,
    *,
    pack: str = "default",
    label: str = "",
    motion_mode: str = "auto",
    source_image: str = "",
    tail_start_sec: float = 0.6,
    sharp_pop: bool = True,
) -> str:
    """Persist an individual clip into ``assets/ai_clips/registry.json`` + Cloudflare R2 & live registry."""
    if not engine_id.startswith("clip_ai_"):
        engine_id = f"clip_ai_{slugify(engine_id)}"
    clean_rel = rel_path.replace("\\", "/")
    now_ts = int(time.time())
    r2_key = _r2_ai_key(clean_rel)
    r2_ok = False
    try:
        from .r2_storage import is_r2_configured, r2_put
        abs_p = ASSETS_DIR / clean_rel
        if is_r2_configured() and abs_p.exists():
            r2_ok = r2_put(r2_key, abs_p.read_bytes(), content_type="video/mp4")
    except Exception:
        r2_ok = False

    meta = {
        "engine_id": engine_id,
        "rel_path": clean_rel,
        "pack": pack,
        "label": label or engine_id,
        "motion_mode": motion_mode,
        "source_image": source_image.replace("\\", "/"),
        "tail_start_sec": float(tail_start_sec),
        "sharp_pop": bool(sharp_pop),
        "r2_key": r2_key if r2_ok else "",
        "r2_synced": r2_ok,
        "created_at": now_ts,
        "updated_at": now_ts,
        "deleted": False,
    }
    reg = load_ai_clip_registry()
    reg[engine_id] = meta
    try:
        from .r2_storage import is_r2_configured
        if is_r2_configured():
            merged = _merge_ai_registries(reg, _fetch_r2_ai_registry())
            merged[engine_id] = meta
            save_ai_clip_registry(merged)
            _push_r2_ai_registry(merged)
        else:
            save_ai_clip_registry(reg)
    except Exception:
        save_ai_clip_registry(reg)
    sync_ai_clips_into_engine_registry()
    return engine_id


def unregister_ai_clip(engine_id: str) -> None:
    reg = load_ai_clip_registry()
    meta = reg.get(engine_id)
    if not meta:
        return
    clean_rel = str(meta.get("rel_path", ""))
    r2_key = str(meta.get("r2_key") or (_r2_ai_key(clean_rel) if clean_rel else ""))
    try:
        from .r2_storage import is_r2_configured, r2_delete
        if is_r2_configured() and r2_key:
            r2_delete(r2_key)
    except Exception:
        pass
    meta["deleted"] = True
    meta["r2_synced"] = False
    meta["updated_at"] = int(time.time())
    reg[engine_id] = meta
    save_ai_clip_registry(reg)
    try:
        from .r2_storage import is_r2_configured
        if is_r2_configured():
            _push_r2_ai_registry(reg)
    except Exception:
        pass


def sync_ai_clips_with_r2(download_missing: bool = True, upload_missing: bool = True) -> dict[str, int]:
    """Two-way conflict-free sync between Local AI Clips library and Cloudflare R2."""
    stats = {"downloaded": 0, "uploaded": 0, "deleted": 0, "total": 0}
    try:
        from .r2_storage import is_r2_configured, r2_get, r2_put
        if not is_r2_configured():
            return stats
    except Exception:
        return stats
    ensure_library_dirs()
    local_reg = load_ai_clip_registry()
    remote_reg = _fetch_r2_ai_registry()
    merged = _merge_ai_registries(local_reg, remote_reg)
    changed_remote = False
    for eid, meta in list(merged.items()):
        rel_p = str(meta.get("rel_path", ""))
        if not rel_p:
            continue
        abs_p = ASSETS_DIR / rel_p
        r2_key = str(meta.get("r2_key") or _r2_ai_key(rel_p))
        if meta.get("deleted"):
            if abs_p.exists():
                try:
                    abs_p.unlink()
                    stats["deleted"] += 1
                except Exception:
                    pass
            continue
        if download_missing and not abs_p.exists():
            raw = r2_get(r2_key)
            if raw:
                abs_p.parent.mkdir(parents=True, exist_ok=True)
                abs_p.write_bytes(raw)
                meta["r2_key"] = r2_key
                meta["r2_synced"] = True
                stats["downloaded"] += 1
        elif upload_missing and abs_p.exists() and not meta.get("r2_synced"):
            if r2_put(r2_key, abs_p.read_bytes(), content_type="video/mp4"):
                meta["r2_key"] = r2_key
                meta["r2_synced"] = True
                stats["uploaded"] += 1
                changed_remote = True
    save_ai_clip_registry(merged)
    if changed_remote or merged != remote_reg:
        _push_r2_ai_registry(merged)
    sync_ai_clips_into_engine_registry()
    stats["total"] = sum(1 for m in merged.values() if not m.get("deleted"))
    return stats


def ensure_ai_clips_from_r2(engine_ids: list[str] | set[str]) -> int:
    """Auto-pull ONLY missing `clip_ai_*` clips from Cloudflare R2 before rendering (0 overhead if present)."""
    needed = {str(eid).strip() for eid in (engine_ids or []) if str(eid).strip().startswith("clip_ai_")}
    if not needed:
        return 0
    local_reg = load_ai_clip_registry()
    missing_locally = set()
    for eid in needed:
        meta = local_reg.get(eid)
        if not meta or meta.get("deleted"):
            missing_locally.add(eid)
            continue
        rel_p = str(meta.get("rel_path", ""))
        if not rel_p or not (ASSETS_DIR / rel_p).exists():
            missing_locally.add(eid)
    if not missing_locally:
        return 0
    try:
        from .r2_storage import is_r2_configured, r2_get
        if not is_r2_configured():
            return 0
    except Exception:
        return 0
    remote_reg = _fetch_r2_ai_registry()
    if not remote_reg:
        return 0
    merged = _merge_ai_registries(local_reg, remote_reg)
    pulled = 0
    for eid in missing_locally:
        meta = merged.get(eid)
        if not meta or meta.get("deleted"):
            continue
        rel_p = str(meta.get("rel_path", ""))
        if not rel_p:
            continue
        abs_p = ASSETS_DIR / rel_p
        if abs_p.exists():
            continue
        r2_key = str(meta.get("r2_key") or _r2_ai_key(rel_p))
        raw = r2_get(r2_key)
        if raw:
            abs_p.parent.mkdir(parents=True, exist_ok=True)
            abs_p.write_bytes(raw)
            meta["r2_key"] = r2_key
            meta["r2_synced"] = True
            pulled += 1
    if pulled > 0 or merged != local_reg:
        save_ai_clip_registry(merged)
    sync_ai_clips_into_engine_registry()
    return pulled


def list_ai_clips(pack: Optional[str] = None) -> list[dict]:
    reg = load_ai_clip_registry()
    items = []
    for eid, meta in reg.items():
        if meta.get("deleted"):
            continue
        if pack and meta.get("pack") != pack:
            continue
        abs_p = ASSETS_DIR / meta.get("rel_path", "")
        if abs_p.exists():
            items.append({**meta, "engine_id": eid, "abs_path": str(abs_p)})
    items.sort(key=lambda x: x.get("updated_at", x.get("created_at", 0)), reverse=True)
    return items


def sync_ai_clips_into_engine_registry() -> int:
    """Inject all saved AI clips into ``engine_registry`` dicts so existing UI can use them."""
    reg = load_ai_clip_registry()
    if not reg:
        return 0
    try:
        from backend import engine_registry as _er
    except Exception:
        return 0
    added = 0
    for eid, meta in reg.items():
        rel_p = str(meta.get("rel_path", "")).replace("\\", "/")
        if not rel_p:
            continue
        if (ASSETS_DIR / rel_p).exists():
            _er.BLENDER_CLIP_ENGINES[eid] = rel_p
            _er.BLENDER_CLIP_TAIL_STARTS[eid] = float(meta.get("tail_start_sec", 0.6))
            if eid not in _er.CORE_ENGINES:
                _er.CORE_ENGINES.append(eid)
            if eid not in _er.ALL_ENGINES:
                _er.ALL_ENGINES.append(eid)
            added += 1
    return added


def enhance_sharp_3d_pop(
    src_mp4: Path,
    dst_mp4: Path,
    *,
    width: int = 720,
    height: int = 1280,
    fps: int = 30,
) -> Path:
    """Apply Lanczos upscale + AMD CAS + Unsharp + Vivid 3D Clay color pop."""
    dst_mp4.parent.mkdir(parents=True, exist_ok=True)
    vf = (
        f"scale={width}:{height}:flags=lanczos:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},"
        f"cas=strength=0.60,"
        f"unsharp=5:5:0.75:5:5:0.0,"
        f"eq=saturation=1.38:contrast=1.16:gamma=0.93,"
        f"fps={fps}"
    )
    cmd = [
        "ffmpeg", "-y",
        "-i", str(src_mp4),
        "-vf", vf,
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-an",
        str(dst_mp4),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return dst_mp4


def _run_ltx_distilled(
    image_path: Path,
    prompt: str,
    negative_prompt: str,
    duration: float = 3.0,
    width: int = 448,
    height: int = 768,
    token: Optional[str] = None,
) -> tuple[str, str]:
    from gradio_client import Client, handle_file

    client = Client("Lightricks/ltx-video-distilled", token=token if token is not None else _get_hf_token(), verbose=False)
    result = client.predict(
        prompt=prompt,
        negative_prompt=negative_prompt,
        input_image_filepath=handle_file(str(image_path)),
        input_video_filepath=None,
        height_ui=height,
        width_ui=width,
        mode="image-to-video",
        duration_ui=float(duration),
        ui_frames_to_use=9,
        seed_ui=42,
        randomize_seed=True,
        ui_guidance_scale=1.0,
        improve_texture_flag=True,
        api_name="/image_to_video",
    )
    out = result[0] if isinstance(result, (list, tuple)) else result
    video_path = out.get("video") if isinstance(out, dict) else str(out)
    if not video_path or not os.path.exists(video_path):
        raise RuntimeError(f"LTX-Video returned no valid file: {result}")
    return video_path, "Lightricks/ltx-video-distilled"


def _run_wan21_fallback(
    image_path: Path,
    prompt: str,
    negative_prompt: str,
    duration: float = 3.0,
    token: Optional[str] = None,
) -> tuple[str, str]:
    from gradio_client import Client, handle_file

    client = Client("multimodalart/wan2-1-fast", token=token if token is not None else _get_hf_token(), verbose=False)
    result = client.predict(
        input_image=handle_file(str(image_path)),
        prompt=prompt,
        height=768,
        width=448,
        negative_prompt=negative_prompt,
        duration_seconds=float(min(4.0, max(2.0, duration))),
        guidance_scale=1.0,
        steps=4,
        seed=42,
        randomize_seed=True,
        api_name="/generate_video",
    )
    out = result[0] if isinstance(result, (list, tuple)) else result
    video_path = out.get("video") if isinstance(out, dict) else str(out)
    if not video_path or not os.path.exists(video_path):
        raise RuntimeError(f"Wan 2.1 fallback returned no valid file: {result}")
    return video_path, "multimodalart/wan2-1-fast"


def generate_ai_clip(
    image_path: str | Path,
    *,
    pack: str = "custom",
    clip_name: str = "beat1",
    motion_mode: str = "auto",
    sharp_pop: bool = True,
    duration: float = 3.0,
    on_status: Optional[Callable[[str], None]] = None,
) -> dict:
    """Generate a single reusable AI .mp4 clip from an image via free HF ZeroGPU.

    Returns dict with ``engine_id``, ``abs_path``, ``rel_path``, ``provider``, ``elapsed_s``.
    """
    ensure_library_dirs()
    img_p = Path(image_path)
    if not img_p.exists():
        raise FileNotFoundError(f"Source image not found: {img_p}")

    pack_slug = slugify(pack)
    clip_slug = slugify(clip_name)
    pack_dir = AI_CLIPS_DIR / pack_slug
    pack_dir.mkdir(parents=True, exist_ok=True)
    src_copy = pack_dir / f"_src_{clip_slug}{img_p.suffix.lower() or '.jpg'}"
    if img_p.resolve() != src_copy.resolve():
        shutil.copy2(img_p, src_copy)

    prompt, neg_prompt = MOTION_PROMPTS.get(motion_mode, MOTION_PROMPTS["auto"])
    t0 = time.time()
    raw_video: Optional[str] = None
    provider = ""
    errors: list[str] = []

    # Smart Auto-Routing: skip exhausted tokens & pick the least-used healthy account first!
    st_now = _load_quota_state()
    now_ts = time.time()
    k_exh = st_now.get("key_exhausted") or {}
    k_used = st_now.get("key_seconds_used") or {}
    all_toks = _get_hf_tokens() or [("Anonymous", None)]
    healthy_toks = [(kn, tv) for kn, tv in all_toks if float(k_exh.get(kn, 0.0) or 0.0) <= now_ts]
    # Sort least-used first so load spreads evenly across all unique HF accounts!
    healthy_toks.sort(key=lambda pair: float(k_used.get(pair[0], 0.0) or 0.0))
    tokens = healthy_toks if healthy_toks else all_toks
    used_key_name = ""
    for kname, tok in tokens:
        if on_status:
            on_status(f"Auto-routing HF ZeroGPU via {kname} (LTX-Video Distilled)...")
        try:
            raw_video, provider = _run_ltx_distilled(src_copy, prompt, neg_prompt, duration=duration, token=tok)
            used_key_name = kname
            break
        except Exception as exc:
            errors.append(f"{kname}/LTX: {exc}")
            if _is_quota_error(str(exc)):
                st_d = _load_quota_state()
                ke = st_d.get("key_exhausted") or {}
                ke[kname] = time.time() + _parse_reset_seconds(str(exc))
                st_d["key_exhausted"] = ke
                _save_quota_state(st_d)
                continue
            if on_status:
                on_status(f"{kname} LTX busy — trying Wan 2.1 Fast fallback...")
            try:
                raw_video, provider = _run_wan21_fallback(src_copy, prompt, neg_prompt, duration=duration, token=tok)
                used_key_name = kname
                break
            except Exception as exc2:
                errors.append(f"{kname}/Wan: {exc2}")
                if _is_quota_error(str(exc2)):
                    st_d = _load_quota_state()
                    ke = st_d.get("key_exhausted") or {}
                    ke[kname] = time.time() + _parse_reset_seconds(str(exc2))
                    st_d["key_exhausted"] = ke
                    _save_quota_state(st_d)
    if not raw_video:
        full_err = "All HF ZeroGPU tokens/engines failed: " + " | ".join(errors)
        _record_hf_error(full_err)
        raise RuntimeError(full_err)

    raw_dst = pack_dir / f"_{clip_slug}_raw.mp4"
    shutil.copy2(raw_video, raw_dst)
    final_mp4 = pack_dir / f"{clip_slug}.mp4"

    if sharp_pop:
        if on_status:
            on_status("Applying Sharp 3D Pop (Lanczos HD + CAS + Unsharp + Vivid)...")
        enhance_sharp_3d_pop(raw_dst, final_mp4)
        try:
            raw_dst.unlink(missing_ok=True)
        except Exception:
            pass
    else:
        shutil.move(str(raw_dst), str(final_mp4))

    rel_path = str(final_mp4.relative_to(ASSETS_DIR)).replace("\\", "/")
    src_rel = str(src_copy.relative_to(ASSETS_DIR)).replace("\\", "/")
    engine_id = f"clip_ai_{pack_slug}_{clip_slug}"
    register_ai_clip(
        engine_id,
        rel_path,
        pack=pack_slug,
        label=f"{pack_slug} / {clip_slug}",
        motion_mode=motion_mode,
        source_image=src_rel,
        tail_start_sec=0.6,
        sharp_pop=sharp_pop,
    )
    elapsed = round(time.time() - t0, 1)
    _record_hf_success(provider, elapsed, key_name=used_key_name)
    if on_status:
        on_status(f"Done in {elapsed}s via {used_key_name}:{provider} -> [engine: {engine_id}]")
    return {
        "engine_id": engine_id,
        "abs_path": str(final_mp4),
        "rel_path": rel_path,
        "provider": provider,
        "elapsed_s": elapsed,
        "sharp_pop": sharp_pop,
    }


def generate_hf_text_to_video(
    prompt: str,
    *,
    negative_prompt: str = "worst quality, blurry, jittery, distorted, watermark, logo, text errors, ugly",
    duration: float = 2.5,
    width: int = 448,
    height: int = 832,
    seed: int | None = None,
    sharp_pop: bool = True,
    on_status=None,
) -> dict:
    """Generate a draft 9:16 silent clip directly from a text prompt via HF ZeroGPU (LTX-Video Distilled).

    Returns a temporary draft MP4 path (`abs_path`) WITHOUT saving to Clip Vault or R2 until the
    user previews and explicitly clicks Save!
    """
    import random
    from gradio_client import Client

    t0 = time.time()
    draft_dir = ASSETS_DIR / "user_clips" / "_drafts"
    draft_dir.mkdir(parents=True, exist_ok=True)
    use_seed = int(seed) if seed is not None else random.randint(1, 2_147_483_000)

    # Smart Auto-Routing across all healthy HF_TOKEN accounts (least-used first!)
    st_now = _load_quota_state()
    now_ts = time.time()
    k_exh = st_now.get("key_exhausted") or {}
    k_used = st_now.get("key_seconds_used") or {}
    all_toks = _get_hf_tokens() or [("Anonymous", None)]
    healthy_toks = [(kn, tv) for kn, tv in all_toks if float(k_exh.get(kn, 0.0) or 0.0) <= now_ts]
    healthy_toks.sort(key=lambda pair: float(k_used.get(pair[0], 0.0) or 0.0))
    tokens = healthy_toks if healthy_toks else all_toks

    errors: list[str] = []
    raw_video: str | None = None
    used_key = ""
    out_seed = use_seed

    for kname, tok in tokens:
        if on_status:
            on_status(f"✨ Generating 9:16 preview via {kname} (LTX-Video ZeroGPU)...")
        try:
            client = Client("Lightricks/ltx-video-distilled", token=tok, verbose=False)
            res = client.predict(
                prompt=prompt.strip(),
                negative_prompt=negative_prompt.strip(),
                input_image_filepath=None,
                input_video_filepath=None,
                height_ui=float(height),
                width_ui=float(width),
                mode="text-to-video",
                duration_ui=float(max(1.5, min(5.0, duration))),
                ui_frames_to_use=9.0,
                seed_ui=use_seed,
                randomize_seed=False,
                ui_guidance_scale=1.0,
                improve_texture_flag=True,
                api_name="/text_to_video",
            )
            vid_info = res[0] if isinstance(res, (list, tuple)) else res
            if isinstance(res, (list, tuple)) and len(res) > 1 and isinstance(res[1], (int, float)):
                out_seed = int(res[1])
            vid_path = vid_info.get("video") if isinstance(vid_info, dict) else str(vid_info)
            if vid_path and Path(vid_path).exists():
                raw_video = str(vid_path)
                used_key = kname
                break
            errors.append(f"{kname}: empty output")
        except Exception as exc:
            errors.append(f"{kname}/LTX-T2V: {exc}")
            if _is_quota_error(str(exc)):
                st_d = _load_quota_state()
                ke = st_d.get("key_exhausted") or {}
                ke[kname] = time.time() + _parse_reset_seconds(str(exc))
                st_d["key_exhausted"] = ke
                _save_quota_state(st_d)

    if not raw_video:
        full_err = "All HF ZeroGPU tokens failed for Text-to-Video: " + " | ".join(errors)
        _record_hf_error(full_err)
        raise RuntimeError(full_err)

    stamp = f"draft_{int(time.time())}_{out_seed % 10000}"
    raw_dst = draft_dir / f"_{stamp}_raw.mp4"
    final_dst = draft_dir / f"{stamp}.mp4"
    shutil.copy2(raw_video, raw_dst)

    if sharp_pop:
        if on_status:
            on_status("Applying Sharp 3D Pop polish...")
        enhance_sharp_3d_pop(raw_dst, final_dst)
        try:
            raw_dst.unlink(missing_ok=True)
        except Exception:
            pass
    else:
        shutil.move(str(raw_dst), str(final_dst))

    elapsed = round(time.time() - t0, 1)
    _record_hf_success("ltx-video-t2v", elapsed, key_name=used_key)
    return {
        "abs_path": str(final_dst),
        "seed": out_seed,
        "key_name": used_key,
        "elapsed_s": elapsed,
        "prompt": prompt.strip(),
        "duration": float(duration),
    }


def _collect_gemini_keys() -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    names = ["GEMINI_API_KEY"] + [f"GEMINI_API_KEY_{i}" for i in range(1, 20)]

    def _add(v: str) -> None:
        vv = (v or "").strip().strip('"').strip("'")
        if vv and vv not in seen:
            seen.add(vv)
            found.append(vv)

    for nm in names:
        _add(os.environ.get(nm, ""))
    try:
        import streamlit as st
        for nm in names:
            sv = st.secrets.get(nm, "")
            if isinstance(sv, str):
                _add(sv)
    except Exception:
        pass
    env_p = ROOT_DIR / ".env"
    if env_p.exists():
        for ln in env_p.read_text(encoding="utf-8", errors="ignore").splitlines():
            if "=" in ln and not ln.strip().startswith("#"):
                k, v = ln.split("=", 1)
                if k.strip() in names:
                    _add(v)
    return found


def split_prompt_and_negatives(prompt: str, extra_neg: str = "") -> tuple[str, str]:
    """Extract `no X` / `without X` phrases from positive prompt into negative_prompt."""
    neg_items: list[str] = [x.strip() for x in (extra_neg or "").split(",") if x.strip()]
    pos_parts: list[str] = []
    for seg in re.split(r"[,\.\n;]+", prompt or ""):
        s = seg.strip()
        if not s:
            continue
        m_no = re.match(r"^(?:no|without|avoid)\s+(.+)$", s, flags=re.I)
        if m_no:
            neg_items.append(m_no.group(1).strip())
        else:
            pos_parts.append(s)
    clean_pos = ", ".join(pos_parts).strip() or (prompt or "").strip()
    dedup_neg: list[str] = []
    seen_n: set[str] = set()
    for it in neg_items:
        k = it.lower()
        if k not in seen_n:
            seen_n.add(k)
            dedup_neg.append(it)
    return clean_pos, ", ".join(dedup_neg)


def generate_gemini_scene_image(
    prompt: str,
    out_path: Path,
    *,
    on_status=None,
) -> Path | None:
    """Generate an exact 9:16 3D Clay keyframe image via Gemini Image models (multi-key rotation)."""
    import base64
    import httpx
    from PIL import Image, ImageOps

    keys = _collect_gemini_keys()
    if not keys:
        return None
    img_prompt = (
        f"{prompt.strip()}. Vertical 9:16 portrait composition, ultra-clean 3D claymorphism diorama render, "
        "crisp studio lighting, strictly follow exact background color and every object described, zero text or watermarks."
    )
    models = ["gemini-2.5-flash-image", "gemini-3.1-flash-image-preview", "gemini-3-pro-image-preview"]
    for mdl in models:
        for idx, gk in enumerate(keys[:4]):
            if on_status:
                on_status(f"🎨 Step 1/2: Crafting exact 9:16 scene with `{mdl}` (key #{idx + 1})...")
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{mdl}:generateContent?key={gk}"
            body = {
                "contents": [{"parts": [{"text": img_prompt}]}],
                "generationConfig": {"responseModalities": ["IMAGE"]},
            }
            try:
                with httpx.Client(timeout=30.0) as client:
                    resp = client.post(url, json=body)
                if resp.status_code != 200:
                    continue
                cands = resp.json().get("candidates") or []
                for c in cands:
                    parts = ((c.get("content") or {}).get("parts")) or []
                    for p in parts:
                        inl = p.get("inlineData") or p.get("inline_data")
                        if inl and inl.get("data"):
                            raw = base64.b64decode(inl["data"])
                            tmp_raw = out_path.with_suffix(".raw.png")
                            tmp_raw.write_bytes(raw)
                            im = Image.open(tmp_raw).convert("RGB")
                            im = ImageOps.fit(im, (448, 832), method=Image.Resampling.LANCZOS)
                            im.save(out_path, "PNG")
                            tmp_raw.unlink(missing_ok=True)
                            return out_path
            except Exception:
                continue
    return None


def generate_hf_flow_video(
    prompt: str,
    *,
    mode: str = "gemini_flow",
    negative_prompt: str = "worst quality, blurry, jittery, distorted, watermark, logo, text, letters, numbers, humans",
    duration: float = 4.0,
    seed: int | None = None,
    sharp_pop: bool = True,
    on_status=None,
) -> dict:
    """Google Gemini Flow-style generator:
    - `gemini_flow`: Gemini exact 9:16 scene image (Step 1) -> HF ZeroGPU Image-to-Video animation (Step 2)
    - `t2v`: Direct HF ZeroGPU Text-to-Video with smart negative-prompt splitting
    """
    import random
    from gradio_client import Client, handle_file

    t0 = time.time()
    clean_pos, clean_neg = split_prompt_and_negatives(prompt, extra_neg=negative_prompt)
    draft_dir = ASSETS_DIR / "user_clips" / "_drafts"
    draft_dir.mkdir(parents=True, exist_ok=True)
    use_seed = int(seed) if seed is not None else random.randint(1, 2_147_483_000)
    stamp = f"draft_{int(time.time())}_{use_seed % 10000}"

    keyframe_path: Path | None = None
    if mode == "gemini_flow":
        kf_candidate = draft_dir / f"{stamp}_keyframe.png"
        keyframe_path = generate_gemini_scene_image(clean_pos, kf_candidate, on_status=on_status)
        if not keyframe_path and on_status:
            on_status("⚠ Gemini Image busy — smoothly switching to direct Text-to-Video...")

    if not keyframe_path:
        res = generate_hf_text_to_video(
            clean_pos,
            negative_prompt=clean_neg,
            duration=float(duration),
            seed=use_seed,
            sharp_pop=sharp_pop,
            on_status=on_status,
        )
        res["flow_mode"] = "t2v"
        return res

    # Step 2: Animate exact Gemini keyframe via HF ZeroGPU (LTX I2V -> Wan2.1 I2V)
    st_now = _load_quota_state()
    now_ts = time.time()
    k_exh = st_now.get("key_exhausted") or {}
    k_used = st_now.get("key_seconds_used") or {}
    all_toks = _get_hf_tokens() or [("Anonymous", None)]
    healthy_toks = [(kn, tv) for kn, tv in all_toks if float(k_exh.get(kn, 0.0) or 0.0) <= now_ts]
    healthy_toks.sort(key=lambda pair: float(k_used.get(pair[0], 0.0) or 0.0))
    tokens = healthy_toks if healthy_toks else all_toks

    motion_prompt = (
        f"{clean_pos}, smooth subtle living 3D motion, glowing fluid flow, gentle cinematic camera push-in, "
        "keep exact background color and scene composition steady"
    )
    raw_video: str | None = None
    used_key = ""
    errors: list[str] = []

    for kname, tok in tokens:
        if on_status:
            on_status(f"🎬 Step 2/2: Animating {float(duration):.1f}s Flow clip via `{kname}` (HF ZeroGPU)...")
        try:
            client = Client("Lightricks/ltx-video-distilled", token=tok, verbose=False)
            res = client.predict(
                prompt=motion_prompt,
                negative_prompt=clean_neg,
                input_image_filepath=handle_file(str(keyframe_path)),
                input_video_filepath=None,
                height_ui=832,
                width_ui=448,
                mode="image-to-video",
                duration_ui=float(duration),
                ui_frames_to_use=9,
                seed_ui=use_seed,
                randomize_seed=False,
                ui_guidance_scale=1.5,
                improve_texture_flag=True,
                api_name="/image_to_video",
            )
            vid_info = res[0] if isinstance(res, (list, tuple)) else res
            vp = vid_info.get("video") if isinstance(vid_info, dict) else str(vid_info)
            if vp and Path(vp).exists():
                raw_video = str(vp)
                used_key = kname
                break
        except Exception as exc:
            errors.append(f"{kname}/LTX-I2V: {exc}")
            if _is_quota_error(str(exc)):
                st_d = _load_quota_state()
                ke = st_d.get("key_exhausted") or {}
                ke[kname] = time.time() + _parse_reset_seconds(str(exc))
                st_d["key_exhausted"] = ke
                _save_quota_state(st_d)

    if not raw_video:
        for kname, tok in tokens[:2]:
            try:
                vp, _ = _run_wan21_fallback(keyframe_path, motion_prompt, clean_neg, duration=float(duration), token=tok)
                if vp and Path(vp).exists():
                    raw_video = str(vp)
                    used_key = f"{kname}:wan2.1"
                    break
            except Exception as exc:
                errors.append(f"{kname}/Wan: {exc}")

    if not raw_video:
        raise RuntimeError("HF ZeroGPU animation failed: " + " | ".join(errors))

    raw_dst = draft_dir / f"_{stamp}_flow_raw.mp4"
    final_dst = draft_dir / f"{stamp}_flow.mp4"
    shutil.copy2(raw_video, raw_dst)
    if sharp_pop:
        if on_status:
            on_status("Applying Sharp 3D Pop polish...")
        enhance_sharp_3d_pop(raw_dst, final_dst)
        raw_dst.unlink(missing_ok=True)
    else:
        shutil.move(str(raw_dst), str(final_dst))

    elapsed = round(time.time() - t0, 1)
    _record_hf_success("gemini-flow-i2v", elapsed, key_name=used_key)
    return {
        "abs_path": str(final_dst),
        "preview_image_path": str(keyframe_path),
        "seed": use_seed,
        "key_name": f"Gemini+{used_key}",
        "elapsed_s": elapsed,
        "prompt": prompt.strip(),
        "duration": float(duration),
        "flow_mode": "gemini_flow",
    }


def make_script_from_beats(beats: list[dict]) -> str:
    """Build a ready-to-render Pre-written Script block from selected beats."""
    lines: list[str] = []
    for b in beats:
        if not b.get("include", True):
            continue
        eid = (b.get("engine_id") or "").strip()
        text = (b.get("text") or "").strip()
        if not eid:
            continue
        if not text:
            text = f"Step {b.get('num', len(lines) + 1)}."
        lines.append(f"[engine: {eid}]\n{text}")
    return "\n\n".join(lines)
