"""Reusable Blender 5.3 3D Craft Engine: Spark Skew / Load Balancer / Sharding.

Tall overloaded red clay worker tower surrounded by 3 mint balanced towers;
amber clay boulders physically roll down curved yellow slides outward!
"""
from __future__ import annotations

import json, math, shutil, subprocess, sys, tempfile
from pathlib import Path
import bpy
from mathutils import Vector

argv = sys.argv
user_args = argv[argv.index("--") + 1:] if "--" in argv else []
cfg_path = None
for i, a in enumerate(user_args):
    if a == "--config" and i + 1 < len(user_args):
        cfg_path = Path(user_args[i + 1])
cfg = json.loads(cfg_path.read_text(encoding="utf-8-sig")) if cfg_path and cfg_path.exists() else {}

MATS = {
    "clay":            {"rough": 0.62, "sss": 0.18, "coat": 0.08, "sheen": 0.00, "scale": 26.0, "bump": 0.08, "bg": (0.045, 0.065, 0.095)},
    "clay_plasticine": {"rough": 0.56, "sss": 0.28, "coat": 0.14, "sheen": 0.00, "scale": 34.0, "bump": 0.14, "bg": (0.055, 0.065, 0.100)},
    "toy_vinyl":       {"rough": 0.22, "sss": 0.08, "coat": 0.92, "sheen": 0.00, "scale": 60.0, "bump": 0.02, "bg": (0.035, 0.042, 0.075)},
    "felt_wool":       {"rough": 0.95, "sss": 0.05, "coat": 0.00, "sheen": 0.85, "scale": 95.0, "bump": 0.28, "bg": (0.075, 0.070, 0.085)},
    "wood_montessori": {"rough": 0.58, "sss": 0.00, "coat": 0.18, "sheen": 0.00, "scale": 14.0, "bump": 0.10, "bg": (0.075, 0.062, 0.052)},
    "papercraft":      {"rough": 0.86, "sss": 0.06, "coat": 0.00, "sheen": 0.15, "scale": 48.0, "bump": 0.05, "bg": (0.060, 0.072, 0.095)},
}
preset = MATS.get(cfg.get("material", "clay_plasticine"), MATS["clay_plasticine"])
out_mp4 = Path(cfg.get("output_mp4", "spark_skew_clay.mp4"))
res_x, res_y = int(cfg.get("width", 540)), int(cfg.get("height", 960))
frames, fps = int(cfg.get("frames", 60)), int(cfg.get("fps", 24))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
engines = {i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
scene.render.resolution_x, scene.render.resolution_y = res_x, res_y
scene.render.fps, scene.frame_start, scene.frame_end = fps, 1, frames
_tmp = Path(tempfile.mkdtemp(prefix="b_skew_"))
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(_tmp / "frame_")
world = bpy.data.worlds.new("W"); scene.world = world
bg = world.node_tree.nodes.get("Background") if world.node_tree else None
if bg: bg.inputs[0].default_value = (*preset["bg"], 1.0); bg.inputs[1].default_value = 0.85

def mat(name, col, rd=0.0):
    m = bpy.data.materials.new(name); nt = m.node_tree; b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Roughness"].default_value = max(0.08, min(1.0, preset["rough"] + rd))
    for k, v in [("Subsurface Weight", preset["sss"]), ("Coat Weight", preset["coat"]), ("Sheen Weight", preset["sheen"])]:
        if k in b.inputs: b.inputs[k].default_value = v
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = preset["scale"]
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value = preset["bump"]; bmp.inputs["Distance"].default_value = 0.015
    nt.links.new(n.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], b.inputs["Normal"])
    return m

def bev(o, w=0.08, s=3):
    mod = o.modifiers.new("Bevel", "BEVEL"); mod.width, mod.segments = w, s; bpy.ops.object.shade_smooth()

m_floor = mat("Floor", (0.09, 0.115, 0.155), 0.18)
m_stage = mat("Stage", (0.24, 0.17, 0.13), 0.12)
m_red   = mat("Red",   (0.94, 0.27, 0.22))
m_mint  = mat("Mint",  (0.28, 0.88, 0.66))
m_yel   = mat("Yel",   (0.98, 0.80, 0.22))
m_amb   = mat("Amb",   (0.86, 0.54, 0.20))

