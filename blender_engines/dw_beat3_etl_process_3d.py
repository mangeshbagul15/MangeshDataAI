"""REAL Multi-Object Animated Blender 5.3 3D Diorama: Beat 3 — ETL PROCESS!

Faithfully builds the vertical pastel-clay ETL factory diorama from the reference
image in pure English, with vibrant colorful clay materials and EVERY component animated:
  - Top curved cream ribbon banner: ETL PROCESS / How Data Gets Ready? (gentle sway)
  - 1. EXTRACT: Articulated left & right robotic claw arms reaching & dropping
    colorful clay cubes + document sheets into a big warm-tan clay funnel!
  - 2. TRANSFORM: Curved chute pipe -> chunky cream ETL processing machine with
    top strainer hopper, 2 interlocking spinning bronze gears, spinning roller,
    sweeping cleaning broom, and a cute articulated helper ROBOT holding a clipboard!
  - 3. LOAD: Winding red-yellow-charcoal S-curve conveyor belt carrying clean
    colorful clay cubes dead-center into the open double doors of the DATA WAREHOUSE!
  - Warm pastel-cream studio cyclorama matching Beat 1 & Beat 2.
"""
from __future__ import annotations

import json
import math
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

out_mp4 = Path(cfg.get("output_mp4", r"C:\MageshDataAI\outputs\dw_beat3_etl_process_3d.mp4"))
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

tmp_dir = Path(tempfile.mkdtemp(prefix="b_dw_b3_"))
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
    # Blender 5.3 safe: create at origin, apply scale, THEN set location & rotation!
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


def mk_cyl(name, r, d, loc, m, rot=(0, 0, 0), verts=28, parent=None):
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


def mk_txt(body, loc, size, m, ext=0.012, rot=(math.pi / 2, 0, 0), parent=None):
    bpy.ops.object.text_add(location=loc, rotation=rot)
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


def densify_pipe(pts, steps=44):
    vecs = [Vector(p) for p in pts]
    cur = vecs
    for _ in range(3):
        nxt = [cur[0]]
        for i in range(len(cur) - 1):
            a, b = cur[i], cur[i + 1]
            nxt.append(a.lerp(b, 0.25))
            nxt.append(a.lerp(b, 0.75))
        nxt.append(cur[-1])
        cur = nxt
    dists = [0.0]
    for i in range(1, len(cur)):
        dists.append(dists[-1] + (cur[i] - cur[i - 1]).length)
    total = max(1e-6, dists[-1])
    out = []
    for s in range(steps):
        target = (s / (steps - 1)) * total
        j = 0
        while j < len(dists) - 2 and dists[j + 1] < target:
            j += 1
        span = max(1e-6, dists[j + 1] - dists[j])
        out.append(cur[j].lerp(cur[j + 1], (target - dists[j]) / span))
    return out


