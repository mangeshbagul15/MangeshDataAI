"""REAL Multi-Object Animated Blender 5.3 3D Diorama: Beat 1 — DATA PILE! (VIVID ROBOT EDITION)

Upgraded to match Beats 2-7:
  - Human character REMOVED -> replaced with cute articulated 3D clay ROBOT
    (glowing blinking cyan visor eyes, amber antenna bulb, chest LEDs,
     confused shrugging/waving arms, breathing torso, tilting head!)
  - Rich, vivid Linear-space clay colors + low ambient studio light + FFmpeg vivid grade
  - Blender 5.3 safe mk_cube (create at origin -> apply scale -> set location)
  - Falling props spawn cleanly right of center (never blocking "DATA PILE!" sign!)
  - Swinging carved wooden sign on 3D ropes with natural pendulum damping
"""
from __future__ import annotations

import json
import math
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import bpy
from mathutils import Vector

argv = sys.argv
uargs = argv[argv.index("--") + 1:] if "--" in argv else []
cfg_p = Path(uargs[uargs.index("--config") + 1]) if "--config" in uargs else None
cfg = json.loads(cfg_p.read_text(encoding="utf-8-sig")) if cfg_p and cfg_p.exists() else {}

out_mp4 = Path(cfg.get("output_mp4", r"C:\MageshDataAI\outputs\dw_beat1_real_blender_3d_vivid.mp4"))
res_x = int(cfg.get("width", 720))
res_y = int(cfg.get("height", 1280))
fps = int(cfg.get("fps", 24))
duration = float(cfg.get("duration", 6.5))
frames = max(96, int(round(duration * fps)))
transparent = bool(cfg.get("transparent", False))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
engines = {i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
scene.render.resolution_x = res_x
scene.render.resolution_y = res_y
scene.render.fps = fps
scene.frame_start = 1
scene.frame_end = frames
scene.render.film_transparent = transparent

tmp_dir = Path(tempfile.mkdtemp(prefix="b_dw_b1v_"))
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
scene.render.filepath = str(tmp_dir / "f_")

try:
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
except Exception:
    pass
scene.view_settings.exposure = -0.32

world = bpy.data.worlds.new("W")
scene.world = world
bg = world.node_tree.nodes.get("Background") if world.node_tree else None
if bg:
    bg.inputs[0].default_value = (0.94, 0.80, 0.60, 1.0)
    bg.inputs[1].default_value = 0.34 if not transparent else 0.25

_fnt = bpy.data.fonts.load("C:/Windows/Fonts/segoeuib.ttf", check_existing=True)


def clay_mat(name, col, rough=0.46, bump=0.14, coat=0.18, metal=0.0, em=0.0, scale=36.0):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Roughness"].default_value = rough
    if "Metallic" in b.inputs:
        b.inputs["Metallic"].default_value = metal
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
    if em > 0 and "Emission Strength" in b.inputs:
        b.inputs["Emission Color"].default_value = (*col, 1.0)
        b.inputs["Emission Strength"].default_value = em
    if bump > 0:
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump
        bmp.inputs["Distance"].default_value = 0.012
        nt.links.new(n.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], b.inputs["Normal"])
    return m


def mk_cube(name, sx, sy, sz, loc, m, bev=0.06, seg=3, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0), rotation=(0, 0, 0))
    o = bpy.context.active_object
    o.name = name
    o.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(scale=True)
    o.location = loc
    o.rotation_euler = rot
    mod = o.modifiers.new("Bevel", "BEVEL")
    mod.width, mod.segments = bev, seg
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    if parent:
        o.parent = parent
    return o


