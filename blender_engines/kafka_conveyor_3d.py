"""Reusable Blender 5.3 3D Craft Engine: Kafka / Streaming / Message Queue Conveyor.

Smiling coral mailbox producer -> flat S-curve conveyor belt + rotating gears
-> 3 bouncing rounded clay robot consumer bins catching traveling envelopes.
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
out_mp4 = Path(cfg.get("output_mp4", "kafka_clay.mp4"))
res_x, res_y = int(cfg.get("width", 540)), int(cfg.get("height", 960))
frames, fps = int(cfg.get("frames", 60)), int(cfg.get("fps", 24))
parcel_count = int(cfg.get("parcel_count", 9))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
engines = {i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
scene.render.resolution_x, scene.render.resolution_y = res_x, res_y
scene.render.fps, scene.frame_start, scene.frame_end = fps, 1, frames
_tmp = Path(tempfile.mkdtemp(prefix="b_kafka_"))
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(_tmp / "frame_")
world = bpy.data.worlds.new("W")
scene.world = world
bg = world.node_tree.nodes.get("Background") if world.node_tree else None
if bg:
    bg.inputs[0].default_value = (*preset["bg"], 1.0)
    bg.inputs[1].default_value = 0.85

def mat(name, col, rd=0.0):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Roughness"].default_value = max(0.08, min(1.0, preset["rough"] + rd))
    for k, v in [("Subsurface Weight", preset["sss"]), ("Coat Weight", preset["coat"]), ("Sheen Weight", preset["sheen"])]:
        if k in b.inputs: b.inputs[k].default_value = v
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = preset["scale"]
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value = preset["bump"]; bmp.inputs["Distance"].default_value = 0.015
    nt.links.new(n.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], b.inputs["Normal"])
    return m

def bev(o, w=0.08, s=3):
    mod = o.modifiers.new("Bevel", "BEVEL"); mod.width, mod.segments = w, s
    bpy.ops.object.shade_smooth()

m_floor = mat("Floor", (0.09, 0.12, 0.16), 0.18)
m_coral = mat("Coral", (0.93, 0.37, 0.33))
m_belt  = mat("Belt",  (0.24, 0.28, 0.35))
m_gear  = mat("Gear",  (0.45, 0.50, 0.58), -0.1)
m_dark  = mat("Dark",  (0.04, 0.05, 0.06), -0.3)
m_blue  = mat("Blue",  (0.26, 0.66, 0.96))
m_yel   = mat("Yel",   (0.98, 0.80, 0.24))
m_mint  = mat("Mint",  (0.32, 0.88, 0.66))
m_org   = mat("Org",   (0.96, 0.56, 0.20))

bpy.ops.mesh.primitive_plane_add(size=36, location=(0, 0, 0))
bpy.context.active_object.data.materials.append(m_floor)

# Cute Coral Mailbox Producer
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.95, 1.95, 0.85))
mb = bpy.context.active_object; mb.scale = (1.28, 0.92, 1.25); bpy.ops.object.transform_apply(scale=True)
bev(mb, 0.16, 4); mb.data.materials.append(m_coral)
bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.64, depth=0.92, location=(-0.95, 1.95, 1.48), rotation=(math.pi/2, 0, 0))
rf = bpy.context.active_object; bev(rf, 0.05, 3); rf.data.materials.append(m_coral)
for ex in (-1.18, -0.72):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.085, location=(ex, 1.48, 1.38))
    bpy.ops.object.shade_smooth(); bpy.context.active_object.data.materials.append(m_dark)

# Flat S-curve Conveyor Belt
cd = bpy.data.curves.new("KC", "CURVE"); cd.dimensions = "3D"; cd.resolution_u = 28
sp = cd.splines.new("BEZIER")
pts = [(-0.75, 1.45, 0.52), (0.80, 0.65, 0.46), (-0.70, -0.30, 0.40), (0.15, -1.25, 0.36)]
sp.bezier_points.add(len(pts) - 1)
for i, co in enumerate(pts):
    bp = sp.bezier_points[i]; bp.co = co; bp.handle_left_type = bp.handle_right_type = "AUTO"
co_obj = bpy.data.objects.new("KafkaPath", cd); scene.collection.objects.link(co_obj)

pd = bpy.data.curves.new("BP", "CURVE"); pd.dimensions = "2D"; ps = pd.splines.new("POLY"); ps.use_cyclic_u = True
ps.points.add(3)
for i, (x, y) in enumerate([(-0.30, -0.07), (0.30, -0.07), (0.30, 0.07), (-0.30, 0.07)]): ps.points[i].co = (x, y, 0, 1)
po = bpy.data.objects.new("BPO", pd); scene.collection.objects.link(po)
td = cd.copy(); td.bevel_mode = "OBJECT"; td.bevel_object = po; td.use_fill_caps = True
to = bpy.data.objects.new("BeltTrack", td); to.data.materials.append(m_belt); scene.collection.objects.link(to)

# Rotating Gears
for gx, gy in [(0.15, 1.05), (-0.15, 0.15), (-0.30, -0.80)]:
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.20, depth=0.14, location=(gx, gy, 0.24), rotation=(0, math.pi/2, 0))
    g = bpy.context.active_object; bev(g, 0.02, 2); g.data.materials.append(m_gear)
    g.keyframe_insert("rotation_euler", frame=1); g.rotation_euler = (math.pi*2, math.pi/2, 0); g.keyframe_insert("rotation_euler", frame=frames)

# 3 Bouncing Robot Consumer Bins
for i, (rx, ry, rm) in enumerate([(-0.98, -2.02, m_mint), (0.05, -2.18, m_org), (1.08, -1.96, m_yel)]):
    bpy.ops.mesh.primitive_cube_add(size=0.74, location=(rx, ry, 0.42))
    r = bpy.context.active_object; bev(r, 0.14, 4); r.data.materials.append(rm)
    for dx in (-0.14, 0.14):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.058, location=(rx + dx, ry - 0.36, 0.52))
        bpy.ops.object.shade_smooth(); bpy.context.active_object.data.materials.append(m_dark)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.065, location=(rx, ry, 0.90))
    bpy.ops.object.shade_smooth(); bpy.context.active_object.data.materials.append(rm)
    r.location.z = 0.42; r.keyframe_insert("location", frame=1)
    r.location.z = 0.54; r.keyframe_insert("location", frame=max(2, frames // 2 + i * 3))
    r.location.z = 0.42; r.keyframe_insert("location", frame=frames)

# Traveling Envelopes
pmats = [m_blue, m_yel, m_mint]
for i in range(parcel_count):
    bpy.ops.mesh.primitive_cube_add(size=0.36, location=(0, 0, 0.22))
    p = bpy.context.active_object; p.scale = (1.18, 0.85, 0.36); bpy.ops.object.transform_apply(scale=True)
    bev(p, 0.05, 3); p.data.materials.append(pmats[i % 3])
    c = p.constraints.new("FOLLOW_PATH"); c.target = co_obj; c.use_fixed_location = True; c.use_curve_follow = True
    off = (i / parcel_count) * 0.72
    c.offset_factor = off; c.keyframe_insert("offset_factor", frame=1)
    c.offset_factor = min(1.0, off + 0.28); c.keyframe_insert("offset_factor", frame=frames)

for loc, e, s, col, rot in [
    ((4.5, -4.0, 6.0), 330, 5.0, (1.0, 0.94, 0.86), (0.78, 0.14, 0.74)),
    ((-4.2, -2.5, 4.0), 140, 5.0, (0.72, 0.86, 1.0), (0.94, 0.0, -0.82)),
    ((0.0, 5.0, 4.6), 180, 4.0, (0.85, 0.96, 1.0), (-0.82, 0.0, 0.0)),
]:
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.active_object; l.data.energy, l.data.size, l.data.color, l.rotation_euler = e, s, col, rot

bpy.ops.object.camera_add(location=(2.0, -7.8, 6.1))
cam = bpy.context.active_object
cam.rotation_euler = (Vector((0.0, -0.1, 0.55)) - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = 36; scene.camera = cam

bpy.ops.render.render(animation=True)
out_mp4.parent.mkdir(parents=True, exist_ok=True)
ff = shutil.which("ffmpeg")
if ff:
    subprocess.run([ff, "-y", "-framerate", str(fps), "-i", str(_tmp / "frame_%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", str(out_mp4)], check=True)
    shutil.rmtree(_tmp, ignore_errors=True)
    print(f"MP4_SAVED: {out_mp4}")