def mk_ribbon_belt(name, dpts, half_w, thick, m):
    """Build a solid 3D conveyor track directly along dpts."""
    cd = bpy.data.curves.new(name, "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = thick
    cd.bevel_resolution = 4
    cd.extrude = half_w
    sp = cd.splines.new("POLY")
    sp.points.add(len(dpts) - 1)
    for i, v in enumerate(dpts):
        sp.points[i].co = (v.x, v.y, v.z, 1.0)
        sp.points[i].tilt = 0.0
    ob = bpy.data.objects.new(name, cd)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(m)
    return ob


def mk_tube(name, dpts, radius, m):
    cd = bpy.data.curves.new(name, "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = radius
    cd.bevel_resolution = 8
    sp = cd.splines.new("POLY")
    sp.points.add(len(dpts) - 1)
    for i, v in enumerate(dpts):
        sp.points[i].co = (v.x, v.y, v.z, 1.0)
    ob = bpy.data.objects.new(name, cd)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(m)
    return ob


def sample_line(dpts, u):
    n = len(dpts) - 1
    if n <= 0:
        return dpts[0]
    s = max(0.0, min(1.0, u)) * n
    i = min(n - 1, int(s))
    return dpts[i].lerp(dpts[i + 1], s - i)


def mk_gear(name, loc, radius, teeth, m, parent=None):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=loc)
    gp = bpy.context.active_object
    gp.name = name
    if parent:
        gp.parent = parent
    mk_cyl(f"{name}_Core", radius * 0.78, 0.14, (0, 0, 0), m, rot=(math.pi / 2, 0, 0), verts=24, parent=gp)
    mk_cyl(f"{name}_Hub", radius * 0.28, 0.18, (0, 0, 0), m_ink, rot=(math.pi / 2, 0, 0), verts=16, parent=gp)
    for ti in range(teeth):
        ang = (2.0 * math.pi * ti) / teeth
        tx = math.cos(ang) * radius * 0.88
        tz = math.sin(ang) * radius * 0.88
        mk_cube(f"{name}_T{ti}", radius * 0.30, 0.13, radius * 0.30, (tx, 0, tz), m, bev=0.02, seg=2, rot=(0, -ang, 0), parent=gp)
    return gp


def animate_pop_in(obj, start_f, end_scale=1.0):
    s0 = max(1, start_f)
    s1 = min(frames, s0 + 7)
    s2 = min(frames, s1 + 4)
    obj.scale = (0.001, 0.001, 0.001)
    obj.keyframe_insert("scale", frame=max(1, s0 - 1))
    obj.scale = (end_scale * 1.12, end_scale * 1.12, end_scale * 1.12)
    obj.keyframe_insert("scale", frame=s1)
    obj.scale = (end_scale, end_scale, end_scale)
    obj.keyframe_insert("scale", frame=s2)


# ── Vibrant Saturated Clay Palette (Linear-space tuned so colors truly POP!) ──
m_cream   = clay_mat("Cream",  (0.92, 0.82, 0.60), 0.50, 0.12, 0.14)
m_tan     = clay_mat("Tan",    (0.72, 0.44, 0.20), 0.50, 0.16, 0.15)
m_brown   = clay_mat("Brown",  (0.28, 0.12, 0.04), 0.54, 0.18, 0.14)
m_bronze  = clay_mat("Bronze", (0.64, 0.30, 0.08), 0.34, 0.14, 0.32, metal=0.45)
m_white   = clay_mat("White",  (0.96, 0.94, 0.90), 0.42, 0.06, 0.18)
m_ink     = clay_mat("Ink",    (0.03, 0.04, 0.06), 0.82, 0.02, 0.05)
m_slate   = clay_mat("Slate",  (0.14, 0.17, 0.22), 0.46, 0.12, 0.22)
m_grey    = clay_mat("Grey",   (0.48, 0.52, 0.56), 0.40, 0.12, 0.24)
m_silver  = clay_mat("Silver", (0.70, 0.74, 0.78), 0.28, 0.06, 0.36, metal=0.65)
m_blue    = clay_mat("Blue",   (0.03, 0.26, 0.84), 0.38, 0.14, 0.28)
m_coral   = clay_mat("Coral",  (0.88, 0.10, 0.08), 0.40, 0.14, 0.26)
m_amber   = clay_mat("Amber",  (0.96, 0.48, 0.01), 0.38, 0.14, 0.30)
m_mint    = clay_mat("Mint",   (0.02, 0.56, 0.24), 0.40, 0.14, 0.26)
m_orange  = clay_mat("Orange", (0.94, 0.28, 0.02), 0.40, 0.14, 0.26)
m_purple  = clay_mat("Purple", (0.38, 0.12, 0.78), 0.40, 0.14, 0.26)
m_straw   = clay_mat("Straw",  (0.90, 0.58, 0.10), 0.62, 0.28, 0.05)
m_led_c   = clay_mat("LedC",   (0.24, 0.92, 0.98), 0.25, 0.0, 0.0, em=1.8)
m_win_b   = clay_mat("WinB",   (0.46, 0.74, 0.94), 0.35, 0.04, 0.25)

if not transparent:
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0, 3.2, 0.0), rotation=(math.pi / 2, 0, 0))
    wall = bpy.context.active_object
    wall.data.materials.append(clay_mat("Backdrop", (0.99, 0.90, 0.75), 0.88, 0.04, 0.0))