def mk_cyl(name, r, d, loc, m, rot=(0, 0, 0), verts=24, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    if parent:
        o.parent = parent
    return o


def mk_sph(name, r, loc, m, scale=(1, 1, 1), parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    if parent:
        o.parent = parent
    return o


def mk_txt(body, loc, size, m, ext=0.012, parent=None):
    bpy.ops.object.text_add(location=loc, rotation=(math.pi / 2, 0, 0))
    t = bpy.context.active_object
    t.data.body = body
    t.data.size = size
    t.data.extrude = ext
    t.data.align_x = "CENTER"
    t.data.align_y = "CENTER"
    t.data.font = _fnt
    t.data.materials.append(m)
    if parent:
        t.parent = parent
    return t


# ── Vivid Saturated Linear-Space Clay Palette (matches Beats 2-7!) ──
m_floor   = clay_mat("Floor",  (0.88, 0.72, 0.50), 0.72, 0.08, 0.05)
m_wood    = clay_mat("Wood",   (0.36, 0.16, 0.05), 0.52, 0.22, 0.14)
m_ribbon  = clay_mat("Rib",    (0.94, 0.84, 0.64), 0.52, 0.12, 0.12)
m_rope    = clay_mat("Rope",   (0.54, 0.34, 0.16), 0.85, 0.35, 0.0)
m_ink     = clay_mat("Ink",    (0.03, 0.04, 0.06), 0.86, 0.0, 0.0)
m_white   = clay_mat("White",  (0.96, 0.95, 0.92), 0.42, 0.06, 0.18)
m_slate   = clay_mat("Slate",  (0.14, 0.17, 0.22), 0.44, 0.12, 0.22)
m_grey    = clay_mat("Grey",   (0.56, 0.60, 0.66), 0.40, 0.12, 0.24)
m_blue    = clay_mat("Blue",   (0.03, 0.28, 0.86), 0.38, 0.16, 0.28)
m_coral   = clay_mat("Coral",  (0.88, 0.12, 0.10), 0.38, 0.16, 0.28)
m_amber   = clay_mat("Amber",  (0.96, 0.50, 0.02), 0.38, 0.16, 0.30)
m_mint    = clay_mat("Mint",   (0.02, 0.60, 0.26), 0.38, 0.16, 0.28)
m_violet  = clay_mat("Vio",    (0.42, 0.14, 0.82), 0.38, 0.16, 0.28)
m_sky     = clay_mat("Sky",    (0.28, 0.68, 0.96), 0.44, 0.12, 0.22)
m_silver  = clay_mat("Silv",   (0.70, 0.74, 0.80), 0.28, 0.08, 0.38, metal=0.68)
m_led_c   = clay_mat("LedC",   (0.16, 0.94, 1.00), 0.22, 0.0, 0.0, em=2.2)

if not transparent:
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0, 0, -1.95))
    bpy.context.active_object.data.materials.append(m_floor)
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0, 3.3, 0.0), rotation=(math.pi / 2, 0, 0))
    bpy.context.active_object.data.materials.append(clay_mat("BgWall", (0.94, 0.76, 0.48), 0.88, 0.04, 0.0))

# ── 1. SWINGING HANGING WOODEN SIGN (DATA PILE!) ──
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 4.02))
sign_pivot = bpy.context.active_object
sign_pivot.name = "SignPivot"

for rx in (-1.45, 1.45):
    mk_cyl(f"Rope_{rx}", 0.055, 1.55, (rx, 0, -0.78), m_rope, verts=14, parent=sign_pivot)

mk_cube("Plaque", 3.65, 0.26, 0.94, (0, 0, -1.68), m_wood, 0.11, 4, parent=sign_pivot)
mk_txt("DATA PILE!", (0, -0.15, -1.68), 0.46, m_white, 0.022, parent=sign_pivot)
mk_cube("SubRib", 3.05, 0.22, 0.48, (0, -0.04, -2.32), m_ribbon, 0.09, 3, parent=sign_pivot)
mk_txt("How do you use it?", (0, -0.17, -2.32), 0.21, m_ink, 0.012, parent=sign_pivot)
mk_txt("What is Data Warehouse?", (0, -0.15, -2.76), 0.19, m_white, 0.012, parent=sign_pivot)

for f in range(1, frames + 1, 5):
    t = f / fps
    amp = 0.085 * math.exp(-t * 0.22)
    sign_pivot.rotation_euler = (0.0, amp * math.sin(t * 2.8), 0.0)
    sign_pivot.keyframe_insert("rotation_euler", frame=f)

# ── 2. CUTE ARTICULATED 3D CLAY ROBOT (Left Side, Confused Shrug — 0 HUMANS!) ──
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(-1.36, -0.35, -1.92))
bot_root = bpy.context.active_object
bot_root.name = "RobotRoot"

for sx in (-0.22, 0.22):
    mk_cyl(f"BtLeg_{sx}", 0.13, 0.62, (sx, 0, 0.36), m_grey, verts=18, parent=bot_root)
    mk_cube(f"BtFoot_{sx}", 0.34, 0.48, 0.20, (sx, -0.10, 0.10), m_blue, 0.08, 3, parent=bot_root)

# Breathing torso with colorful chest LEDs
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0.70))
torso_piv = bpy.context.active_object; torso_piv.parent = bot_root
mk_cube("BtTorso", 0.88, 0.56, 0.92, (0, 0, 0.46), m_blue, 0.18, 4, parent=torso_piv)
for bx, bm in [(-0.20, m_coral), (0.0, m_amber), (0.20, m_mint)]:
    mk_sph(f"BtBtn_{bx}", 0.068, (bx, -0.29, 0.52), bm, parent=torso_piv)
mk_cube("BtPanel", 0.48, 0.04, 0.18, (0, -0.28, 0.28), m_slate, 0.03, 2, parent=torso_piv)

