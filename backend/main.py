"""FastAPI server for MangeshDataAI — ClayReel Studio."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .config import (
    ASSETS_DIR,
    AVAILABLE_VOICES,
    CAPTURES_DIR,
    CLAY_DIR,
    DEFAULT_VOICE,
    ENGINES_DIR,
    HISTORY_FILE,
    LOGOS_DIR,
    MOOD_PALETTES,
    OUTPUTS_DIR,
    PROJECTS_DIR,
    UI_DIR,
)
from .planner import create_project_plan, load_json, save_json
from .renderer import capture_public_portal, render_project_mp4
from .tts import generate_tts

app = FastAPI(title="MangeshDataAI — ClayReel Studio")

app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="assets")
app.mount("/outputs", StaticFiles(directory=str(OUTPUTS_DIR)), name="outputs")
app.mount("/engines", StaticFiles(directory=str(ENGINES_DIR)), name="engines")
app.mount("/projects", StaticFiles(directory=str(PROJECTS_DIR)), name="projects")


class PlanRequest(BaseModel):
    topic: str
    prewritten_script: str = ""
    duration_mode: str = "ai_decide"
    manual_duration: int = 42
    voice: str = DEFAULT_VOICE
    speed: float = 1.0
    karaoke_style: str = "pill"
    palette: str | None = None
    use_ai: bool = False


class TTSRequest(BaseModel):
    project_id: str | None = None
    text: str
    voice: str = DEFAULT_VOICE
    speed: float = 1.0


class RenderRequest(BaseModel):
    project: dict[str, Any]
    fps: int = 15


class CaptureRequest(BaseModel):
    url: str


class SaveProjectRequest(BaseModel):
    project: dict[str, Any]


@app.get("/", response_class=HTMLResponse)
def serve_ui():
    index = UI_DIR / "index.html"
    if not index.exists():
        return HTMLResponse("<h1>studio_ui/index.html missing</h1>", status_code=404)
    return HTMLResponse(index.read_text(encoding="utf-8"))


@app.get("/api/meta")
def get_meta():
    return {
        "app": "MangeshDataAI — ClayReel Studio",
        "palettes": MOOD_PALETTES,
        "voices": AVAILABLE_VOICES,
        "default_voice": DEFAULT_VOICE,
        "history": load_json(HISTORY_FILE, {}),
        "engines": [
            "vertical_stack",
            "fork_join",
            "s_curve",
            "fan_out",
            "swimlane",
            "horizontal_pan",
            "sql_table_sim",
            "code_sql",
            "code_python",
            "data_table",
            "json_tree",
            "diff_compare",
            "terminal_error",
            "metric_duel",
            "portal_walkthrough",
            "sequence",
            "er_schema",
            "dag_graph",
            "state_machine",
            "query_plan",
            "cluster_shards",
            "medallion_stack",
            "recon_gate",
            "lineage_map",
            "vpc_network",
            "agent_loop",
            "cache_miss",
            "kafka_partitions",
            "scd_type2",
            "window_func",
            "btree_index",
            "dns_lookup",
            "rag_pipeline",
            "cqrs_pattern",
            "circuit_breaker",
            "consistent_hashing",
            "bloom_filter",
            "iceberg_snapshot",
            "zero_downtime_deploy",
            "mcp_architecture",
            "vector_search",
            "saga_pattern",
            "multi_agent_crew",
            "viral_hook",
            "cta_outro",
            "rate_limiter",
            "cdc_log",
            "checklist_rules",
            "flowchart",
            "git_flow",
            "timeline_race",
            "load_balancer",
        ],
    }


@app.get("/api/assets")
def get_assets():
    logos = load_json(LOGOS_DIR / "catalog.json", {})
    clay = load_json(CLAY_DIR / "catalog.json", {})
    captures = [p.name for p in CAPTURES_DIR.iterdir() if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".mp4", ".webm")]
    return {"logos": logos, "clay": clay, "captures": sorted(captures)}


@app.post("/api/plan")
def api_plan(req: PlanRequest):
    if not req.topic.strip():
        raise HTTPException(status_code=400, detail="Topic is required")
    project = create_project_plan(
        topic=req.topic.strip(),
        prewritten_script=req.prewritten_script.strip(),
        duration_mode=req.duration_mode,
        manual_duration=req.manual_duration,
        voice=req.voice,
        speed=req.speed,
        karaoke_style=req.karaoke_style,
        palette=req.palette,
        use_ai=req.use_ai,
    )
    proj_dir = PROJECTS_DIR / project["id"]
    proj_dir.mkdir(parents=True, exist_ok=True)
    save_json(proj_dir / "project.json", project)
    return project


@app.post("/api/tts")
def api_tts(req: TTSRequest):
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Text is required")
    pid = req.project_id or "preview"
    proj_dir = PROJECTS_DIR / pid
    proj_dir.mkdir(parents=True, exist_ok=True)
    out_mp3 = proj_dir / "audio.mp3"
    result = generate_tts(req.text.strip(), out_mp3, voice=req.voice, speed=req.speed)
    save_json(proj_dir / "timestamps.json", result)

    # Update saved project timestamps if present
    proj_file = proj_dir / "project.json"
    if proj_file.exists():
        proj = load_json(proj_file, {})
        proj["words"] = result["words"]
        proj["audio_url"] = f"/projects/{pid}/audio.mp3"
        proj["target_duration"] = result["duration"]
        # Re-scale beat boundaries proportionally to real audio duration
        beats = proj.get("beats", [])
        old_total = sum(float(b.get("duration", 1)) for b in beats) or 1.0
        cursor = 0.0
        for b in beats:
            ratio = float(b.get("duration", 1)) / old_total
            dur = result["duration"] * ratio
            b["start"] = round(cursor, 2)
            b["end"] = round(cursor + dur, 2)
            cursor += dur
        save_json(proj_file, proj)
        result["project"] = proj

    result["audio_url"] = f"/projects/{pid}/audio.mp3"
    return result


@app.post("/api/capture-url")
def api_capture_url(req: CaptureRequest):
    url = req.url.strip()
    if not (url.startswith("http://") or url.startswith("https://")):
        raise HTTPException(status_code=400, detail="URL must start with http:// or https://")
    try:
        return capture_public_portal(url)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/upload-capture")
async def api_upload_capture(file: UploadFile = File(...)):
    safe_name = Path(file.filename or "capture.png").name
    dest = CAPTURES_DIR / safe_name
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    preview_file = safe_name
    if dest.suffix.lower() in (".mp4", ".webm"):
        frame_name = dest.stem + "_frame.png"
        frame_dest = CAPTURES_DIR / frame_name
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(dest), "-frames:v", "1", str(frame_dest)],
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            preview_file = frame_name
        except Exception:
            pass

    return {"file": preview_file, "raw_file": safe_name, "url": f"/assets/captures/{preview_file}"}


@app.post("/api/save-project")
def api_save_project(req: SaveProjectRequest):
    project = req.project
    pid = project.get("id")
    if not pid:
        raise HTTPException(status_code=400, detail="Missing project.id")
    # Refresh combined script from beats
    if project.get("beats"):
        project["full_script"] = " ".join(b.get("spoken_text", "") for b in project["beats"]).strip()
    proj_dir = PROJECTS_DIR / pid
    proj_dir.mkdir(parents=True, exist_ok=True)
    save_json(proj_dir / "project.json", project)
    return {"saved": True, "project": project}


@app.post("/api/render")
def api_render(req: RenderRequest):
    project = req.project
    pid = project.get("id")
    if not pid:
        raise HTTPException(status_code=400, detail="Missing project.id")
    proj_dir = PROJECTS_DIR / pid
    proj_dir.mkdir(parents=True, exist_ok=True)
    save_json(proj_dir / "project.json", project)

    # Ensure TTS audio exists before final render
    audio_path = proj_dir / "audio.mp3"
    if not audio_path.exists() and project.get("full_script"):
        tts_res = generate_tts(
            project["full_script"],
            audio_path,
            voice=project.get("voice", DEFAULT_VOICE),
            speed=float(project.get("speed", 1.0)),
        )
        project["words"] = tts_res["words"]
        project["target_duration"] = tts_res["duration"]
        project["audio_url"] = f"/projects/{pid}/audio.mp3"

    fps = max(10, min(30, int(req.fps)))
    out_mp4 = render_project_mp4(project, fps=fps)
    project["output_url"] = f"/outputs/{out_mp4.name}"
    cover_name = f"{out_mp4.stem}_cover.png"
    project["cover_url"] = f"/outputs/{cover_name}"
    project["srt_url"] = f"/outputs/{out_mp4.stem}.srt"
    project["meta_url"] = f"/outputs/{out_mp4.stem}_meta.json"
    save_json(proj_dir / "project.json", project)
    return {
        "output_url": project["output_url"],
        "cover_url": project["cover_url"],
        "srt_url": project["srt_url"],
        "meta_url": project["meta_url"],
        "path": str(out_mp4),
        "project": project,
    }


@app.get("/api/projects/{project_id}")
def get_project(project_id: str):
    proj_file = PROJECTS_DIR / project_id / "project.json"
    if not proj_file.exists():
        raise HTTPException(status_code=404, detail="Project not found")
    return load_json(proj_file, {})


@app.get("/api/outputs/{filename}")
def download_output(filename: str):
    p = OUTPUTS_DIR / Path(filename).name
    if not p.exists():
        raise HTTPException(status_code=404, detail="Output not found")
    return FileResponse(str(p), media_type="video/mp4", filename=p.name)