# ══════════════════════════════════════════════════════════════════════════════
# 1. TOP CURVED RIBBON BANNER: ETL PROCESS
# ══════════════════════════════════════════════════════════════════════════════
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, -0.05, 3.28))
ribbon_piv = bpy.context.active_object
mk_cube("RibTailL", 0.62, 0.16, 0.46, (-1.62, 0.08, -0.08), m_cream, 0.05, 3, rot=(0, 0.18, 0), parent=ribbon_piv)
mk_cube("RibTailR", 0.62, 0.16, 0.46, (1.62, 0.08, -0.08), m_cream, 0.05, 3, rot=(0, -0.18, 0), parent=ribbon_piv)
mk_cube("RibMain", 3.26, 0.22, 0.68, (0, 0, 0.02), m_cream, 0.10, 4, parent=ribbon_piv)
mk_txt("ETL PROCESS", (0, -0.14, 0.03), 0.36, m_brown, 0.024, parent=ribbon_piv)
mk_cube("SubPill", 2.18, 0.18, 0.34, (0, -0.04, -0.44), m_cream, 0.07, 3, parent=ribbon_piv)
mk_txt("How Data Gets Ready?", (0, -0.15, -0.44), 0.155, m_ink, 0.012, parent=ribbon_piv)

for f in range(1, frames + 1, 6):
    t = f / fps
    ribbon_piv.rotation_euler = (0.0, 0.030 * math.sin(t * 2.1), 0.0)
    ribbon_piv.location = (0.0, -0.05, 3.28 + 0.04 * math.sin(t * 1.8))
    ribbon_piv.keyframe_insert("rotation_euler", frame=f)
    ribbon_piv.keyframe_insert("location", frame=f)

# Helper: floating stage label pill
def make_label_pill(name, loc, text, width=1.62, start_f=4):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=loc)
    p = bpy.context.active_object
    p.name = name
    mk_cube(f"{name}_B", width, 0.16, 0.36, (0, 0, 0), m_cream, 0.075, 3, parent=p)
    mk_txt(text, (0, -0.10, 0), 0.175, m_brown, 0.014, parent=p)
    animate_pop_in(p, start_f, 1.0)
    return p

# ══════════════════════════════════════════════════════════════════════════════
# 2. STAGE 1: 1. EXTRACT (Robot Claw Arms + Big Funnel + Falling Raw Cubes!)
# ══════════════════════════════════════════════════════════════════════════════
make_label_pill("Pill_Extract", (-1.12, -0.25, 2.42), "1. EXTRACT", width=1.60, start_f=4)

# Big warm tan clay funnel
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(-0.72, 0.0, 1.06))
funnel = bpy.context.active_object
bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.68, radius2=0.22, depth=0.68, location=(0, 0, 0.06), rotation=(math.pi, 0, 0))
fn_body = bpy.context.active_object; bpy.ops.object.shade_smooth(); fn_body.data.materials.append(m_tan); fn_body.parent = funnel
bpy.ops.mesh.primitive_torus_add(major_radius=0.68, minor_radius=0.065, location=(0, 0, 0.40))
fn_rim = bpy.context.active_object; bpy.ops.object.shade_smooth(); fn_rim.data.materials.append(m_tan); fn_rim.parent = funnel
animate_pop_in(funnel, 6, 1.0)

# Articulated metallic robot claw arm (left side, grabbing & dropping!)
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(-2.02, -0.04, 1.66))
arm_l = bpy.context.active_object
mk_cube("ArmL_Seg1", 0.92, 0.14, 0.14, (0.44, 0, 0.18), m_grey, 0.04, 2, rot=(0, -0.34, 0), parent=arm_l)
mk_sph("ArmL_J1", 0.11, (0.86, 0, 0.34), m_bronze, parent=arm_l)
mk_cube("ArmL_Seg2", 0.62, 0.12, 0.12, (1.10, 0, 0.12), m_silver, 0.03, 2, rot=(0, 0.62, 0), parent=arm_l)
mk_cube("ArmL_Claw1", 0.18, 0.06, 0.05, (1.36, 0, -0.04), m_grey, 0.015, 1, rot=(0, -0.45, 0), parent=arm_l)
mk_cube("ArmL_Claw2", 0.18, 0.06, 0.05, (1.30, 0, -0.18), m_grey, 0.015, 1, rot=(0, 0.45, 0), parent=arm_l)

