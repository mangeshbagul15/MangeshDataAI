"""Persistent custom video clip vault (`clip_user_<slug>`) for MangeshDataAI Studio.

Lets users upload any MP4/WebM/MOV clip from anywhere (Gemini, Veo, Blender, Kling,
Runway, screen recordings, stock) once, assign a reusable engine name, and use it in
any future video via `[engine: clip_user_<name>]` in Pre-written Script!
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

from .config import ASSETS_DIR

USER_CLIPS_DIR = ASSETS_DIR / "user_clips"
REGISTRY_PATH = USER_CLIPS_DIR / "registry.json"

CATEGORIES = [
    "General",
    "Data Modeling",
    "Data Engineering",
    "SQL",
    "Python",
    "Snowflake",
    "AWS / Cloud",
    "Airflow",
    "Kafka / Streaming",
    "Security / Networking",
    "AI / Agents",
    "Banking / FinOps",
]

PLAY_MODES = {
    "pingpong": "0.75× Ping-Pong (Smooth)",
    "loop": "Seamless Loop",
    "hold": "Play Once + Hold Last Frame",
}


def slugify_clip_name(name: str) -> str:
    s = re.sub(r"[^a-z0-9_]+", "_", (name or "").strip().lower())
    s = re.sub(r"_+", "_", s).strip("_")
    return s[:48] or f"clip_{int(time.time())}"


def make_engine_id(name: str) -> str:
    slug = slugify_clip_name(name)
    if slug.startswith("clip_user_"):
        return slug
    return f"clip_user_{slug}"


def ensure_vault_dir() -> Path:
    USER_CLIPS_DIR.mkdir(parents=True, exist_ok=True)
    return USER_CLIPS_DIR


def load_user_clip_registry() -> dict[str, dict[str, Any]]:
    if not REGISTRY_PATH.exists():
        return {}
    try:
        data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_user_clip_registry(reg: dict[str, dict[str, Any]]) -> None:
    ensure_vault_dir()
    REGISTRY_PATH.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")


def save_user_clip(
    raw_bytes: bytes,
    orig_filename: str,
    engine_name: str,
    category: str = "General",
    default_line: str = "",
    play_mode: str = "pingpong",
) -> dict[str, Any]:
    """Save an uploaded video clip permanently and register as `clip_user_<slug>`."""
    ensure_vault_dir()
    suffix = Path(orig_filename or "clip.mp4").suffix.lower()
    if suffix not in (".mp4", ".webm", ".mov"):
        suffix = ".mp4"
    eid = make_engine_id(engine_name)
    out_file = USER_CLIPS_DIR / f"{eid}{suffix}"
    out_file.write_bytes(raw_bytes)
    rel_path = f"user_clips/{out_file.name}"

    reg = load_user_clip_registry()
    meta: dict[str, Any] = {
        "engine_id": eid,
        "display_name": (engine_name or eid).strip(),
        "category": category if category in CATEGORIES else "General",
        "default_line": (default_line or "").strip(),
        "play_mode": play_mode if play_mode in PLAY_MODES else "pingpong",
        "rel_path": rel_path,
        "size_kb": max(1, len(raw_bytes) // 1024),
        "orig_filename": orig_filename,
        "created_at": int(time.time()),
    }
    reg[eid] = meta
    save_user_clip_registry(reg)
    sync_user_clips_into_engine_registry()
    return meta


def list_user_clips() -> list[dict[str, Any]]:
    reg = load_user_clip_registry()
    items: list[dict[str, Any]] = []
    for eid, meta in reg.items():
        abs_p = ASSETS_DIR / str(meta.get("rel_path", ""))
        item = dict(meta)
        item["engine_id"] = eid
        item["abs_path"] = str(abs_p)
        item["exists"] = abs_p.exists()
        items.append(item)
    items.sort(key=lambda x: int(x.get("created_at", 0)), reverse=True)
    return items


def delete_user_clip(engine_id: str) -> bool:
    reg = load_user_clip_registry()
    meta = reg.pop(engine_id, None)
    if not meta:
        return False
    abs_p = ASSETS_DIR / str(meta.get("rel_path", ""))
    if abs_p.exists():
        try:
            abs_p.unlink()
        except Exception:
            pass
    save_user_clip_registry(reg)
    # Remove from live in-memory registries
    try:
        from . import engine_registry as _er
        _er.BLENDER_CLIP_ENGINES.pop(engine_id, None)
        if engine_id in _er.CORE_ENGINES:
            _er.CORE_ENGINES.remove(engine_id)
        if engine_id in _er.ALL_ENGINES:
            _er.ALL_ENGINES.remove(engine_id)
    except Exception:
        pass
    return True


def sync_user_clips_into_engine_registry() -> int:
    """Register every saved vault clip into CORE_ENGINES, ALL_ENGINES, and BLENDER_CLIP_ENGINES."""
    reg = load_user_clip_registry()
    added = 0
    try:
        from . import engine_registry as _er
        for eid, meta in reg.items():
            rel_p = str(meta.get("rel_path", ""))
            if not rel_p:
                continue
            abs_p = ASSETS_DIR / rel_p
            if not abs_p.exists():
                continue
            _er.BLENDER_CLIP_ENGINES[eid] = rel_p
            if eid not in _er.CORE_ENGINES:
                _er.CORE_ENGINES.append(eid)
                added += 1
            if eid not in _er.ALL_ENGINES:
                _er.ALL_ENGINES.append(eid)
    except Exception:
        pass
    return added
