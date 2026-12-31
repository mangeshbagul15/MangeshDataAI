"""Persistent custom video clip vault (`clip_user_<slug>`) with Cloudflare R2 auto-sync.

Features:
- Smart Auto-Routing: Local disk (`assets/user_clips/`) + permanent Cloudflare R2 (`nanopro-reels`)
- Zero Duplicates: `sha256` content deduplication across uploads & devices
- Conflict-Free Sync: LWW (`updated_at`) registry merge + tombstone tracking so deleted clips never resurrect
- On-Demand Cloud Pull: Re-hydrates missing clips automatically on Cloud reboot/redeploy or new PC/Laptop!
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path
from typing import Any

from .config import ASSETS_DIR
from .r2_storage import get_r2_config, is_r2_configured, r2_delete, r2_get, r2_put

USER_CLIPS_DIR = ASSETS_DIR / "user_clips"
REGISTRY_PATH = USER_CLIPS_DIR / "registry.json"
R2_PREFIX = "mangeshdataai/user_clips"
R2_REGISTRY_KEY = f"{R2_PREFIX}/registry.json"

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
    "smart": "✨ Smart Auto (Slow-Mo + Alive Hold)",
    "pingpong": "0.75× Ping-Pong (Smooth)",
    "loop": "Seamless Loop",
    "hold": "Play Once + Hold Last Frame",
}

_CONTENT_TYPES = {
    ".mp4": "video/mp4",
    ".webm": "video/webm",
    ".mov": "video/quicktime",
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


def _r2_key_for_filename(filename: str) -> str:
    return f"{R2_PREFIX}/{filename}"


def _fetch_r2_registry() -> dict[str, dict[str, Any]]:
    raw = r2_get(R2_REGISTRY_KEY)
    if not raw:
        return {}
    try:
        data = json.loads(raw.decode("utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _push_r2_registry(reg: dict[str, dict[str, Any]]) -> bool:
    payload = json.dumps(reg, indent=2, ensure_ascii=False).encode("utf-8")
    return r2_put(R2_REGISTRY_KEY, payload, content_type="application/json")


def _merge_registries(
    local_reg: dict[str, dict[str, Any]],
    remote_reg: dict[str, dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Conflict-free Last-Write-Wins (updated_at) merge preserving delete tombstones."""
    merged: dict[str, dict[str, Any]] = {}
    all_keys = set(local_reg.keys()) | set(remote_reg.keys())
    for eid in all_keys:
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


def get_vault_storage_status() -> dict[str, Any]:
    cfg = get_r2_config()
    return {
        "r2_enabled": is_r2_configured(),
        "bucket": cfg["bucket"] if is_r2_configured() else "",
        "prefix": R2_PREFIX,
        "local_dir": str(USER_CLIPS_DIR),
    }