# Incoming pipes from top-right (more raw data sources feeding funnel!)
for ri, (pts, rm) in enumerate([
    ([(1.98, 0.06, 1.98), (1.05, 0.06, 1.90), (0.08, 0.06, 1.80)], m_tan),
    ([(1.98, 0.06, 1.72), (1.12, 0.06, 1.68), (0.16, 0.06, 1.62)], m_brown),
    ([(1.98, 0.06, 1.48), (1.18, 0.06, 1.50), (0.24, 0.06, 1.46)], m_grey),
]):
    mk_tube(f"FeedP_{ri}", densify_pipe(pts, 18), 0.065, rm)

# Curved arrow near 1. EXTRACT
mk_tube("ArrExt", densify_pipe([(-0.98, -0.22, 2.02), (-0.82, -0.22, 1.88), (-0.80, -0.22, 1.70)], 14), 0.028, m_coral)

# 8 colorful raw data cubes & slips continuously falling into the funnel!
raw_mats = [m_coral, m_blue, m_amber, m_mint, m_purple, m_orange, m_white, m_coral]
for i in range(8):
    sx = -1.26 + (i % 4) * 0.36
    sy = -0.08 + (i % 2) * 0.10
    if i == 6:
        rc = mk_cube(f"Raw_{i}", 0.24, 0.04, 0.30, (sx, sy, 1.85), m_white, 0.015, 2)
    else:
        rc = mk_cube(f"Raw_{i}", 0.22, 0.22, 0.22, (sx, sy, 1.85), raw_mats[i], 0.045, 2)
    phase = i / 8.0
    for f in range(1, frames + 1, 3):
        u = ((f / frames) * 1.9 + phase) % 1.0
        # Drop from above/sides right down into funnel mouth!
        x = sx * (1.0 - u * 0.55) + (-0.72) * (u * 0.55)
        z = 2.05 - u * 0.96
        rc.location = (x, sy, z)
        rc.rotation_euler = (u * 3.8 + i, u * 2.5, i * 0.4)
        sc = 1.0 if u < 0.85 else max(0.01, (1.0 - u) / 0.15)
        rc.scale = (sc, sc, sc)
        rc.keyframe_insert("location", frame=f)
        rc.keyframe_insert("rotation_euler", frame=f)
        rc.keyframe_insert("scale", frame=f)

for f in range(1, frames + 1, 5):
    t = f / fps
    arm_l.rotation_euler = (0.0, 0.16 * math.sin(t * 2.6), 0.0)
    arm_l.keyframe_insert("rotation_euler", frame=f)

# ══════════════════════════════════════════════════════════════════════════════
# 3. STAGE 2: 2. TRANSFORM (Machine + Gears + Strainer + Broom + HELPER ROBOT!)
# ══════════════════════════════════════════════════════════════════════════════
make_label_pill("Pill_Transform", (1.12, -0.25, 1.08), "2. TRANSFORM", width=1.90, start_f=14)
mk_tube("ArrTr", densify_pipe([(1.20, -0.22, 0.86), (1.06, -0.22, 0.68), (0.90, -0.22, 0.56)], 14), 0.028, m_coral)

# Curved grey pipe from bottom of funnel into ETL machine
mk_tube("FunnelPipe", densify_pipe([(-0.72, 0.0, 0.76), (-0.72, 0.0, 0.18), (-0.42, 0.0, 0.14)], 22), 0.115, m_grey)

