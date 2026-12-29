"""Render any (or all) of the 7 vivid Data Warehouse Blender 5.3 clay robot beats
as TRANSPARENT RGBA VP9 WebM clips (yuva420p) for live MangeshDataAI Palette Mode!

Usage:
  blender --background --python render_dw_robot_transparent.py -- --beat b1
  blender --background --python render_dw_robot_transparent.py -- --beat all
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

BEATS = {
    "b1": ("dw_beat1_data_pile_3d.py", "dw_b1_pile.webm"),
    "b2": ("dw_beat2_data_sources_3d.py", "dw_b2_sources.webm"),
    "b3": ("dw_beat3_etl_process_3d.py", "dw_b3_etl.webm"),
    "b4": ("dw_beat4_warehouse_cutaway_3d.py", "dw_b4_cutaway.webm"),
    "b5": ("dw_beat5_oltp_vs_olap_3d.py", "dw_b5_oltp_olap.webm"),
    "b6": ("dw_beat6_cloud_warehouse_3d.py", "dw_b6_cloud.webm"),
    "b7": ("dw_beat7_business_growth_3d.py", "dw_b7_growth.webm"),
}

ENG_DIR = Path(r"C:\MageshDataAI\blender_engines")
OUT_DIR = Path(r"C:\MageshDataAI\assets\clay_dioramas\dw_robot")
OUT_DIR.mkdir(parents=True, exist_ok=True)

argv = sys.argv
uargs = argv[argv.index("--") + 1:] if "--" in argv else []
sel = uargs[uargs.index("--beat") + 1] if "--beat" in uargs else "b1"
w = int(uargs[uargs.index("--w") + 1]) if "--w" in uargs else 720
h = int(uargs[uargs.index("--h") + 1]) if "--h" in uargs else 1280
fps = int(uargs[uargs.index("--fps") + 1]) if "--fps" in uargs else 24
dur = float(uargs[uargs.index("--duration") + 1]) if "--duration" in uargs else 6.5

targets = list(BEATS.keys()) if sel == "all" else [sel]

for b_key in targets:
    py_name, webm_name = BEATS[b_key]
    py_path = ENG_DIR / py_name
    out_webm = OUT_DIR / webm_name
    print(f"=== TRANSPARENT RENDER {b_key}: {py_name} -> {out_webm.name} ({w}x{h} @ {fps}fps, {dur}s) ===", flush=True)

    src = py_path.read_text(encoding="utf-8")
    # Split right before the final animation render so we control RGBA VP9 WebM encoding directly!
    head = src.split("bpy.ops.render.render(animation=True)")[0]

    # Inject config via temporary JSON file
    cfg_file = Path(tempfile.gettempdir()) / f"dw_tr_{b_key}.json"
    cfg_file.write_text(json.dumps({
        "output_mp4": str(out_webm),
        "width": w,
        "height": h,
        "fps": fps,
        "duration": dur,
        "transparent": True,
    }), encoding="utf-8")

    saved_argv = sys.argv
    sys.argv = ["blender", "--", "--config", str(cfg_file)]
    ns: dict = {}
    exec(compile(head, str(py_path), "exec"), ns)
    sys.argv = saved_argv

    import bpy
    import shutil
    scene = bpy.context.scene
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    tmp_dir: Path = ns["tmp_dir"]

    bpy.ops.render.render(animation=True)

    # Encode RGBA PNG sequence -> crisp VP9+alpha WebM (yuva420p) with vivid color grade!
    # Apply eq ONLY to RGB channels (alpha channel stays untouched via alphamerge!)
    vf = (
        "[0:v]split[rgb][a];"
        "[rgb]format=rgb24,eq=saturation=1.42:contrast=1.12:gamma=0.92,format=yuv420p[rgbg];"
        "[a]alphaextract,format=gray[am];"
        "[rgbg][am]alphamerge,format=yuva420p[vout]"
    )
    subprocess.run([
        "ffmpeg", "-y", "-framerate", str(fps),
        "-i", str(tmp_dir / "f_%04d.png"),
        "-filter_complex", vf, "-map", "[vout]",
        "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p",
        "-b:v", "1400k", "-crf", "26", "-deadline", "good", "-cpu-used", "3",
        "-auto-alt-ref", "0", "-an",
        str(out_webm),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    shutil.rmtree(tmp_dir, ignore_errors=True)
    cfg_file.unlink(missing_ok=True)
    print(f"TR_WEBM_OK {b_key}: {out_webm} ({out_webm.stat().st_size:,} bytes)", flush=True)
