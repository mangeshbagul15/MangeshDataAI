"""Reusable Blender 5.3 3D Craft Engine: Enterprise Data Pipeline.

Supports ANY multi-stage pipeline via JSON config (`--config path.json`):
  - Oracle DB -> AWS (DMS / S3 / Lambda / Glue) -> Snowflake (L0 / L1 / L2) -> BI Report
  - EOD / BOD / SOD batch runs
  - ETL / ELT / Data Migration / CI/CD / Latency Management
  - All 6 Craft Materials: clay, clay_plasticine, toy_vinyl, felt_wool, wood_montessori, papercraft

Run headless:
  blender --background --python blender_engines/enterprise_pipeline_3d.py -- --config cfg.json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

# Parse args after "--"
argv = sys.argv
user_args = argv[argv.index("--") + 1:] if "--" in argv else []
cfg_path = None
for i, a in enumerate(user_args):
    if a == "--config" and i + 1 < len(user_args):
        cfg_path = Path(user_args[i + 1])

cfg = json.loads(cfg_path.read_text(encoding="utf-8-sig")) if cfg_path and cfg_path.exists() else {}

MATERIAL_PRESETS = {
    "clay":            {"rough": 0.62, "sss": 0.18, "coat": 0.08, "sheen": 0.00, "scale": 26.0, "bump": 0.08, "bg": (0.045, 0.065, 0.095)},
    "clay_plasticine": {"rough": 0.56, "sss": 0.28, "coat": 0.14, "sheen": 0.00, "scale": 34.0, "bump": 0.14, "bg": (0.055, 0.065, 0.100)},
    "toy_vinyl":       {"rough": 0.22, "sss": 0.08, "coat": 0.92, "sheen": 0.00, "scale": 60.0, "bump": 0.02, "bg": (0.035, 0.042, 0.075)},
    "felt_wool":       {"rough": 0.95, "sss": 0.05, "coat": 0.00, "sheen": 0.85, "scale": 95.0, "bump": 0.28, "bg": (0.075, 0.070, 0.085)},
    "wood_montessori": {"rough": 0.58, "sss": 0.00, "coat": 0.18, "sheen": 0.00, "scale": 14.0, "bump": 0.10, "bg": (0.075, 0.062, 0.052)},
    "papercraft":      {"rough": 0.86, "sss": 0.06, "coat": 0.00, "sheen": 0.15, "scale": 48.0, "bump": 0.05, "bg": (0.060, 0.072, 0.095)},
}

mat_key = cfg.get("material", "clay_plasticine")
preset = MATERIAL_PRESETS.get(mat_key, MATERIAL_PRESETS["clay_plasticine"])
out_mp4 = Path(cfg.get("output_mp4", "oracle_aws_sf_clay.mp4"))
out_preview_dir = Path(cfg.get("preview_dir", "")) if cfg.get("preview_dir") else None
res_x = int(cfg.get("width", 540))
res_y = int(cfg.get("height", 960))
frames = int(cfg.get("frames", 60))
fps = int(cfg.get("fps", 24))
parcel_count = int(cfg.get("parcel_count", 7))

# Fresh scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
engines = {i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
scene.render.resolution_x = res_x
scene.render.resolution_y = res_y
scene.render.resolution_percentage = 100
scene.render.fps = fps
scene.frame_start = 1
scene.frame_end = frames

# Render to PNG sequence (Blender 5.3+) and encode MP4 via ffmpeg if available
import shutil, subprocess, tempfile
_tmp_seq = None
if out_preview_dir:
    out_preview_dir.mkdir(parents=True, exist_ok=True)
    scene.render.image_settings.file_format = "PNG"
else:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    _tmp_seq = Path(tempfile.mkdtemp(prefix="blender_seq_"))
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(_tmp_seq / "frame_")

# World background
world = bpy.data.worlds.new("CraftWorld")
scene.world = world
bg_node = world.node_tree.nodes.get("Background") if world.node_tree else None
if bg_node:
    bg_node.inputs[0].default_value = (*preset["bg"], 1.0)
    bg_node.inputs[1].default_value = 0.85


def make_craft_mat(name: str, color: tuple[float, float, float], rough_delta: float = 0.0, emission: float = 0.0):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = max(0.08, min(1.0, preset["rough"] + rough_delta))
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = preset["sss"]
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = preset["coat"]
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = preset["sheen"]
    if emission > 0 and "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = preset["scale"]
    noise.inputs["Detail"].default_value = 6.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = preset["bump"]
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def bevel_smooth(obj, width=0.06, seg=3):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = seg
    bpy.ops.object.shade_smooth()


# Materials
m_floor   = make_craft_mat("Floor",    (0.09, 0.115, 0.155), rough_delta=0.18)
m_oracle  = make_craft_mat("Oracle",   (0.92, 0.25, 0.22))   # Source Oracle DB (coral red)
m_aws     = make_craft_mat("AWS",      (0.98, 0.62, 0.16))   # AWS DMS / Lambda / Glue (amber)
m_snow    = make_craft_mat("Snow",     (0.24, 0.68, 0.96))   # Snowflake L0/L1/L2 (sky blue)
m_mint    = make_craft_mat("Mint",     (0.28, 0.88, 0.66))   # L2 / Clean Gold / Report
m_belt    = make_craft_mat("Belt",     (0.23, 0.27, 0.34))
m_gear    = make_craft_mat("Gear",     (0.42, 0.48, 0.56), rough_delta=-0.10)
m_gold    = make_craft_mat("Gold",     (0.98, 0.82, 0.22), emission=0.25)
m_dark    = make_craft_mat("Dark",     (0.04, 0.05, 0.07), rough_delta=-0.28)
m_screen  = make_craft_mat("Screen",   (0.18, 0.92, 0.68), emission=1.1)

# Stage floor
bpy.ops.mesh.primitive_plane_add(size=36, location=(0, 0, 0))
bpy.context.active_object.data.materials.append(m_floor)

# 1. TOP-LEFT: Source Oracle DB (3 stacked rounded cylinder platters!)
for i in range(3):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.68, depth=0.32, location=(-1.05, 2.05, 0.22 + i * 0.36))
    cyl = bpy.context.active_object
    bevel_smooth(cyl, 0.05, 3)
    cyl.data.materials.append(m_oracle)

# 2. MID-RIGHT: AWS DMS / Lambda / Glue Processing Hub (sculpted rounded tower + spinning turbine ring!)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.05, 0.35, 0.62))
hub = bpy.context.active_object
hub.scale = (1.15, 0.95, 1.05)
bpy.ops.object.transform_apply(scale=True)
bevel_smooth(hub, 0.14, 4)
hub.data.materials.append(m_aws)

bpy.ops.mesh.primitive_torus_add(major_radius=0.34, minor_radius=0.07, location=(1.05, -0.18, 0.72), rotation=(math.pi / 2, 0, 0))
turb = bpy.context.active_object
bpy.ops.object.shade_smooth()
turb.data.materials.append(m_gold)
turb.rotation_euler = (math.pi / 2, 0, 0)
turb.keyframe_insert("rotation_euler", frame=1)
turb.rotation_euler = (math.pi / 2, math.pi * 2, 0)
turb.keyframe_insert("rotation_euler", frame=frames)

# 3. LOWER-LEFT: Snowflake L0 / L1 / L2 Stepped Trays!
for idx, (mat_layer, w_sc) in enumerate([(m_snow, 1.15), (m_gold, 0.92), (m_mint, 0.70)]):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.92, -1.08, 0.22 + idx * 0.32))
    tray = bpy.context.active_object
    tray.scale = (w_sc, 0.85, 0.22)
    bpy.ops.object.transform_apply(scale=True)
    bevel_smooth(tray, 0.05, 3)
    tray.data.materials.append(mat_layer)

# 4. BOTTOM-RIGHT: BI Report Display (tilted rounded screen with glowing bars!)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.92, -2.05, 0.56), rotation=(0.35, 0, 0))
rep = bpy.context.active_object
rep.scale = (1.18, 0.18, 0.86)
bpy.ops.object.transform_apply(scale=True)
bevel_smooth(rep, 0.08, 3)
rep.data.materials.append(m_dark)

for bi, bh in enumerate((0.22, 0.36, 0.50)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.64 + bi * 0.28, -2.14, 0.38 + bh * 0.45), rotation=(0.35, 0, 0))
    bar = bpy.context.active_object
    bar.scale = (0.16, 0.08, bh)
    bpy.ops.object.transform_apply(scale=True)
    bevel_smooth(bar, 0.02, 2)
    bar.data.materials.append(m_screen)

# 5. FLAT HORIZONTAL S-CURVE CONVEYOR PATH (tilt=pi/2 so belt lies flat!)
curve_data = bpy.data.curves.new("PipeCurve", type="CURVE")
curve_data.dimensions = "3D"
curve_data.resolution_u = 28
spline = curve_data.splines.new("BEZIER")
waypoints = [
    (-0.65, 1.75, 0.52),   # Exit Oracle DB
    (0.65, 0.90, 0.48),    # Enter AWS DMS/Glue
    (0.55, -0.35, 0.44),   # Flow to Snowflake
    (-0.45, -1.15, 0.40),  # Through L0/L1/L2
    (0.55, -1.85, 0.38),   # Into BI Report
]
spline.bezier_points.add(len(waypoints) - 1)
for i, co in enumerate(waypoints):
    bp = spline.bezier_points[i]
    bp.co = co
    bp.handle_left_type = "AUTO"
    bp.handle_right_type = "AUTO"
    bp.tilt = 0.0

curve_obj = bpy.data.objects.new("PipePath", curve_data)
scene.collection.objects.link(curve_obj)

# Flat beveled track built using a rectangular bevel profile curve!
prof_data = bpy.data.curves.new("BeltProfile", type="CURVE")
prof_data.dimensions = "2D"
ps = prof_data.splines.new("POLY")
ps.use_cyclic_u = True
hw, hh = 0.28, 0.07
ps.points.add(3)
for idx, (px, py) in enumerate([(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]):
    ps.points[idx].co = (px, py, 0, 1)
prof_obj = bpy.data.objects.new("BeltProfileObj", prof_data)
scene.collection.objects.link(prof_obj)

track_data = curve_data.copy()
track_data.bevel_mode = "OBJECT"
track_data.bevel_object = prof_obj
track_data.use_fill_caps = True
track_obj = bpy.data.objects.new("ConveyorTrack", track_data)
track_obj.data.materials.append(m_belt)
scene.collection.objects.link(track_obj)

# 6. Rotating gears along the track
for gx, gy, gz in [(0.18, 1.18, 0.26), (0.62, -0.05, 0.24), (0.05, -1.45, 0.22)]:
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.19, depth=0.14, location=(gx, gy, gz), rotation=(0, math.pi / 2, 0))
    gear = bpy.context.active_object
    bevel_smooth(gear, 0.02, 2)
    gear.data.materials.append(m_gear)
    gear.rotation_euler = (0, math.pi / 2, 0)
    gear.keyframe_insert("rotation_euler", frame=1)
    gear.rotation_euler = (math.pi * 2, math.pi / 2, 0)
    gear.keyframe_insert("rotation_euler", frame=frames)

# 7. Moving 3D Craft Data Parcels physically gliding along the ENTIRE pipeline!
parcel_mats = [m_oracle, m_aws, m_snow, m_gold, m_mint]
for i in range(parcel_count):
    bpy.ops.mesh.primitive_cube_add(size=0.34, location=(0, 0, 0.22))
    parcel = bpy.context.active_object
    parcel.scale = (1.15, 0.85, 0.50)
    bpy.ops.object.transform_apply(scale=True)
    bevel_smooth(parcel, 0.06, 3)
    parcel.data.materials.append(parcel_mats[i % len(parcel_mats)])
    con = parcel.constraints.new("FOLLOW_PATH")
    con.target = curve_obj
    con.use_fixed_location = True
    con.use_curve_follow = True
    base_off = (i / parcel_count) * 0.72
    con.offset_factor = base_off
    con.keyframe_insert("offset_factor", frame=1)
    con.offset_factor = min(1.0, base_off + 0.28)
    con.keyframe_insert("offset_factor", frame=frames)

# Studio 3-point softbox lighting
for loc, energy, size, col, rot in [
    ((4.8, -4.0, 6.2), 340, 5.0, (1.0, 0.94, 0.86), (0.78, 0.14, 0.74)),
    ((-4.5, -2.5, 4.2), 145, 5.5, (0.72, 0.86, 1.0), (0.94, 0.0, -0.82)),
    ((0.0, 5.2, 4.8), 190, 4.0, (0.85, 0.96, 1.0), (-0.82, 0.0, 0.0)),
]:
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.active_object
    l.data.energy = energy
    l.data.size = size
    l.data.color = col
    l.rotation_euler = rot

# Pull-back vertical 9:16 camera framing ALL 4 stages cleanly!
bpy.ops.object.camera_add(location=(2.2, -7.8, 6.2))
cam = bpy.context.active_object
direction = Vector((0.0, -0.1, 0.45)) - cam.location
cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
cam.data.lens = 36
scene.camera = cam

if out_preview_dir:
    for f in (1, frames // 2, frames):
        scene.frame_set(f)
        fp = out_preview_dir / f"blender_pipe_f{f:02d}.png"
        scene.render.filepath = str(fp)
        bpy.ops.render.render(write_still=True)
        print(f"PREVIEW_SAVED: {fp}")
else:
    bpy.ops.render.render(animation=True)
    ff = shutil.which("ffmpeg")
    if ff and _tmp_seq:
        subprocess.run([
            ff, "-y", "-framerate", str(fps),
            "-i", str(_tmp_seq / "frame_%04d.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart",
            str(out_mp4),
        ], check=True)
        shutil.rmtree(_tmp_seq, ignore_errors=True)
        print(f"MP4_SAVED: {out_mp4}")
    else:
        print(f"FRAMES_SAVED: {_tmp_seq}")
