"""Blender 5.3 Craft Engine Registry & Headless Bridge for MangeshDataAI.

Maps enterprise Data Engineering topics (Oracle -> AWS -> Snowflake L0/L1/L2 -> Report,
EOD/BOD/SOD, ETL/ELT, CI/CD, Data Migration, Latency Management, Data Lake/DWH)
to reusable Blender 5.3 Python (`bpy`) 3D moving engines across all 6 tactile craft styles.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from backend.config import ASSETS_DIR, BASE_DIR
from backend.craft_materials import CRAFT_MATERIALS, DEFAULT_CRAFT_MATERIAL

BLENDER_ENGINES_DIR = BASE_DIR / "blender_engines"
DIORAMA_DIR = ASSETS_DIR / "clay_dioramas"

BLENDER_EXE_CANDIDATES = (
    r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender 4.3\blender.exe",
)

# 10 Enterprise 3D Craft Engine Specs (with supportive stage.js sub-engines!)
BLENDER_CRAFT_ENGINES: dict[str, dict[str, Any]] = {
    "oracle_aws_sf_l0_l1_l2_3d": {
        "script": "enterprise_pipeline_3d.py",
        "title": "Oracle → AWS (DMS/Lambda/Glue) → Snowflake L0/L1/L2 → Report",
        "keywords": ("oracle", "dms", "lambda", "glue", "snowflake", "l0", "l1", "l2", "report", "migration"),
        "default_material": "clay_plasticine",
        "sub_engines": ["arrow_pipeline_trace_sim", "medallion_stack", "data_table"],
    },
    "eod_bod_sod_batch_3d": {
        "script": "enterprise_pipeline_3d.py",
        "title": "BOD / SOD / EOD Batch Pipeline Scheduler",
        "keywords": ("eod", "bod", "sod", "end of day", "start of day", "batch", "schedule", "cron", "airflow"),
        "default_material": "wood_montessori",
        "sub_engines": ["timeline_race", "dag_graph", "checklist_rules"],
    },
    "etl_elt_transform_3d": {
        "script": "enterprise_pipeline_3d.py",
        "title": "ETL vs ELT Craft Pipeline Flow",
        "keywords": ("etl", "elt", "transform", "dbt", "pyspark", "spark", "warehouse"),
        "default_material": "toy_vinyl",
        "sub_engines": ["elt_pipeline_sim", "split_race_sim", "code_sql"],
    },
    "cicd_release_pipe_3d": {
        "script": "enterprise_pipeline_3d.py",
        "title": "CI/CD Automated Release Conveyor",
        "keywords": ("cicd", "ci/cd", "deploy", "canary", "github", "docker", "kubernetes", "release"),
        "default_material": "papercraft",
        "sub_engines": ["zero_downtime_deploy", "checklist_rules", "diff_compare"],
    },
    "data_migration_craft_3d": {
        "script": "enterprise_pipeline_3d.py",
        "title": "Zero-Downtime Data Migration Sync",
        "keywords": ("migration", "migrate", "cdc", "cutover", "dual write", "reconcile", "recon"),
        "default_material": "clay",
        "sub_engines": ["ledger_match_sim", "recon_gate", "snapshot_time_strip_sim"],
    },
    "latency_manage_craft_3d": {
        "script": "enterprise_pipeline_3d.py",
        "title": "Latency Management & Hot Cache Flow",
        "keywords": ("latency", "p99", "fast", "slow", "cache", "redis", "timeout", "sla", "throughput"),
        "default_material": "toy_vinyl",
        "sub_engines": ["memory_box_sim", "split_race_sim", "metric_duel"],
    },
    "datalake_warehouse_craft_3d": {
        "script": "enterprise_pipeline_3d.py",
        "title": "Data Lake → Data Warehouse Craft Layers",
        "keywords": ("data lake", "datalake", "lakehouse", "iceberg", "delta", "parquet", "dwh", "s3"),
        "default_material": "felt_wool",
        "sub_engines": ["lakehouse_intro", "iceberg_snapshot", "schema_evolution"],
    },
}


def find_blender_exe() -> str | None:
    which = shutil.which("blender")
    if which:
        return which
    for p in BLENDER_EXE_CANDIDATES:
        if Path(p).exists():
            return p
    return None


def match_blender_engine(topic: str) -> str | None:
    low = (topic or "").lower()
    best, score = None, 0
    for key, spec in BLENDER_CRAFT_ENGINES.items():
        s = sum(2 if " " in kw else 1 for kw in spec["keywords"] if kw in low)
        if s > score:
            best, score = key, s
    return best if score > 0 else None


def render_blender_clip(
    engine_key: str,
    material: str | None = None,
    output_mp4: Path | None = None,
    preview_dir: Path | None = None,
    width: int = 540,
    height: int = 960,
    frames: int = 60,
    fps: int = 24,
) -> Path | None:
    """Invoke Blender 5.3 headless to render a reusable 3D craft animation clip."""
    exe = find_blender_exe()
    spec = BLENDER_CRAFT_ENGINES.get(engine_key)
    if not exe or not spec:
        return None
    script = BLENDER_ENGINES_DIR / spec["script"]
    if not script.exists():
        return None
    mat = material if material in CRAFT_MATERIALS else spec.get("default_material", DEFAULT_CRAFT_MATERIAL)
    out = output_mp4 or (DIORAMA_DIR / f"{engine_key}.mp4")

    cfg = {
        "material": mat,
        "output_mp4": str(out),
        "preview_dir": str(preview_dir) if preview_dir else "",
        "width": width,
        "height": height,
        "frames": frames,
        "fps": fps,
    }
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(cfg, tf)
        cfg_file = Path(tf.name)
    try:
        subprocess.run(
            [exe, "--background", "--python", str(script), "--", "--config", str(cfg_file)],
            check=True,
        )
        return out if out.exists() else None
    finally:
        cfg_file.unlink(missing_ok=True)