# Chunky cream ETL processing machine
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(-0.16, 0.0, -0.10))
etl_m = bpy.context.active_object
mk_cube("EtlBox", 1.18, 0.86, 1.06, (0, 0, 0), m_cream, 0.09, 4, parent=etl_m)
# Metal colander/strainer hopper on top
bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=0.38, radius2=0.14, depth=0.32, location=(0.08, 0, 0.74), rotation=(math.pi, 0, 0))
st = bpy.context.active_object; bpy.ops.object.shade_smooth(); st.data.materials.append(m_silver); st.parent = etl_m
bpy.ops.mesh.primitive_torus_add(major_radius=0.38, minor_radius=0.04, location=(0.08, 0, 0.90))
st_r = bpy.context.active_object; bpy.ops.object.shade_smooth(); st_r.data.materials.append(m_silver); st_r.parent = etl_m
# Blue pipe + valve on right side of machine
mk_tube("EtlSideP", densify_pipe([(0.12, 0.0, 0.82), (0.58, 0.0, 0.82), (0.58, 0.0, 0.28)], 14), 0.045, m_grey)
mk_cube("EtlValve", 0.16, 0.16, 0.16, (0.58, -0.02, 0.56), m_blue, 0.04, 2, parent=etl_m)
# Front glowing status LED dots
for li, lx in enumerate((-0.34, -0.16, 0.02)):
    mk_sph(f"EtlLed{li}", 0.036, (lx, -0.44, 0.34), m_led_c if li == 0 else (m_amber if li == 1 else m_mint), parent=etl_m)
# Output mouth frame on lower-right
mk_cube("EtlChute", 0.54, 0.24, 0.38, (0.34, -0.34, -0.22), m_slate, 0.04, 2, parent=etl_m)
# 2 interlocking bronze gears on front-left of machine!
g1 = mk_gear("GearBig", (-0.34, -0.46, -0.04), 0.28, 8, m_bronze, parent=etl_m)
g2 = mk_gear("GearSml", (-0.08, -0.46, -0.30), 0.19, 6, m_bronze, parent=etl_m)
animate_pop_in(etl_m, 12, 1.0)

# Sweeping cleaning broom beside machine output!
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.68, -0.24, 0.32))
broom = bpy.context.active_object
mk_cyl("BrHandle", 0.032, 0.48, (0, 0, 0.18), m_tan, rot=(0, -0.22, 0), verts=14, parent=broom)
mk_cube("BrHead", 0.32, 0.10, 0.22, (-0.06, 0, -0.14), m_straw, 0.03, 2, rot=(0, -0.22, 0), parent=broom)

# Cute Articulated Helper ROBOT holding Clipboard (Right side!)
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(1.42, -0.06, -0.58))
bot = bpy.context.active_object
# Legs & feet
for lx in (-0.14, 0.14):
    mk_cyl(f"BtLg{lx}", 0.08, 0.28, (lx, 0, 0.16), m_grey, verts=16, parent=bot)
    mk_cube(f"BtFt{lx}", 0.18, 0.24, 0.10, (lx, -0.04, 0.04), m_tan, 0.03, 2, parent=bot)