# Articulated shrugging robot arms (visible front/outward!)
arms = []
for side, ax in (("L", -0.58), ("R", 0.58)):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(ax, -0.04, 0.76))
    ap = bpy.context.active_object; ap.parent = torso_piv
    mk_cyl(f"BtArm_{side}", 0.115, 0.62, (0, 0, -0.26), m_grey, verts=16, parent=ap)
    mk_sph(f"BtHand_{side}", 0.145, (0, 0, -0.60), m_amber, parent=ap)
    arms.append((side, ap))

# Solid grey robot neck connecting torso -> head!
mk_cyl("BtNeck", 0.15, 0.24, (0, 0, 1.00), m_grey, verts=18, parent=torso_piv)

# Rounded white robot head + slate visor + glowing blinking cyan eyes + antenna!
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 1.02))
head_piv = bpy.context.active_object; head_piv.parent = torso_piv
mk_cube("BtHead", 1.06, 0.76, 0.82, (0, 0, 0.44), m_white, 0.22, 4, parent=head_piv)
mk_cube("BtVisor", 0.82, 0.10, 0.42, (0, -0.37, 0.44), m_slate, 0.09, 3, parent=head_piv)
mk_cyl("BtEarL", 0.15, 0.14, (-0.58, 0, 0.44), m_coral, rot=(0, math.pi / 2, 0), verts=18, parent=head_piv)
mk_cyl("BtEarR", 0.15, 0.14, (0.58, 0, 0.44), m_coral, rot=(0, math.pi / 2, 0), verts=18, parent=head_piv)
mk_cyl("BtAnt", 0.042, 0.28, (0, 0, 0.96), m_grey, verts=12, parent=head_piv)
mk_sph("BtBulb", 0.095, (0, 0, 1.16), m_amber, parent=head_piv)

eyes = []
for gx in (-0.21, 0.21):
    ey = mk_sph(f"BtEye_{gx}", 0.082, (gx, -0.43, 0.46), m_led_c, parent=head_piv)
    eyes.append(ey)

for f in range(1, frames + 1, 4):
    t = f / fps
    torso_piv.scale = (1.0, 1.0, 1.0 + 0.024 * math.sin(t * 2.5))
    torso_piv.keyframe_insert("scale", frame=f)
    head_piv.rotation_euler = (0.05 * math.sin(t * 1.9), 0.14 * math.sin(t * 1.4), 0.10 * math.sin(t * 1.0))
    head_piv.keyframe_insert("rotation_euler", frame=f)
    for side, ap in arms:
        sgn = -1.0 if side == "L" else 1.0
        base_ang = 0.88 + 0.34 * math.sin(t * 2.5 + (0.0 if side == "L" else 0.7))
        ap.rotation_euler = (0.24 * math.sin(t * 1.7), sgn * base_ang, 0.0)
        ap.keyframe_insert("rotation_euler", frame=f)
    blink = 0.12 if (int(t * 10) % 26 == 0) else 1.0
    for ey in eyes:
        ey.scale = (1.0, 1.0, blink)
        ey.keyframe_insert("scale", frame=f)

# ── 3. PROGRESSIVELY FALLING & BOUNCING VIVID 3D DATA PILE (Right Side!) ──
rng = random.Random(11)
mats_pool = [m_blue, m_coral, m_amber, m_mint, m_violet, m_sky, m_silver]
pile_cx, pile_cy = 0.96, 0.20

def spawn_prop(idx: int):
    kind = idx % 7
    m = mats_pool[idx % len(mats_pool)]
    if kind == 0:
        o = mk_cyl(f"Db_{idx}", 0.30, 0.46, (0, 0, 0), m, verts=28)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.31, minor_radius=0.032, location=(0, 0, 0.10))
        r = bpy.context.active_object; r.data.materials.append(m_silver); r.parent = o
        return o
    elif kind == 1:
        o = mk_cube(f"Ph_{idx}", 0.36, 0.08, 0.62, (0, 0, 0), m_slate, 0.04, 3)
        mk_cube(f"Sc_{idx}", 0.28, 0.025, 0.48, (0, -0.045, 0.02), m_sky, 0.015, 2, parent=o)
        return o
    elif kind == 2:
        o = mk_cube(f"Fl_{idx}", 0.48, 0.10, 0.48, (0, 0, 0), m, 0.04, 2)
        mk_cube(f"FlS_{idx}", 0.26, 0.025, 0.17, (0, -0.055, 0.13), m_silver, 0.01, 1, parent=o)
        return o
    elif kind == 3:
        o = mk_sph(f"Cl_{idx}", 0.26, (0, 0, 0), m_sky)
        for ox, oz, rr in ((-0.22, -0.06, 0.18), (0.22, -0.06, 0.19), (0.04, 0.14, 0.17)):
            mk_sph(f"ClP_{idx}_{ox}", rr, (ox, 0, oz), m_sky, parent=o)
        return o
    elif kind == 4:
        o = mk_cube(f"Fd_{idx}", 0.46, 0.12, 0.34, (0, 0, 0), m_amber if idx % 2 == 0 else m_coral, 0.04, 2)
        mk_cube(f"FdT_{idx}", 0.19, 0.12, 0.08, (-0.11, 0, 0.19), m_amber if idx % 2 == 0 else m_coral, 0.02, 2, parent=o)
        return o
    elif kind == 5:
        o = mk_cube(f"Hd_{idx}", 0.44, 0.14, 0.54, (0, 0, 0), m_silver, 0.04, 2)
        mk_cyl(f"HdP_{idx}", 0.15, 0.04, (0, -0.08, 0.06), m_slate, rot=(math.pi / 2, 0, 0), verts=22, parent=o)
        return o
    else:
        return mk_cube(f"Cb_{idx}", 0.40, 0.32, 0.34, (0, 0, 0), m, 0.07, 3)

