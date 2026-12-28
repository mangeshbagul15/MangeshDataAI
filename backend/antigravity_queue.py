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


def fulfill_queue_item(project_id: str, beat_id: str, video_path: str, approve: bool = True) -> bool:
    """Mark a queued beat done and attach the verified Blender 3D MP4 directly to project.json."""
    from pathlib import Path
    from backend.config import PROJECTS_DIR
    from backend.clay_dioramas import enrich_diorama_data

    vp = Path(video_path).resolve()
    if not vp.exists():
        return False

    items = load_queue()
    for it in items:
        if it.get("project_id") == project_id and it.get("beat_id") == beat_id and it.get("status") == "queued":
            it["status"] = "done"
            it["output_mp4"] = str(vp)
            it["updated_at"] = int(time.time())
    save_queue(items)

    pj = PROJECTS_DIR / project_id / "project.json"
    if pj.exists():
        proj = _read_json(pj, {})
        for b in proj.get("beats", []):
            if b.get("id") == beat_id:
                b["engine"] = "toy_clay_diorama_sim"
                data = enrich_diorama_data(proj.get("title", ""), b.get("spoken_text", ""), b.get("data"))
                data["video_uri"] = vp.as_uri()
                data["has_real_video"] = True
                b["data"] = data
                if approve:
                    b["approved"] = True
        _write_json(pj, proj)
        return True
    return False
