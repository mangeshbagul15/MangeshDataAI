"""Toy-Clay 3D Diorama Library & Smart Matcher for MangeshDataAI.

Zero flat boxes: bundles handcrafted 9:16 stop-motion Toy-Clay 3D renders with
smooth progressive camera keyframes (zoom, pan, focus ring, floating callouts).
Works identically on Local Studio & Streamlit Community Cloud via base64 data URIs.
"""
from __future__ import annotations

import base64
from pathlib import Path
from typing import Any

from backend.config import ASSETS_DIR

DIORAMA_DIR = ASSETS_DIR / "clay_dioramas"
_URI_CACHE: dict[str, str] = {}

DIORAMA_SCENES: dict[str, dict[str, Any]] = {
    "kafka_clay": {
        "file": "kafka_clay.jpg",
        "title": "Kafka Streaming Conveyor",
        "keywords": ("kafka", "queue", "message", "stream", "streaming", "event", "broker", "producer", "consumer", "pubsub", "pub/sub", "rabbitmq", "sqs", "kinesis", "flink", "topic"),
        "keyframes": [
            {"scale": 1.85, "tx": 12, "ty": 22, "rx": 46, "ry": 44, "label": "📮 PRODUCER SENDS", "short": "PRODUCER", "color": "#FF6B57", "hx": 38, "hy": 20},
            {"scale": 1.80, "tx": -6, "ty": 2, "rx": 52, "ry": 47, "label": "📨 ORDERED PARTITIONS", "short": "KAFKA BELT", "color": "#FFD84D", "hx": 58, "hy": 49},
            {"scale": 1.86, "tx": -6, "ty": -22, "rx": 50, "ry": 50, "label": "🤖 3 PARALLEL CONSUMERS", "short": "CONSUMERS ✓", "color": "#5CE6BC", "hx": 52, "hy": 75},
        ],
    },
    "spark_skew_clay": {
        "file": "spark_skew_clay.jpg",
        "title": "Spark Data Skew & Salting",
        "keywords": ("skew", "salt", "salting", "spark", "pyspark", "oom", "hotspot", "hot key", "executor", "partition", "rebalance", "shuffle", "load balanc", "worker", "cluster"),
        "keyframes": [
            {"scale": 1.88, "tx": 4, "ty": -14, "rx": 48, "ry": 50, "label": "🥵 94% ON 1 WORKER!", "short": "HOT KEY PILE", "color": "#FF5A4E", "hx": 50, "hy": 22},
            {"scale": 1.82, "tx": -4, "ty": 6, "rx": 52, "ry": 48, "label": "🧂 ADD SALT (key + 0..3)", "short": "SALT SLIDE", "color": "#FFD84D", "hx": 54, "hy": 47},
            {"scale": 1.80, "tx": -20, "ty": -15, "rx": 54, "ry": 48, "label": "😊 25% EACH • 4× FASTER!", "short": "BALANCED ✓", "color": "#5CE6BC", "hx": 50, "hy": 75},
        ],
    },
    "zero_trust_clay": {
        "file": "zero_trust_clay.jpg",
        "title": "Zero-Trust Cloud Security",
        "keywords": ("zero trust", "waf", "firewall", "ddos", "vpc", "iam", "oauth", "jwt", "tls", "encrypt", "encrypted", "attack", "shield", "vault", "privatelink", "access control"),
        "keyframes": [
            {"scale": 1.82, "tx": 15, "ty": 12, "rx": 45, "ry": 43, "label": "⚡ WAF BLOCKS ATTACK", "short": "DDoS ✕", "color": "#FF5A4E", "hx": 28, "hy": 28},
            {"scale": 1.82, "tx": -17, "ty": 12, "rx": 55, "ry": 44, "label": "🚪 IAM VERIFIED DOOR", "short": "IAM ✓", "color": "#FFD84D", "hx": 76, "hy": 27},
            {"scale": 1.82, "tx": 0, "ty": -10, "rx": 50, "ry": 50, "label": "🔒 ENCRYPTED DB ✓", "short": "DB LOCKED ✓", "color": "#5CE6BC", "hx": 50, "hy": 74},
        ],
    },
    "data_pipeline_3d": {
        "file": "data_pipeline_3d.jpg",
        "title": "Devices → Conveyor → Snowflake Vault",
        "keywords": ("pipeline", "etl", "elt", "medallion", "bronze", "silver", "gold", "ingest", "ingestion", "lakehouse", "warehouse", "dwh", "snowflake", "bigquery", "redshift", "databricks", "airflow", "dbt", "glue"),
        "keyframes": [
            {"scale": 1.72, "tx": 14, "ty": 18, "rx": 46, "ry": 38, "label": "📱 PHONE & LAPTOP SEND", "short": "DEVICES", "color": "#38BDF8", "hx": 36, "hy": 26},
            {"scale": 1.78, "tx": -6, "ty": -4, "rx": 54, "ry": 52, "label": "⚙️ CONVEYOR + SERVERS", "short": "CONVEYOR", "color": "#FFD84D", "hx": 56, "hy": 52},
            {"scale": 1.82, "tx": -18, "ty": -22, "rx": 54, "ry": 56, "label": "❄️ SNOWFLAKE VAULT ✓", "short": "SNOWFLAKE ✓", "color": "#5CE6BC", "hx": 72, "hy": 78},
        ],
    },
    "oracle_aws_sf_l0_l1_l2_3d": {
        "file": "data_pipeline_3d.jpg",
        "title": "Oracle → AWS (DMS/Lambda/Glue) → Snowflake L0/L1/L2 → Report",
        "keywords": ("oracle", "dms", "eod", "bod", "sod", "l0", "l1", "l2", "report", "migration", "migrate"),
        "material": "clay_plasticine",
        "keyframes": [
            {"scale": 1.65, "tx": 8, "ty": 14, "rx": 42, "ry": 36, "label": "🔴 ORACLE SOURCE DB", "short": "ORACLE", "color": "#FF6B57", "hx": 42, "hy": 34},
            {"scale": 1.68, "tx": -14, "ty": 2, "rx": 58, "ry": 48, "label": "🟠 AWS DMS • LAMBDA • GLUE", "short": "AWS HUB", "color": "#FFD84D", "hx": 68, "hy": 48},
            {"scale": 1.72, "tx": 12, "ty": -14, "rx": 36, "ry": 56, "label": "❄️ SNOWFLAKE L0 → L1 → L2", "short": "L0/L1/L2", "color": "#38BDF8", "hx": 30, "hy": 58},
            {"scale": 1.68, "tx": -8, "ty": -22, "rx": 56, "ry": 64, "label": "📊 LIVE BI REPORT ✓", "short": "REPORT ✓", "color": "#5CE6BC", "hx": 60, "hy": 72},
        ],
    },
    "cloud_security_devices": {
        "file": "cloud_security_devices.jpg",
        "title": "Hacker Laptop vs Shield & DB Racks",
        "keywords": ("hacker", "cyber", "ddos", "laptop", "phone", "malware", "breach", "exploit", "phishing", "intrusion", "bot", "rate limit", "sql injection", "sqli"),
        "keyframes": [
            {"scale": 1.80, "tx": 18, "ty": 14, "rx": 42, "ry": 42, "label": "💻 HACKER ATTACKS", "short": "ATTACK ✕", "color": "#FF5A4E", "hx": 26, "hy": 31},
            {"scale": 1.82, "tx": -16, "ty": 12, "rx": 54, "ry": 44, "label": "🔑 VALID USER KEY", "short": "AUTH KEY ✓", "color": "#5CE6BC", "hx": 74, "hy": 36},
            {"scale": 1.78, "tx": 0, "ty": -18, "rx": 50, "ry": 54, "label": "🖥️ SERVERS & DB SAFE ✓", "short": "DB SAFE ✓", "color": "#FFD84D", "hx": 50, "hy": 74},
        ],
    },
}


