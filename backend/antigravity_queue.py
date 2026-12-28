"""Per-Beat Antigravity 3D Blender Clip Queue for MangeshDataAI (Local Studio).

Saves per-beat 3D clip requests to `data/antigravity_queue.json` so the user can
click `🚀 Send to Antigravity` right next to any beat's karaoke line, type
`"queue build kar"` in Antigravity, and receive a visually verified Blender 5.3
`.mp4` attached directly back to that beat in `project.json`.
"""
from __future__ import annotations

import json
import time
from typing import Any

from backend.config import DATA_DIR

QUEUE_FILE = DATA_DIR / "antigravity_queue.json"


def _read_json(path, default):
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        pass
    return default


def _write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def load_queue() -> list[dict[str, Any]]:
    raw = _read_json(QUEUE_FILE, [])
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict) and isinstance(raw.get("items"), list):
        return raw["items"]
    return []


def save_queue(items: list[dict[str, Any]]) -> None:
    _write_json(QUEUE_FILE, items)


def enqueue_beat(
    project_id: str,
    topic: str,
    beat_idx: int,
    beat: dict[str, Any],
    material: str,
    prompt: str,
) -> dict[str, Any]:
    """Queue (or update) a per-beat custom Blender 5.3 3D clip request."""
    items = load_queue()
    beat_id = beat.get("id") or f"b{beat_idx + 1}"
    entry = {
        "project_id": project_id,
        "topic": topic,
        "beat_idx": beat_idx,
        "beat_id": beat_id,
        "label": beat.get("label", f"Beat {beat_idx + 1}"),
        "karaoke": beat.get("spoken_text", ""),
        "duration": round(max(1.0, float(beat.get("end", 4)) - float(beat.get("start", 0))), 2),
        "material": material,
        "prompt": (prompt or "").strip() or beat.get("spoken_text", ""),
        "status": "queued",
        "output_mp4": None,
        "updated_at": int(time.time()),
    }
    replaced = False
    for i, it in enumerate(items):
        if it.get("project_id") == project_id and it.get("beat_id") == beat_id and it.get("status") == "queued":
            items[i] = entry
            replaced = True
            break
    if not replaced:
        items.append(entry)
    save_queue(items)
    return entry


def get_beat_status(project_id: str, beat_id: str) -> str | None:
    for it in reversed(load_queue()):
        if it.get("project_id") == project_id and it.get("beat_id") == beat_id:
            return it.get("status")
    return None


def pending_count() -> int:
    return sum(1 for it in load_queue() if it.get("status") == "queued")


def clear_done() -> None:
    items = [it for it in load_queue() if it.get("status") == "queued"]
    save_queue(items)