for i in range(26):
    obj = spawn_prop(i)
    layer = i // 6
    spread = max(0.32, 1.18 - layer * 0.20)
    tx = pile_cx + rng.uniform(-spread * 0.72, spread * 0.78)
    ty = pile_cy + rng.uniform(-0.44, 0.40)
    tz = -1.62 + layer * 0.44 + rng.uniform(-0.08, 0.08)
    rx, ry, rz = rng.uniform(-0.32, 0.32), rng.uniform(-0.40, 0.40), rng.uniform(-0.45, 0.45)

    start_f = max(1, int(3 + i * (frames * 0.62 / 26)))
    land_f = min(frames - 4, start_f + 11)
    bounce_f = min(frames - 2, land_f + 5)
    settle_f = min(frames, bounce_f + 5)

    # Spawn cleanly right of center below the "DATA PILE!" sign!
    obj.location = (tx + rng.uniform(0.0, 0.22), ty, 1.85 + rng.uniform(0.0, 0.6))
    obj.rotation_euler = (rx + 1.0, ry - 0.6, rz)
    obj.scale = (0.01, 0.01, 0.01)
    obj.keyframe_insert("location", frame=max(1, start_f - 1))
    obj.keyframe_insert("scale", frame=max(1, start_f - 1))
    obj.keyframe_insert("rotation_euler", frame=max(1, start_f - 1))

    obj.scale = (1.0, 1.0, 1.0)
    obj.keyframe_insert("scale", frame=start_f + 1)

    obj.location = (tx, ty, tz)
    obj.rotation_euler = (rx, ry, rz)
    obj.keyframe_insert("location", frame=land_f)
    obj.keyframe_insert("rotation_euler", frame=land_f)

    obj.location = (tx, ty, tz + 0.20)
    obj.keyframe_insert("location", frame=bounce_f)
    obj.location = (tx, ty, tz)
    obj.keyframe_insert("location", frame=settle_f)

# ── Warm 3-Point Pixar Clay Studio Lighting ──
for nm, loc, en, col, sz in [
    ("Key",  (4.6, -6.2, 5.2), 300, (1.0, 0.96, 0.88), 4.2),
    ("Fill", (-5.0, -4.6, 2.0), 135, (0.78, 0.88, 1.0), 5.2),
    ("Rim",  (0.0, 3.8, 3.6),   170, (1.0, 0.88, 0.66), 4.4),
]:
    ld = bpy.data.lights.new(nm, "AREA")
    ld.energy = en
    ld.color = col
    ld.size = sz
    lo = bpy.data.objects.new(nm, ld)
    bpy.context.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, -0.2)) - lo.location).to_track_quat("-Z", "Y").to_euler()

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 42
cam = bpy.data.objects.new("Cam", cam_d)
bpy.context.collection.objects.link(cam)
scene.camera = cam
for f, cx, cy, cz, tz_tgt in [
    (1,              -0.38, -11.0, 0.45, 0.20),
    (frames // 2,     0.18, -10.2, 0.18, 0.05),
    (frames,         -0.05, -10.5, 0.08, 0.05),
]:
    cam.location = (cx, cy, cz)
    cam.rotation_euler = (Vector((0.0, 0.0, tz_tgt)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_euler", frame=f)

bpy.ops.render.render(animation=True)
out_mp4.parent.mkdir(parents=True, exist_ok=True)
subprocess.run([
    "ffmpeg", "-y", "-framerate", str(fps),
    "-i", str(tmp_dir / "f_%04d.png"),
    "-vf", "eq=saturation=1.48:contrast=1.15:gamma=0.91,unsharp=5:5:0.40:5:5:0.0",
    "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
    "-movflags", "+faststart", str(out_mp4),
], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
shutil.rmtree(tmp_dir, ignore_errors=True)
print("REAL_BEAT1_VIVID_ROBOT_OK:", out_mp4, out_mp4.stat().st_size, "bytes")