def match_diorama_key(text: str, min_score: int = 2) -> str | None:
    """Return a Toy-Clay 3D diorama ONLY when the topic clearly describes that scenario.

    Avoids naive single-word hijacks (e.g. 'report' alone will NOT trigger Oracle->AWS->Snowflake).
    Multi-word phrases score 2; single domain keywords score 1 and need >=2 matching signals.
    """
    import re
    low = (text or "").lower()
    best_key = None
    best_score = 0
    for key, meta in DIORAMA_SCENES.items():
        score = 0
        for kw in meta["keywords"]:
            if " " in kw:
                if kw in low:
                    score += 2
            elif re.search(rf"\b{re.escape(kw)}\b", low):
                score += 1
        if score > best_score:
            best_score = score
            best_key = key
    return best_key if best_score >= min_score else None


def get_diorama_video_path(scene_key: str) -> Path | None:
    """Return a real animated 3D clay MP4/WebM path if present for this scene."""
    for ext in (".mp4", ".webm"):
        candidate = DIORAMA_DIR / f"{scene_key}{ext}"
        if candidate.exists() and candidate.stat().st_size > 10_000:
            return candidate
    return None


def get_diorama_data_uri(scene_key: str) -> str:
    """Load and base64-cache a bundled Toy-Clay 3D JPG for self-contained rendering."""
    if scene_key in _URI_CACHE:
        return _URI_CACHE[scene_key]
    meta = DIORAMA_SCENES.get(scene_key) or DIORAMA_SCENES["data_pipeline_3d"]
    path = DIORAMA_DIR / meta["file"]
    if not path.exists():
        return ""
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    uri = f"data:image/jpeg;base64,{b64}"
    _URI_CACHE[scene_key] = uri
    return uri


def enrich_diorama_data(topic: str, beat_text: str, data: dict[str, Any] | None) -> dict[str, Any]:
    """Ensure a toy_clay_diorama_sim beat always has a real base64 3D image + camera keyframes."""
    out = dict(data or {})
    scene_key = out.get("scene_key")
    if scene_key not in DIORAMA_SCENES:
        scene_key = match_diorama_key(f"{topic} {beat_text}") or "data_pipeline_3d"
    meta = DIORAMA_SCENES[scene_key]
    out["scene_key"] = scene_key
    vid_path = get_diorama_video_path(scene_key)
    if vid_path and not out.get("video_uri"):
        out["video_uri"] = vid_path.resolve().as_uri()
        out["has_real_video"] = True
    if not out.get("image_uri"):
        out["image_uri"] = get_diorama_data_uri(scene_key)
    if not out.get("keyframes"):
        out["keyframes"] = meta["keyframes"]
    out.setdefault("tag", meta["title"].upper())
    return out