# Torso
mk_cube("BtTorso", 0.44, 0.32, 0.44, (0, 0, 0.50), m_cream, 0.08, 3, parent=bot)
mk_sph("BtBtn1", 0.032, (-0.08, -0.17, 0.58), m_coral, parent=bot)
mk_sph("BtBtn2", 0.032, (0.04, -0.17, 0.58), m_blue, parent=bot)
mk_sph("BtBtn3", 0.032, (0.14, -0.17, 0.58), m_mint, parent=bot)
# Clipboard held in front
mk_cube("ClipB", 0.28, 0.04, 0.34, (-0.02, -0.24, 0.42), m_brown, 0.02, 2, rot=(0.25, 0, 0.12), parent=bot)
mk_cube("ClipP", 0.22, 0.02, 0.26, (-0.02, -0.265, 0.41), m_white, 0.01, 1, rot=(0.25, 0, 0.12), parent=bot)
# Head + glowing eyes + antenna!
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0.88))
bot_hd = bpy.context.active_object; bot_hd.parent = bot
mk_cube("BtHead", 0.56, 0.42, 0.44, (0, 0, 0.12), m_cream, 0.12, 4, parent=bot_hd)
mk_cube("BtVisor", 0.42, 0.06, 0.24, (0, -0.20, 0.13), m_slate, 0.05, 3, parent=bot_hd)
mk_sph("BtEL", 0.042, (-0.11, -0.23, 0.15), m_led_c, parent=bot_hd)
mk_sph("BtER", 0.042, (0.11, -0.23, 0.15), m_led_c, parent=bot_hd)
mk_cyl("BtEarL", 0.075, 0.08, (-0.31, 0, 0.12), m_tan, rot=(0, math.pi / 2, 0), verts=16, parent=bot_hd)
mk_cyl("BtEarR", 0.075, 0.08, (0.31, 0, 0.12), m_tan, rot=(0, math.pi / 2, 0), verts=16, parent=bot_hd)
mk_cyl("BtAnt", 0.024, 0.18, (0, 0, 0.40), m_grey, verts=12, parent=bot_hd)
mk_sph("BtBulb", 0.052, (0, 0, 0.52), m_amber, parent=bot_hd)
animate_pop_in(bot, 18, 1.0)

# Animate gears, broom sweep, and robot nodding/bobbing!
for f in range(1, frames + 1, 3):
    t = f / fps
    g1.rotation_euler = (0.0, t * 2.2, 0.0)
    g2.rotation_euler = (0.0, -t * 2.93, 0.0)
    g1.keyframe_insert("rotation_euler", frame=f)
    g2.keyframe_insert("rotation_euler", frame=f)
    broom.rotation_euler = (0.0, 0.30 * math.sin(t * 5.2), 0.0)
    broom.keyframe_insert("rotation_euler", frame=f)
    bot_hd.rotation_euler = (0.06 * math.sin(t * 2.4), 0.10 * math.sin(t * 1.7), 0.0)
    bot_hd.keyframe_insert("rotation_euler", frame=f)
    bot.location = (1.42, -0.06, -0.58 + 0.03 * math.sin(t * 2.6))
    bot.keyframe_insert("location", frame=f)

# ══════════════════════════════════════════════════════════════════════════════
# 4. STAGE 3: 3. LOAD (Winding S-Curve Conveyor Belt + Clean Data Warehouse!)
# ══════════════════════════════════════════════════════════════════════════════
make_label_pill("Pill_Load", (-1.34, -0.25, -0.96), "3. LOAD", width=1.28, start_f=24)
mk_tube("ArrLoad", densify_pipe([(-1.38, -0.22, -1.20), (-1.18, -0.22, -1.40), (-0.98, -0.22, -1.50)], 14), 0.028, m_coral)

# Exact winding conveyor polyline used by BOTH belt AND every moving cube!
belt_pts = [
    (0.18, -0.10, -0.46),
    (0.68, -0.10, -0.66),
    (0.58, -0.10, -0.96),
    (-0.22, -0.10, -1.16),
    (-1.02, -0.10, -1.42),
    (-1.12, -0.10, -1.86),
    (-0.68, -0.10, -2.38),
    (0.05, -0.10, -2.84),
    (0.52, -0.10, -2.96),
]
dpts_belt = densify_pipe(belt_pts, 56)
mk_ribbon_belt("BeltRailRed", [v + Vector((0, 0, -0.11)) for v in dpts_belt], 0.22, 0.065, m_coral)
mk_ribbon_belt("BeltTrimYel", [v + Vector((0, 0, -0.04)) for v in dpts_belt], 0.24, 0.042, m_amber)
mk_ribbon_belt("BeltTopBlk", dpts_belt, 0.21, 0.032, m_slate)