bpy.ops.mesh.primitive_plane_add(size=36, location=(0, 0, 0))
bpy.context.active_object.data.materials.append(m_floor)
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=2.65, depth=0.35, location=(0, 0, 0.17))
ped = bpy.context.active_object; bev(ped, 0.08, 3); ped.data.materials.append(m_stage)

# Center HOT Red Worker Tower (shrinks slightly as load leaves!)
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.58, depth=2.6, location=(0, 0.35, 1.65))
hot = bpy.context.active_object; bev(hot, 0.12, 4); hot.data.materials.append(m_red)
hot.scale.z = 1.0; hot.keyframe_insert("scale", frame=1)
hot.scale.z = 0.58; hot.location.z = 1.12; hot.keyframe_insert("scale", frame=frames); hot.keyframe_insert("location", frame=frames)

# 3 Surrounding Mint Balanced Workers (grow evenly as load arrives!)
targets = [(-1.55, -0.55), (1.55, -0.55), (0.0, -1.65)]
for tx, ty in targets:
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.46, depth=0.85, location=(tx, ty, 0.78))
    w = bpy.context.active_object; bev(w, 0.10, 4); w.data.materials.append(m_mint)
    w.scale.z = 1.0; w.keyframe_insert("scale", frame=1)
    w.scale.z = 1.65; w.location.z = 1.08; w.keyframe_insert("scale", frame=frames); w.keyframe_insert("location", frame=frames)
    # Yellow Salt Slide + rolling amber boulders!
    cd = bpy.data.curves.new("Slide", "CURVE"); cd.dimensions = "3D"; cd.bevel_depth = 0.10
    sp = cd.splines.new("BEZIER"); sp.bezier_points.add(1)
    sp.bezier_points[0].co = (0, 0.35, 2.35)
    sp.bezier_points[1].co = (tx, ty, 1.25)
    sp.bezier_points[0].handle_left_type = sp.bezier_points[0].handle_right_type = "AUTO"
    sp.bezier_points[1].handle_left_type = sp.bezier_points[1].handle_right_type = "AUTO"
    so = bpy.data.objects.new("SlideObj", cd); so.data.materials.append(m_yel); scene.collection.objects.link(so)
    for bi in range(2):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.22, location=(0, 0, 0))
        b = bpy.context.active_object; bpy.ops.object.shade_smooth(); b.data.materials.append(m_amb)
        c = b.constraints.new("FOLLOW_PATH"); c.target = so; c.use_fixed_location = True
        c.offset_factor = 0.0 + bi * 0.35; c.keyframe_insert("offset_factor", frame=1)
        c.offset_factor = min(1.0, 0.65 + bi * 0.35); c.keyframe_insert("offset_factor", frame=frames)

for loc, e, s, col, rot in [
    ((4.8, -4.2, 6.4), 340, 5.0, (1.0, 0.94, 0.86), (0.78, 0.14, 0.74)),
    ((-4.2, -2.6, 4.0), 145, 5.5, (0.72, 0.86, 1.0), (0.94, 0.0, -0.82)),
    ((0.0, 5.0, 4.8), 190, 4.0, (0.85, 0.96, 1.0), (-0.82, 0.0, 0.0)),
]:
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.active_object; l.data.energy, l.data.size, l.data.color, l.rotation_euler = e, s, col, rot

bpy.ops.object.camera_add(location=(2.2, -8.2, 5.8))
cam = bpy.context.active_object
cam.rotation_euler = (Vector((0.0, -0.2, 1.05)) - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = 38; scene.camera = cam

bpy.ops.render.render(animation=True)
out_mp4.parent.mkdir(parents=True, exist_ok=True)
ff = shutil.which("ffmpeg")
if ff:
    subprocess.run([ff, "-y", "-framerate", str(fps), "-i", str(_tmp / "frame_%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", str(out_mp4)], check=True)
    shutil.rmtree(_tmp, ignore_errors=True)
    print(f"MP4_SAVED: {out_mp4}")