def save_user_clip(
    raw_bytes: bytes,
    orig_filename: str,
    engine_name: str,
    category: str = "General",
    default_line: str = "",
    play_mode: str = "smart",
) -> dict[str, Any]:
    """Save clip permanently to Local + Cloudflare R2 with sha256 zero-duplicate dedupe."""
    ensure_vault_dir()
    digest = hashlib.sha256(raw_bytes).hexdigest()
    reg = load_user_clip_registry()

    # Zero-duplicate guard: if identical clip bytes already exist (active, not deleted), return it cleanly!
    for ex_id, ex_meta in reg.items():
        if not ex_meta.get("deleted") and ex_meta.get("sha256") == digest:
            out = dict(ex_meta)
            out["engine_id"] = ex_id
            out["deduped"] = True
            return out

    suffix = Path(orig_filename or "clip.mp4").suffix.lower()
    if suffix not in _CONTENT_TYPES:
        suffix = ".mp4"
    eid = make_engine_id(engine_name)
    out_file = USER_CLIPS_DIR / f"{eid}{suffix}"
    out_file.write_bytes(raw_bytes)
    rel_path = f"user_clips/{out_file.name}"
    now_ts = int(time.time())

    # Auto-upload to Cloudflare R2 if configured
    r2_key = _r2_key_for_filename(out_file.name)
    r2_ok = False
    if is_r2_configured():
        r2_ok = r2_put(r2_key, raw_bytes, content_type=_CONTENT_TYPES.get(suffix, "video/mp4"))

    meta: dict[str, Any] = {
        "engine_id": eid,
        "display_name": (engine_name or eid).strip(),
        "category": category if category in CATEGORIES else "General",
        "default_line": (default_line or "").strip(),
        "play_mode": play_mode if play_mode in PLAY_MODES else "smart",
        "rel_path": rel_path,
        "r2_key": r2_key if r2_ok else "",
        "r2_synced": r2_ok,
        "sha256": digest,
        "size_kb": max(1, len(raw_bytes) // 1024),
        "orig_filename": orig_filename,
        "created_at": now_ts,
        "updated_at": now_ts,
        "deleted": False,
    }
    reg[eid] = meta
    if is_r2_configured():
        remote_reg = _fetch_r2_registry()
        merged = _merge_registries(reg, remote_reg)
        merged[eid] = meta
        save_user_clip_registry(merged)
        _push_r2_registry(merged)
    else:
        save_user_clip_registry(reg)
    sync_user_clips_into_engine_registry()
    return meta


def sync_vault_with_r2(download_missing: bool = True, upload_missing: bool = True) -> dict[str, int]:
    """Two-way conflict-free sync between Local Vault and Cloudflare R2."""
    stats = {"downloaded": 0, "uploaded": 0, "deleted": 0, "total": 0}
    if not is_r2_configured():
        return stats
    ensure_vault_dir()
    local_reg = load_user_clip_registry()
    remote_reg = _fetch_r2_registry()
    merged = _merge_registries(local_reg, remote_reg)

    changed_remote = False
    for eid, meta in list(merged.items()):
        rel_p = str(meta.get("rel_path", ""))
        if not rel_p:
            continue
        abs_p = ASSETS_DIR / rel_p
        fname = Path(rel_p).name
        r2_key = str(meta.get("r2_key") or _r2_key_for_filename(fname))

        if meta.get("deleted"):
            if abs_p.exists():
                try:
                    abs_p.unlink()
                    stats["deleted"] += 1
                except Exception:
                    pass
            continue

        # Download missing clip locally (e.g. Cloud reboot or fresh PC/Laptop)
        if download_missing and not abs_p.exists():
            raw = r2_get(r2_key)
            if raw:
                abs_p.parent.mkdir(parents=True, exist_ok=True)
                abs_p.write_bytes(raw)
                meta["r2_key"] = r2_key
                meta["r2_synced"] = True
                stats["downloaded"] += 1
        # Upload local-only clip to R2 (so Laptop/Cloud get it too!)
        elif upload_missing and abs_p.exists() and not meta.get("r2_synced"):
            suf = abs_p.suffix.lower()
            if r2_put(r2_key, abs_p.read_bytes(), content_type=_CONTENT_TYPES.get(suf, "video/mp4")):
                meta["r2_key"] = r2_key
                meta["r2_synced"] = True
                stats["uploaded"] += 1
                changed_remote = True

    save_user_clip_registry(merged)
    if changed_remote or merged != remote_reg:
        _push_r2_registry(merged)
    sync_user_clips_into_engine_registry()
    stats["total"] = sum(1 for m in merged.values() if not m.get("deleted"))
    return stats


def list_user_clips() -> list[dict[str, Any]]:
    reg = load_user_clip_registry()
    items: list[dict[str, Any]] = []
    for eid, meta in reg.items():
        if meta.get("deleted"):
            continue
        abs_p = ASSETS_DIR / str(meta.get("rel_path", ""))
        item = dict(meta)
        item["engine_id"] = eid
        item["abs_path"] = str(abs_p)
        item["exists"] = abs_p.exists()
        items.append(item)
    items.sort(key=lambda x: int(x.get("updated_at", x.get("created_at", 0))), reverse=True)
    return items


def update_user_clip_play_mode(engine_id: str, play_mode: str) -> bool:
    """Update a saved clip's play_mode locally and sync the merged registry to Cloudflare R2."""
    if play_mode not in PLAY_MODES:
        return False
    reg = load_user_clip_registry()
    meta = reg.get(engine_id)
    if not meta or meta.get("deleted"):
        return False
    if meta.get("play_mode") == play_mode:
        return False
    meta["play_mode"] = play_mode
    meta["updated_at"] = int(time.time())
    reg[engine_id] = meta
    if is_r2_configured():
        remote_reg = _fetch_r2_registry()
        merged = _merge_registries(reg, remote_reg)
        merged[engine_id] = meta
        save_user_clip_registry(merged)
        _push_r2_registry(merged)
    else:
        save_user_clip_registry(reg)
    sync_user_clips_into_engine_registry()
    return True


def delete_user_clip(engine_id: str) -> bool:
    reg = load_user_clip_registry()
    meta = reg.get(engine_id)
    if not meta:
        return False
    abs_p = ASSETS_DIR / str(meta.get("rel_path", ""))
    if abs_p.exists():
        try:
            abs_p.unlink()
        except Exception:
            pass
    # Delete object from R2 & write tombstone so other devices don't resurrect it!
    r2_key = str(meta.get("r2_key") or _r2_key_for_filename(abs_p.name))
    if is_r2_configured():
        r2_delete(r2_key)
    meta["deleted"] = True
    meta["r2_synced"] = False
    meta["updated_at"] = int(time.time())
    reg[engine_id] = meta
    save_user_clip_registry(reg)
    if is_r2_configured():
        _push_r2_registry(reg)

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


def ensure_user_clips_from_r2(engine_ids: list[str] | set[str]) -> int:
    """Auto-pull ONLY missing `clip_user_*` clips (and their R2 registry entries) before rendering.

    Zero network overhead when all requested clips already exist locally!
    """
    needed = {
        str(eid).strip()
        for eid in (engine_ids or [])
        if str(eid).strip().startswith("clip_user_")
    }
    if not needed:
        return 0
    local_reg = load_user_clip_registry()
    missing_locally: set[str] = set()
    for eid in needed:
        meta = local_reg.get(eid)
        if not meta or meta.get("deleted"):
            missing_locally.add(eid)
            continue
        rel_p = str(meta.get("rel_path", ""))
        if not rel_p or not (ASSETS_DIR / rel_p).exists():
            missing_locally.add(eid)
    if not missing_locally or not is_r2_configured():
        return 0

    ensure_vault_dir()
    remote_reg = _fetch_r2_registry()
    if not remote_reg:
        return 0
    merged = _merge_registries(local_reg, remote_reg)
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
        r2_key = str(meta.get("r2_key") or _r2_key_for_filename(Path(rel_p).name))
        raw = r2_get(r2_key)
        if raw:
            abs_p.parent.mkdir(parents=True, exist_ok=True)
            abs_p.write_bytes(raw)
            meta["r2_key"] = r2_key
            meta["r2_synced"] = True
            pulled += 1
    if pulled > 0 or merged != local_reg:
        save_user_clip_registry(merged)
    sync_user_clips_into_engine_registry()
    return pulled


def sync_user_clips_into_engine_registry() -> int:
    """Register every active saved vault clip into CORE_ENGINES, ALL_ENGINES, and BLENDER_CLIP_ENGINES."""
    reg = load_user_clip_registry()
    added = 0
    try:
        from . import engine_registry as _er
        for eid, meta in reg.items():
            if meta.get("deleted"):
                continue
            rel_p = str(meta.get("rel_path", ""))
            if not rel_p:
                continue
            abs_p = ASSETS_DIR / rel_p
            if not abs_p.exists() and is_r2_configured():
                # On-demand pull for Cloud reboot / new PC
                r2_key = str(meta.get("r2_key") or _r2_key_for_filename(Path(rel_p).name))
                raw = r2_get(r2_key)
                if raw:
                    abs_p.parent.mkdir(parents=True, exist_ok=True)
                    abs_p.write_bytes(raw)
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
