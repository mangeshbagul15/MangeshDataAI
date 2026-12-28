"""Self-Contained Per-Beat Blender 5.3 3D Clip Chat & Live Progress Engine.

Lets the user do MULTI-TURN chat tweaks ("toy_vinyl kar", "14 parcels", "slow motion",
"felt_wool + 80 frames", etc.) DIRECTLY inside MangeshDataAI Local UI with live
progress feedback and instant `st.video()` playback — zero switching to the IDE!
"""
from __future__ import annotations

import json
import re
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Callable

from backend.blender_bridge import BLENDER_ENGINES_DIR, find_blender_exe
from backend.clay_dioramas import enrich_diorama_data
from backend.config import PROJECTS_DIR
from backend.craft_materials import CRAFT_MATERIALS, DEFAULT_CRAFT_MATERIAL

DEFAULT_CLIP_CFG: dict[str, Any] = {
    "material": DEFAULT_CRAFT_MATERIAL,
    "parcel_count": 8,
    "frames": 60,
    "fps": 24,
    "width": 540,
    "height": 960,
}


def parse_clip_instruction(instruction: str, current_cfg: dict[str, Any] | None = None) -> tuple[dict[str, Any], list[str]]:
    """Parse a natural Hinglish/Marathi/English tweak into concrete Blender 5.3 parameters."""
    cfg = dict(DEFAULT_CLIP_CFG)
    if current_cfg:
        cfg.update({k: v for k, v in current_cfg.items() if v is not None})

    low = (instruction or "").lower().strip()
    changes: list[str] = []

    # Material detection
    mat_aliases = {
        "toy_vinyl": ("toy_vinyl", "toy vinyl", "vinyl", "glossy", "shiny", "plastic"),
        "felt_wool": ("felt_wool", "felt wool", "felt", "wool", "yarn", "soft"),
        "wood_montessori": ("wood_montessori", "wood", "wooden", "montessori"),
        "papercraft": ("papercraft", "paper", "cardstock", "origami"),
        "clay_plasticine": ("clay_plasticine", "plasticine", "matte clay", "clay"),
    }
    for mkey, words in mat_aliases.items():
        if any(w in low for w in words):
            if cfg["material"] != mkey:
                changes.append(f"material: `{cfg['material']}` → **`{mkey}`**")
                cfg["material"] = mkey
            break

    # Parcel count (e.g. "12 parcels", "parcels 14", "15 boxes", "jyast")
    m_num = re.search(r"\b(\d{1,2})\s*(?:parcel|parcels|box|boxes|cube|cubes|block|blocks|item|items)\b", low)
    if not m_num:
        m_num = re.search(r"(?:parcel|parcels|box|boxes|cube|cubes|count)\D{0,6}(\d{1,2})\b", low)
    if m_num:
        n = max(3, min(18, int(m_num.group(1))))
        if n != cfg["parcel_count"]:
            changes.append(f"parcels: `{cfg['parcel_count']}` → **`{n}`**")
            cfg["parcel_count"] = n
    elif any(k in low for k in ("more parcel", "jyast", "jast", "extra parcel", "adhik")):
        n = min(18, int(cfg["parcel_count"]) + 4)
        changes.append(f"parcels: `{cfg['parcel_count']}` → **`{n}`**")
        cfg["parcel_count"] = n
    elif any(k in low for k in ("fewer", "kami", "less parcel")):
        n = max(3, int(cfg["parcel_count"]) - 3)
        changes.append(f"parcels: `{cfg['parcel_count']}` → **`{n}`**")
        cfg["parcel_count"] = n

    # Speed / FPS / duration
    if any(k in low for k in ("fast", "speed", "jaldi", "quick", "vega")):
        cfg["fps"] = 30
        cfg["frames"] = 48
        changes.append("speed: **FAST** (`48f @ 30fps`)")
    elif any(k in low for k in ("slow", "halu", "smooth", "long", "motha", "deep", "lamba")):
        cfg["fps"] = 24
        cfg["frames"] = 90
        changes.append("speed/length: **SMOOTH & LONGER** (`90f @ 24fps`, ~3.8s)")

    # Resolution
    if any(k in low for k in ("hd", "1080", "high", "sharp", "clear")):
        cfg["width"], cfg["height"] = 720, 1280
        changes.append("quality: **HD `720×1280`**")

    if not changes:
        changes.append(f"re-rendered with **`{cfg['material']}`** (`{cfg['parcel_count']}` parcels, `{cfg['frames']}f @ {cfg['fps']}fps`)")

    return cfg, changes


