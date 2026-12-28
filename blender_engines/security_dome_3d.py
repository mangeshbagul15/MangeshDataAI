"""Reusable Blender 5.3 3D Craft Engine: Zero-Trust Security Dome / WAF / IAM / DB Vault.

Translucent yellow jelly-clay dome protecting charcoal DB cylinders & mint padlock;
spiky red attack bolts physically fly in & ricochet off while a mint auth orb glides inside!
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
out_mp4 = Path(cfg.get("output_mp4", "zero_trust_clay.mp4"))
res_x, res_y = int(cfg.get("width", 540)), int(cfg.get("height", 960))
frames, fps = int(cfg.get("frames", 60)), int(cfg.get("fps", 24))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
engines = {i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
scene.render.resolution_x, scene.render.resolution_y = res_x, res_y
scene.render.fps, scene.frame_start, scene.frame_end = fps, 1, frames
_tmp = Path(tempfile.mkdtemp(prefix="b_sec_"))
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(_tmp / "frame_")
world = bpy.data.worlds.new("W"); scene.world = world
bg = world.node_tree.nodes.get("Background") if world.node_tree else None
if bg: bg.inputs[0].default_value = (*preset["bg"], 1.0); bg.inputs[1].default_value = 0.85

def mat(name, col, rd=0.0, alpha=1.0, em=0.0):
    m = bpy.data.materials.new(name); nt = m.node_tree; b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Roughness"].default_value = max(0.08, min(1.0, preset["rough"] + rd))
    if "Alpha" in b.inputs: b.inputs["Alpha"].default_value = alpha
    if em > 0 and "Emission Strength" in b.inputs:
        b.inputs["Emission Color"].default_value = (*col, 1.0); b.inputs["Emission Strength"].default_value = em
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = preset["scale"]
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value = preset["bump"]; bmp.inputs["Distance"].default_value = 0.015
    nt.links.new(n.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], b.inputs["Normal"])
    return m

def bev(o, w=0.06, s=3):
    mod = o.modifiers.new("Bevel", "BEVEL"); mod.width, mod.segments = w, s; bpy.ops.object.shade_smooth()

m_floor = mat("Floor", (0.08, 0.10, 0.14), 0.18)
m_ped   = mat("Ped",   (0.22, 0.25, 0.30), 0.12)
m_db    = mat("DB",    (0.14, 0.16, 0.20), -0.05)
m_mint  = mat("Mint",  (0.26, 0.90, 0.66), em=0.35)
m_red   = mat("Red",   (0.98, 0.24, 0.22), em=1.2)
m_dome  = mat("Dome",  (0.98, 0.80, 0.24), rd=-0.35, alpha=0.28, em=0.18)

bpy.ops.mesh.primitive_plane_add(size=36, location=(0, 0, 0))
bpy.context.active_object.data.materials.append(m_floor)
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1.95, depth=0.38, location=(0, 0, 0.19))
ped = bpy.context.active_object; bev(ped, 0.08, 3); ped.data.materials.append(m_ped)

# Charcoal DB Cylinder Stacks inside dome
for dx, dy, cnt in [(-0.55, 0.30, 3), (0.55, 0.30, 3), (0.0, 0.65, 4)]:
    for i in range(cnt):
        bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.40, depth=0.26, location=(dx, dy, 0.52 + i * 0.29))
        c = bpy.context.active_object; bev(c, 0.04, 2); c.data.materials.append(m_db)

# Mint Toy Padlock in front
bpy.ops.mesh.primitive_cube_add(size=0.68, location=(0.0, -0.45, 0.72))
lk = bpy.context.active_object; bev(lk, 0.12, 4); lk.data.materials.append(m_mint)
bpy.ops.mesh.primitive_torus_add(major_radius=0.22, minor_radius=0.06, location=(0.0, -0.45, 1.12), rotation=(math.pi/2, 0, 0))
sh = bpy.context.active_object; bpy.ops.object.shade_smooth(); sh.data.materials.append(m_mint)

# Translucent Yellow Jelly-Clay Dome Shield
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=28, radius=1.78, location=(0, 0, 0.35))
dm = bpy.context.active_object; bpy.ops.object.shade_smooth(); dm.data.materials.append(m_dome)

# Red Attack Bolts flying in -> colliding -> ricocheting back!
for bi, (sx, sy, sz) in enumerate([(-2.8, -0.4, 2.8), (-2.6, 0.2, 1.9), (-2.4, -0.9, 2.3)]):
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.14, depth=0.52, location=(sx, sy, sz), rotation=(0, 1.1, 0))
    atk = bpy.context.active_object; atk.data.materials.append(m_red)
    atk.location = (sx, sy, sz); atk.keyframe_insert("location", frame=1)
    atk.location = (-1.15, sy * 0.5, 1.85); atk.keyframe_insert("location", frame=24 + bi * 3)
    atk.location = (-2.9, sy - 0.6, 3.1 + bi * 0.2); atk.rotation_euler = (0.5, -1.3, 0.4)
    atk.keyframe_insert("location", frame=frames); atk.keyframe_insert("rotation_euler", frame=frames)

# Valid Mint Auth Orb gliding safely into padlock!
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.22, location=(2.6, -0.2, 2.7))
orb = bpy.context.active_object; bpy.ops.object.shade_smooth(); orb.data.materials.append(m_mint)
orb.location = (2.6, -0.2, 2.7); orb.keyframe_insert("location", frame=1)
orb.location = (1.15, -0.32, 1.65); orb.keyframe_insert("location", frame=frames // 2)
orb.location = (0.0, -0.45, 0.92); orb.keyframe_insert("location", frame=frames)

for loc, e, s, col, rot in [
    ((4.5, -4.0, 6.0), 320, 5.0, (1.0, 0.94, 0.86), (0.78, 0.14, 0.74)),
    ((-4.2, -2.5, 4.0), 140, 5.0, (0.72, 0.86, 1.0), (0.94, 0.0, -0.82)),
    ((0.0, 5.0, 4.6), 190, 4.0, (0.85, 0.96, 1.0), (-0.82, 0.0, 0.0)),
]:
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.active_object; l.data.energy, l.data.size, l.data.color, l.rotation_euler = e, s, col, rot

bpy.ops.object.camera_add(location=(1.8, -7.8, 4.6))
cam = bpy.context.active_object
cam.rotation_euler = (Vector((0.0, 0.0, 1.25)) - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = 38; scene.camera = cam

bpy.ops.render.render(animation=True)
out_mp4.parent.mkdir(parents=True, exist_ok=True)
ff = shutil.which("ffmpeg")
if ff:
    subprocess.run([ff, "-y", "-framerate", str(fps), "-i", str(_tmp / "frame_%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", str(out_mp4)], check=True)
    shutil.rmtree(_tmp, ignore_errors=True)
    print(f"MP4_SAVED: {out_mp4}")
