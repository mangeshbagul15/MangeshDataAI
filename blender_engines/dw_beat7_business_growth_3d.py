"""REAL Multi-Object Animated Blender 5.3 3D Diorama: Beat 7 — BUSINESS GROWTH!

Vivid, rich, juicy pastel-clay finale diorama matching the reference image in
pure English, with 3 cute celebrating ROBOTS (0 humans) and EVERY component animated:
  - Top curved cream ribbon: BUSINESS GROWTH! / Real Value of Your Data!
  - Big Presentation Whiteboard on Tripod Stand:
      5 animated rising green SALES GROWTH bars + upward growth arrow,
      colorful 3D pie chart slowly rotating, mini tablet chart, twinkling stars!
  - Floating Glowing Yellow Lightbulb pulsing brightly on left!
  - 3 Cute Celebrating ROBOTS:
      1. Left blue-suit robot cheering beside "SMART DECISIONS!" wooden easel
      2. Center mini robot bouncing on colorful book + server stacks
      3. Right presenter robot waving pointer toward the growth chart!
  - Bottom cream ribbon: BI & Analytics / ( dashboards )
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

out_mp4 = Path(cfg.get("output_mp4", r"C:\MageshDataAI\outputs\dw_beat7_business_growth_3d.mp4"))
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

tmp_dir = Path(tempfile.mkdtemp(prefix="b_dw_b7_"))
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


def mk_cube(name, sx, sy, sz, loc, m, bev=0.05, seg=3, rot=(0, 0, 0), parent=None):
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


def mk_robot(name, loc, m_body, m_eye, scale=1.0, parent=None):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=loc)
    r = bpy.context.active_object
    r.name = name
    r.scale = (scale, scale, scale)
    if parent:
        r.parent = parent
    for lx in (-0.12, 0.12):
        mk_cyl(f"{name}_Lg{lx}", 0.068, 0.26, (lx, 0, 0.16), m_grey, verts=14, parent=r)
        mk_cube(f"{name}_Ft{lx}", 0.16, 0.22, 0.09, (lx, -0.04, 0.04), m_body, 0.03, 2, parent=r)
    mk_cube(f"{name}_Tor", 0.42, 0.28, 0.42, (0, 0, 0.48), m_body, 0.08, 3, parent=r)
    mk_sph(f"{name}_Btn", 0.042, (0, -0.15, 0.50), m_amber, parent=r)
    mk_cube(f"{name}_Hd", 0.52, 0.38, 0.40, (0, 0, 0.92), m_white, 0.11, 4, parent=r)
    mk_cube(f"{name}_Vis", 0.40, 0.05, 0.21, (0, -0.18, 0.92), m_slate, 0.04, 2, parent=r)
    mk_sph(f"{name}_EL", 0.038, (-0.10, -0.21, 0.93), m_eye, parent=r)
    mk_sph(f"{name}_ER", 0.038, (0.10, -0.21, 0.93), m_eye, parent=r)
    mk_cyl(f"{name}_Ant", 0.022, 0.15, (0, 0, 1.18), m_grey, verts=12, parent=r)
    mk_sph(f"{name}_Blb", 0.046, (0, 0, 1.28), m_amber, parent=r)
    # Articulated arms
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(-0.26, 0, 0.60))
    al = bpy.context.active_object; al.parent = r
    mk_cyl(f"{name}_AL", 0.055, 0.32, (-0.10, 0, 0.08), m_body, rot=(0, 0.72, 0), verts=14, parent=al)
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.26, 0, 0.60))
    ar = bpy.context.active_object; ar.parent = r
    mk_cyl(f"{name}_AR", 0.055, 0.32, (0.10, 0, 0.08), m_body, rot=(0, -0.72, 0), verts=14, parent=ar)
    return r, al, ar


# ── Vivid Saturated Linear-Space Clay Palette ──
m_cream   = clay_mat("Cream",  (0.94, 0.86, 0.68), 0.50, 0.10, 0.14)
m_white   = clay_mat("White",  (0.96, 0.95, 0.92), 0.42, 0.06, 0.18)
m_ink     = clay_mat("Ink",    (0.03, 0.04, 0.06), 0.84, 0.02, 0.04)
m_slate   = clay_mat("Slate",  (0.16, 0.20, 0.26), 0.42, 0.12, 0.22)
m_grey    = clay_mat("Grey",   (0.56, 0.60, 0.66), 0.40, 0.12, 0.24)
m_wood    = clay_mat("Wood",   (0.42, 0.20, 0.06), 0.52, 0.16, 0.14)
m_teal    = clay_mat("Teal",   (0.04, 0.52, 0.42), 0.44, 0.14, 0.20)
m_blue    = clay_mat("Blue",   (0.03, 0.28, 0.86), 0.38, 0.14, 0.30)
m_coral   = clay_mat("Coral",  (0.88, 0.12, 0.10), 0.40, 0.14, 0.26)
m_amber   = clay_mat("Amber",  (0.96, 0.52, 0.02), 0.38, 0.14, 0.30)
m_mint    = clay_mat("Mint",   (0.02, 0.60, 0.24), 0.40, 0.14, 0.26)
m_green   = clay_mat("Green",  (0.04, 0.46, 0.20), 0.42, 0.14, 0.24)
m_purple  = clay_mat("Purple", (0.48, 0.14, 0.84), 0.40, 0.14, 0.26)
m_led_c   = clay_mat("LedC",   (0.16, 0.94, 1.00), 0.22, 0.0, 0.0, em=2.2)
m_led_g   = clay_mat("LedG",   (0.18, 0.96, 0.42), 0.22, 0.0, 0.0, em=2.2)
m_bulb    = clay_mat("Bulb",   (1.00, 0.82, 0.10), 0.25, 0.0, 0.0, em=2.4)
m_star    = clay_mat("Star",   (1.00, 0.78, 0.06), 0.25, 0.0, 0.0, em=1.8)

if not transparent:
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0, 3.3, 0.0), rotation=(math.pi / 2, 0, 0))
    bpy.context.active_object.data.materials.append(clay_mat("BgGrow", (0.94, 0.76, 0.46), 0.88, 0.04, 0.0))

# ══════════════════════════════════════════════════════════════════════════════
# 1. TOP CURVED RIBBON BANNER: BUSINESS GROWTH!
# ══════════════════════════════════════════════════════════════════════════════
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, -0.05, 3.06))
rib = bpy.context.active_object
mk_cube("RibTL", 0.60, 0.16, 0.56, (-1.62, 0.08, -0.08), m_cream, 0.05, 3, rot=(0, 0.18, 0), parent=rib)
mk_cube("RibTR", 0.60, 0.16, 0.56, (1.62, 0.08, -0.08), m_cream, 0.05, 3, rot=(0, -0.18, 0), parent=rib)
mk_cube("RibMain", 3.38, 0.22, 1.06, (0, 0, 0.02), m_cream, 0.11, 4, parent=rib)
mk_txt("BUSINESS", (0, -0.14, 0.24), 0.36, m_teal, 0.024, parent=rib)
mk_txt("GROWTH!", (0, -0.14, -0.20), 0.36, m_green, 0.024, parent=rib)
mk_cube("SubPill", 2.48, 0.18, 0.34, (0, -0.04, -0.66), m_cream, 0.07, 3, parent=rib)
mk_txt("Real Value of Your Data!", (0, -0.15, -0.66), 0.155, m_ink, 0.012, parent=rib)

# ══════════════════════════════════════════════════════════════════════════════
# 2. BIG PRESENTATION WHITEBOARD ON TRIPOD STAND
# ══════════════════════════════════════════════════════════════════════════════
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0.18, 0.34))
board = bpy.context.active_object
# Tripod legs
for lx, rx in ((-0.46, 0.26), (0.0, 0.0), (0.46, -0.26)):
    mk_cyl(f"Trip_{lx}", 0.08, 1.72, (lx, 0.12, -1.72), m_grey, rot=(0, rx, 0), verts=16, parent=board)
# Board frame & white face
mk_cube("BrdFrame", 3.56, 0.18, 2.26, (0, 0, 0), m_teal, 0.09, 3, parent=board)
mk_cube("BrdFace", 3.32, 0.12, 2.02, (0, -0.08, 0), m_white, 0.05, 3, parent=board)

# 5 Rising Green SALES GROWTH Bars!
g_bars = []
for bi, (bx, bh, bm) in enumerate([(-1.26, 0.32, m_mint), (-0.96, 0.50, m_mint), (-0.66, 0.70, m_green), (-0.36, 0.94, m_mint), (-0.06, 1.24, m_green)]):
    br = mk_cube(f"GBar_{bi}", 0.22, 0.08, bh, (bx, -0.18, -0.56 + bh / 2), bm, 0.03, 2, parent=board)
    g_bars.append((br, bh))
mk_txt("SALES GROWTH", (-0.66, -0.18, -0.78), 0.17, m_ink, 0.012, parent=board)

# Upward growth arrow & sparkling golden stars!
mk_cube("GrArrLine", 1.28, 0.06, 0.08, (-0.72, -0.22, 0.12), m_teal, 0.02, 2, rot=(0, -0.54, 0), parent=board)
bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.14, radius2=0.01, depth=0.26, location=(-0.18, -0.22, 0.50), rotation=(0, 1.02, 0))
arr_tip = bpy.context.active_object; bpy.ops.object.shade_smooth(); arr_tip.data.materials.append(m_teal); arr_tip.parent = board
stars = []
for si, (sx, sz) in enumerate([(-1.12, 0.44), (-0.62, 0.64), (0.04, 0.76)]):
    st = mk_sph(f"Star_{si}", 0.075, (sx, -0.22, sz), m_star, scale=(1.0, 0.4, 1.0), parent=board)
    stars.append(st)

# Colorful Rotating 3D Pie Chart (Right Side of Board!)
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.94, -0.20, 0.36))
pie = bpy.context.active_object; pie.parent = board
pie_cols = [m_coral, m_amber, m_mint, m_blue, m_purple]
for wi, wm in enumerate(pie_cols):
    ang = (2.0 * math.pi * wi) / len(pie_cols)
    mk_cube(f"PieW_{wi}", 0.42, 0.10, 0.42, (math.cos(ang) * 0.24, 0, math.sin(ang) * 0.24), wm, 0.04, 2, rot=(0, -ang, 0), parent=pie)

# Mini tablet dashboard inset on lower-right of board
mk_cube("MiniTab", 1.12, 0.08, 0.68, (0.94, -0.22, -0.46), m_slate, 0.04, 2, parent=board)
mk_cube("MiniTabS", 0.98, 0.03, 0.54, (0.94, -0.27, -0.46), m_white, 0.02, 1, parent=board)
for mi, (mx, mh, mm) in enumerate([(0.68, 0.16, m_coral), (0.86, 0.28, m_amber), (1.04, 0.38, m_blue)]):
    mk_cube(f"MTb_{mi}", 0.10, 0.03, mh, (mx, -0.30, -0.66 + mh / 2), mm, 0.01, 1, parent=board)

# Floating glowing yellow LIGHTBULB on left!
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(-1.82, -0.18, 0.92))
bulb = bpy.context.active_object
mk_sph("BulbGl", 0.24, (0, 0, 0.12), m_bulb, parent=bulb)
mk_cyl("BulbBs", 0.10, 0.16, (0, 0, -0.12), m_grey, verts=16, parent=bulb)

# ══════════════════════════════════════════════════════════════════════════════
# 3. THREE CUTE CELEBRATING ROBOTS + "SMART DECISIONS!" EASEL
# ══════════════════════════════════════════════════════════════════════════════
# Left blue cheering robot
bot_l, bl_al, bl_ar = mk_robot("BotLeft", (-1.52, -0.40, -2.02), m_blue, m_led_c, scale=0.88)
# Center mini robot bouncing on colorful book stack!
for bi, (bz, bm) in enumerate([(-2.00, m_coral), (-1.86, m_amber), (-1.72, m_mint), (-1.58, m_blue)]):
    mk_cube(f"BkSt_{bi}", 0.48, 0.34, 0.12, (0.28, -0.36, bz), bm, 0.02, 2)
bot_m, bm_al, bm_ar = mk_robot("BotMini", (0.28, -0.36, -1.50), m_mint, m_led_c, scale=0.62)
# Right purple presenter robot gesturing toward chart!
bot_r, br_al, br_ar = mk_robot("BotRight", (1.30, -0.36, -2.02), m_purple, m_led_g, scale=0.94)
mk_cyl("Pointer", 0.022, 0.56, (-0.28, -0.10, 0.72), m_amber, rot=(0, 0.65, 0), verts=10, parent=bot_r)

# Wooden easel signboard: SMART DECISIONS!
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(-0.64, -0.38, -1.86))
easel = bpy.context.active_object
mk_cube("EaFrame", 0.96, 0.10, 0.64, (0, 0, 0.24), m_wood, 0.04, 2, parent=easel)
mk_cube("EaFace", 0.82, 0.08, 0.50, (0, -0.05, 0.24), m_cream, 0.02, 2, parent=easel)
mk_txt("SMART", (0, -0.11, 0.36), 0.145, m_ink, 0.01, parent=easel)
mk_txt("DECISIONS!", (0, -0.11, 0.19), 0.125, m_teal, 0.01, parent=easel)
mk_txt("Right Insights", (0, -0.11, 0.05), 0.085, m_slate, 0.008, parent=easel)

# Bottom cream ribbon: BI & Analytics
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, -0.05, -2.96))
b_ban = bpy.context.active_object
mk_cube("BotB", 3.16, 0.22, 0.62, (0, 0, 0), m_cream, 0.10, 4, parent=b_ban)
mk_txt("BI & Analytics", (0, -0.14, 0.08), 0.26, m_teal, 0.018, parent=b_ban)
mk_txt("( dashboards )", (0, -0.14, -0.16), 0.145, m_ink, 0.010, parent=b_ban)

# Live animation across full 6.5s!
for f in range(1, frames + 1, 3):
    t = f / fps
    rib.rotation_euler = (0.0, 0.026 * math.sin(t * 2.1), 0.0)
    rib.keyframe_insert("rotation_euler", frame=f)
    for bi, (br, bh) in enumerate(g_bars):
        grow = 0.48 + 0.52 * (0.5 + 0.5 * math.sin(t * 2.5 + bi * 0.55))
        br.scale = (1.0, 1.0, grow)
        br.keyframe_insert("scale", frame=f)
    pie.rotation_euler = (0.0, t * 1.15, 0.0)
    pie.keyframe_insert("rotation_euler", frame=f)
    bulb.location = (-1.82, -0.18, 0.92 + 0.08 * math.sin(t * 2.8))
    b_sc = 1.0 + 0.09 * math.sin(t * 5.0)
    bulb.scale = (b_sc, b_sc, b_sc)
    bulb.keyframe_insert("location", frame=f)
    bulb.keyframe_insert("scale", frame=f)
    for si, st in enumerate(stars):
        ss = 0.72 + 0.48 * (0.5 + 0.5 * math.sin(t * 5.2 + si * 1.7))
        st.scale = (ss, 0.4, ss)
        st.keyframe_insert("scale", frame=f)
    # 3 robots celebrating!
    bot_l.location = (-1.52, -0.40, -2.02 + 0.09 * abs(math.sin(t * 3.6)))
    bot_m.location = (0.28, -0.36, -1.50 + 0.14 * abs(math.sin(t * 4.2 + 0.8)))
    bot_r.location = (1.30, -0.36, -2.02 + 0.05 * math.sin(t * 2.8))
    for bb in (bot_l, bot_m, bot_r):
        bb.keyframe_insert("location", frame=f)
    bl_al.rotation_euler = (0.0, 0.45 * math.sin(t * 4.8), 0.0)
    bl_ar.rotation_euler = (0.0, -0.45 * math.sin(t * 4.8), 0.0)
    br_al.rotation_euler = (0.0, 0.30 * math.sin(t * 3.0), 0.0)
    for aa in (bl_al, bl_ar, br_al):
        aa.keyframe_insert("rotation_euler", frame=f)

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
    lo.rotation_euler = (Vector((0, 0, 0.0)) - lo.location).to_track_quat("-Z", "Y").to_euler()

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 42
cam = bpy.data.objects.new("Cam", cam_d)
bpy.context.collection.objects.link(cam)
scene.camera = cam
for f, cx, cy, cz, tz_tgt in [
    (1,              -0.34, -11.9, 0.30, 0.08),
    (frames // 2,     0.22, -11.0, 0.05, 0.05),
    (frames,         -0.05, -11.3, -0.06, 0.05),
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
print("REAL_BEAT7_3D_OK:", out_mp4, out_mp4.stat().st_size, "bytes")