def pick_blender_script(beat_text: str, instruction: str = "") -> tuple[str, str]:
    """Choose the exact Blender 5.3 3D script matching THIS beat's narration & prompt."""
    low = f"{beat_text} {instruction}".lower()
    if any(k in low for k in ("kafka", "queue", "message", "stream", "streaming", "event", "broker", "producer", "consumer", "rabbitmq", "sqs", "kinesis", "pubsub")):
        return "kafka_conveyor_3d.py", "kafka_clay"
    if any(k in low for k in ("skew", "salt", "salting", "hotspot", "hot key", "rebalance", "load balanc", "shard", "sharding", "oom", "worker")):
        return "skew_slide_3d.py", "spark_skew_clay"
    if any(k in low for k in ("zero trust", "waf", "firewall", "ddos", "hacker", "attack", "security", "iam", "oauth", "jwt", "tls", "encrypt", "vault", "shield", "vpc")):
        return "security_dome_3d.py", "zero_trust_clay"
    return "enterprise_pipeline_3d.py", "oracle_aws_sf_l0_l1_l2_3d"


def render_beat_clip_live(
    project_id: str,
    beat: dict[str, Any],
    instruction: str,
    progress_cb: Callable[[int, str], None] | None = None,
) -> dict[str, Any]:
    """Render a fresh Blender 5.3 3D MP4 for a beat with live progress callbacks."""
    def _emit(pct: int, msg: str) -> None:
        if progress_cb:
            progress_cb(pct, msg)

    exe = find_blender_exe()
    if not exe:
        return {"ok": False, "error": "Blender 5.3 not found on this machine (Local only)."}

    script_name, scene_key = pick_blender_script(
        f"{beat.get('label', '')} {beat.get('spoken_text', '')}",
        instruction,
    )
    script = BLENDER_ENGINES_DIR / script_name
    if not script.exists():
        return {"ok": False, "error": f"Missing Blender script: {script}"}

    bid = beat.get("id", "b1")
    cur_cfg = (beat.get("data") or {}).get("blender_cfg") or {}
    new_cfg, changes = parse_clip_instruction(instruction, cur_cfg)
    changes.insert(0, f"3D scene: **`{script_name}`**")

    out_dir = PROJECTS_DIR / project_id
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = int(time.time())
    out_mp4 = out_dir / f"{bid}_{scene_key}_{new_cfg['material']}_{ts}.mp4"
    new_cfg["output_mp4"] = str(out_mp4)

    _emit(8, f"Selected {script_name} ({new_cfg['material']}, {new_cfg['parcel_count']} parcels)...")
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(new_cfg, tf)
        cfg_file = Path(tf.name)

    try:
        proc = subprocess.Popen(
            [exe, "--background", "--python", str(script), "--", "--config", str(cfg_file)],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        total_f = max(1, int(new_cfg["frames"]))
        last_pct = 12
        for line in proc.stdout or []:
            if "Fra:" in line:
                m = re.search(r"Fra:(\d+)", line)
                if m:
                    fnum = int(m.group(1))
                    pct = min(88, 12 + int((fnum / total_f) * 76))
                    if pct > last_pct:
                        last_pct = pct
                        _emit(pct, f"Blender 5.3 rendering frame {fnum}/{total_f}...")
            elif "MP4_SAVED:" in line:
                _emit(96, "FFmpeg H.264 encode complete!")
        proc.wait()
        if not out_mp4.exists():
            return {"ok": False, "error": "Blender did not produce an MP4 file."}
    finally:
        cfg_file.unlink(missing_ok=True)

    # Attach directly to the beat
    beat["engine"] = "toy_clay_diorama_sim"
    data = enrich_diorama_data(beat.get("label", ""), beat.get("spoken_text", ""), beat.get("data"))
    data["video_uri"] = out_mp4.resolve().as_uri()
    data["has_real_video"] = True
    data["material"] = new_cfg["material"]
    data["blender_cfg"] = {k: v for k, v in new_cfg.items() if k != "output_mp4"}
    beat["data"] = data

    # Append multi-turn chat log right on this beat!
    hist = beat.setdefault("clip_chat", [])
    hist.append({"role": "user", "text": instruction.strip() or f"Render {new_cfg['material']}"})
    hist.append({
        "role": "assistant",
        "text": f"✅ Rendered **`{out_mp4.name}`** ({out_mp4.stat().st_size // 1024} KB) — " + " • ".join(changes),
    })

    _emit(100, f"Done! Attached {out_mp4.name} ({out_mp4.stat().st_size // 1024} KB)")
    return {"ok": True, "mp4": str(out_mp4), "size_kb": out_mp4.stat().st_size // 1024, "changes": changes, "cfg": new_cfg}