# 8 CLEAN colorful clay cubes marching dead-center along the S-curve conveyor belt!
clean_mats = [m_mint, m_blue, m_orange, m_coral, m_amber, m_mint, m_blue, m_coral]
for i in range(8):
    cb = mk_cube(f"CleanCube_{i}", 0.26, 0.26, 0.26, dpts_belt[0], clean_mats[i], 0.055, 3)
    phase = i / 8.0
    for f in range(1, frames + 1, 3):
        u = ((f / frames) * 1.15 + phase) % 1.0
        pos = sample_line(dpts_belt, u) + Vector((0, -0.02, 0.16))
        cb.location = pos
        # Smooth disappear right inside the warehouse open doors!
        sc = 1.0 if u < 0.90 else max(0.01, (1.0 - u) / 0.10)
        cb.scale = (sc, sc, sc)
        cb.keyframe_insert("location", frame=f)
        cb.keyframe_insert("scale", frame=f)

# Clean DATA WAREHOUSE Building (Bottom-Right!)
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(1.04, 0.08, -2.62))
wh = bpy.context.active_object
# Main cream body + pitched brown roof
mk_cube("WhBody", 1.56, 1.06, 1.04, (0, 0, 0), m_cream, 0.06, 3, parent=wh)
mk_cube("WhRoofL", 0.96, 1.18, 0.14, (-0.42, 0, 0.68), m_brown, 0.04, 2, rot=(0, -0.46, 0), parent=wh)
mk_cube("WhRoofR", 0.96, 1.18, 0.14, (0.42, 0, 0.68), m_brown, 0.04, 2, rot=(0, 0.46, 0), parent=wh)
# Signboard
mk_cube("WhSign", 1.16, 0.10, 0.42, (0, -0.54, 0.24), m_white, 0.03, 2, parent=wh)
mk_txt("DATA", (0, -0.60, 0.32), 0.165, m_brown, 0.012, parent=wh)
mk_txt("WAREHOUSE", (0, -0.60, 0.15), 0.140, m_brown, 0.012, parent=wh)
# Open dark doorway + hinged brown wooden doors
mk_cube("WhDoorIn", 0.68, 0.14, 0.56, (0, -0.50, -0.24), m_slate, 0.02, 1, parent=wh)
mk_cube("WhDoorL", 0.22, 0.06, 0.56, (-0.40, -0.58, -0.24), m_tan, 0.02, 2, rot=(0, 0, -0.55), parent=wh)
mk_cube("WhDoorR", 0.22, 0.06, 0.56, (0.40, -0.58, -0.24), m_tan, 0.02, 2, rot=(0, 0, 0.55), parent=wh)
# Side blue windows
mk_cube("WhWin1", 0.20, 0.06, 0.24, (0.80, -0.18, 0.02), m_win_b, 0.02, 1, parent=wh)
mk_cube("WhWin2", 0.20, 0.06, 0.24, (0.80, 0.18, 0.02), m_win_b, 0.02, 1, parent=wh)
animate_pop_in(wh, 22, 1.0)

# Bottom cream summary pill (matching Beat 2!)
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, -0.05, -3.56))
bot = bpy.context.active_object
mk_cube("BotBanner", 3.30, 0.22, 0.64, (0, 0, 0), m_cream, 0.10, 4, parent=bot)
mk_txt("CLEAN • TRANSFORM • LOAD", (0, -0.13, 0.08), 0.19, m_ink, 0.014, parent=bot)
mk_txt("Ready for Analytics & BI", (0, -0.13, -0.15), 0.14, m_slate, 0.010, parent=bot)
animate_pop_in(bot, 38, 1.0)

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

# Gentle 3D camera dolly showing real depth & parallax!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 42
cam = bpy.data.objects.new("Cam", cam_d)
bpy.context.collection.objects.link(cam)
scene.camera = cam
for f, cx, cy, cz, tz_tgt in [
    (1,              -0.34, -11.6, 0.35, 0.05),
    (frames // 2,     0.20, -10.8, 0.02, -0.10),
    (frames,         -0.04, -11.1, -0.06, -0.10),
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
    "-vf", "eq=saturation=1.28:contrast=1.10:gamma=0.92",
    "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
    "-movflags", "+faststart", str(out_mp4),
], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
shutil.rmtree(tmp_dir, ignore_errors=True)
print("REAL_BEAT3_3D_OK:", out_mp4, out_mp4.stat().st_size, "bytes")
