"""REAL Multi-Object Animated Blender 5.3 3D Diorama: Beat 5 — OLTP vs OLAP!

Vertical 9:16 stacked clay comparison (razor-sharp on mobile!) matching the
reference image with cute ROBOT characters (0 humans), rich vivid Linear-space
clay colors, pure English text, and EVERY component animated:
  - Top Stage — OLTP (Fast Transactions):
      Warm cream/coral grocery checkout counter, moving conveyor belt carrying
      apple/milk/bread, cashier ROBOT + customer ROBOT holding basket, cash
      register with pulsing receipt, coin stack, badge "Fast & Small!"
  - Center Divider: Vibrant cream/coral "VS" medallion badge!
  - Bottom Stage — OLAP (Deep Analysis):
      Cozy library with colorful bookshelves (2021-2025 archive boxes),
      curved mahogany desk, analyst ROBOT waving magnifying glass over open
      book, animated rising bar chart board + pie chart + glowing monitor,
      badge "Big Analysis!"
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

out_mp4 = Path(cfg.get("output_mp4", r"C:\MageshDataAI\outputs\dw_beat5_oltp_vs_olap_3d.mp4"))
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

tmp_dir = Path(tempfile.mkdtemp(prefix="b_dw_b5_"))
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


def mk_bot(name, loc, m_body, m_eye, parent, scale=1.0):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=loc)
    r = bpy.context.active_object
    r.name = name
    r.scale = (scale, scale, scale)
    r.parent = parent
    mk_cube(f"{name}_Tor", 0.42, 0.28, 0.42, (0, 0, 0.42), m_body, 0.08, 3, parent=r)
    mk_cube(f"{name}_Hd", 0.50, 0.36, 0.38, (0, 0, 0.84), m_white, 0.10, 4, parent=r)
    mk_cube(f"{name}_Vis", 0.38, 0.05, 0.20, (0, -0.17, 0.84), m_slate, 0.04, 2, parent=r)
    mk_sph(f"{name}_EL", 0.036, (-0.10, -0.20, 0.85), m_eye, parent=r)
    mk_sph(f"{name}_ER", 0.036, (0.10, -0.20, 0.85), m_eye, parent=r)
    mk_cyl(f"{name}_Ant", 0.020, 0.14, (0, 0, 1.08), m_grey, verts=12, parent=r)
    mk_sph(f"{name}_Blb", 0.044, (0, 0, 1.18), m_amber, parent=r)
    return r


# ── Vivid Saturated Linear-Space Clay Palette ──
m_cream   = clay_mat("Cream",  (0.92, 0.82, 0.62), 0.50, 0.10, 0.14)
m_white   = clay_mat("White",  (0.96, 0.94, 0.90), 0.42, 0.06, 0.18)
m_ink     = clay_mat("Ink",    (0.03, 0.04, 0.06), 0.84, 0.02, 0.04)
m_slate   = clay_mat("Slate",  (0.14, 0.17, 0.22), 0.44, 0.12, 0.22)
m_grey    = clay_mat("Grey",   (0.56, 0.60, 0.66), 0.40, 0.12, 0.24)
m_wood    = clay_mat("Wood",   (0.36, 0.16, 0.06), 0.52, 0.16, 0.14)
m_tan     = clay_mat("Tan",    (0.76, 0.48, 0.22), 0.50, 0.14, 0.14)
m_teal    = clay_mat("Teal",   (0.06, 0.56, 0.58), 0.44, 0.14, 0.20)
m_blue    = clay_mat("Blue",   (0.03, 0.28, 0.86), 0.38, 0.14, 0.30)
m_coral   = clay_mat("Coral",  (0.88, 0.12, 0.10), 0.40, 0.14, 0.26)
m_amber   = clay_mat("Amber",  (0.96, 0.50, 0.02), 0.38, 0.14, 0.30)
m_orange  = clay_mat("Orange", (0.96, 0.28, 0.02), 0.38, 0.14, 0.28)
m_mint    = clay_mat("Mint",   (0.02, 0.58, 0.26), 0.40, 0.14, 0.26)
m_purple  = clay_mat("Purple", (0.42, 0.14, 0.80), 0.40, 0.14, 0.26)
m_led_c   = clay_mat("LedC",   (0.16, 0.94, 1.00), 0.22, 0.0, 0.0, em=2.2)
m_led_g   = clay_mat("LedG",   (0.18, 0.96, 0.42), 0.22, 0.0, 0.0, em=2.2)
m_screen  = clay_mat("Screen", (0.92, 0.96, 1.00), 0.34, 0.02, 0.18, em=0.14)

if not transparent:
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0, 3.2, 4.2), rotation=(math.pi / 2, 0, 0))
    bpy.context.active_object.data.materials.append(clay_mat("BgTop", (0.90, 0.72, 0.46), 0.88, 0.04, 0.0))
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0, 3.1, -11.4), rotation=(math.pi / 2, 0, 0))
    bpy.context.active_object.data.materials.append(clay_mat("BgBot", (0.36, 0.62, 0.78), 0.88, 0.04, 0.0))

# ══════════════════════════════════════════════════════════════════════════════
# 1. TOP HALF — OLTP (Fast Transactions • Cute Checkout Store!)
# ══════════════════════════════════════════════════════════════════════════════
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0.0, 2.02))
oltp = bpy.context.active_object

# Signboard
mk_cube("OltpSignF", 3.10, 0.18, 0.78, (0, -0.10, 1.32), m_teal, 0.09, 3, parent=oltp)
mk_cube("OltpSign", 2.90, 0.16, 0.62, (0, -0.16, 1.32), m_cream, 0.07, 3, parent=oltp)
mk_txt("OLTP", (0, -0.26, 1.44), 0.36, m_teal, 0.022, parent=oltp)
mk_txt("Fast Transactions", (0, -0.26, 1.13), 0.155, m_ink, 0.012, parent=oltp)

# Stage shelf
mk_cube("OltpFloor", 3.74, 1.48, 0.20, (0, 0.0, -1.04), m_cream, 0.06, 3, parent=oltp)
# Counter + mini conveyor belt
mk_cube("OltpCounter", 2.40, 0.68, 0.64, (-0.34, -0.18, -0.62), m_teal, 0.06, 3, parent=oltp)
mk_cube("OltpBelt", 1.36, 0.42, 0.12, (-0.82, -0.22, -0.26), m_slate, 0.03, 2, parent=oltp)
# Cash register + pulsing white receipt!
mk_cube("RegBase", 0.46, 0.36, 0.28, (0.34, -0.16, -0.18), m_grey, 0.04, 2, parent=oltp)
mk_cube("RegTop", 0.32, 0.22, 0.18, (0.34, -0.16, 0.04), m_slate, 0.03, 2, parent=oltp)
rcpt = mk_cube("RegRcpt", 0.18, 0.025, 0.32, (0.34, -0.35, -0.10), m_white, 0.01, 1, rot=(0.24, 0, 0), parent=oltp)
# Golden coin stack
for ci in range(4):
    mk_cyl(f"Coin_{ci}", 0.10, 0.04, (-1.42, -0.22, -0.24 + ci * 0.045), m_amber, verts=18, parent=oltp)

# Fast-moving grocery items (apple, milk, bread) on conveyor!
it_apple = mk_sph("ItApple", 0.11, (-1.20, -0.22, -0.12), m_coral, parent=oltp)
it_milk  = mk_cube("ItMilk", 0.16, 0.14, 0.24, (-0.82, -0.22, -0.08), m_blue, 0.025, 2, parent=oltp)
it_bread = mk_cube("ItBread", 0.22, 0.14, 0.16, (-0.42, -0.22, -0.12), m_tan, 0.04, 2, parent=oltp)

# Cute Cashier ROBOT (behind counter) & Customer ROBOT (holding amber basket!)
bot_cash = mk_bot("BotCashier", (-0.18, 0.14, -0.44), m_blue, m_led_c, oltp, scale=0.92)
bot_cust = mk_bot("BotCustomer", (1.28, -0.12, -0.86), m_orange, m_led_g, oltp, scale=0.92)
mk_cube("Basket", 0.38, 0.28, 0.24, (0.98, -0.24, -0.44), m_amber, 0.04, 2, parent=oltp)

# Badge & Summary line
mk_cube("OltpBadge", 1.24, 0.14, 0.30, (1.16, -0.34, 0.64), m_amber, 0.055, 2, parent=oltp)
mk_txt("Fast & Small!", (1.16, -0.42, 0.64), 0.14, m_ink, 0.01, parent=oltp)
mk_cube("OltpSum", 3.58, 0.16, 0.32, (0, -0.30, -1.26), m_cream, 0.06, 2, parent=oltp)
mk_txt("Quick Transactions • Real-time Updates", (0, -0.40, -1.26), 0.14, m_ink, 0.01, parent=oltp)

# ══════════════════════════════════════════════════════════════════════════════
# 2. CENTER DIVIDER: VS MEDALLION
# ══════════════════════════════════════════════════════════════════════════════
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, -0.38, 0.14))
vs_piv = bpy.context.active_object
mk_cube("DivBar", 3.78, 0.10, 0.07, (0, 0.06, 0), m_cream, 0.02, 2, parent=vs_piv)
mk_cyl("VsDisc", 0.34, 0.14, (0, 0, 0), m_coral, rot=(math.pi / 2, 0, 0), verts=28, parent=vs_piv)
mk_txt("VS", (0, -0.09, 0), 0.22, m_white, 0.018, parent=vs_piv)

# ══════════════════════════════════════════════════════════════════════════════
# 3. BOTTOM HALF — OLAP (Deep Analysis • Library + Charts + Robot!)
# ══════════════════════════════════════════════════════════════════════════════
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0.0, -2.02))
olap = bpy.context.active_object

# Signboard
mk_cube("OlapSignF", 3.10, 0.18, 0.78, (0, -0.10, 1.32), m_wood, 0.09, 3, parent=olap)
mk_cube("OlapSign", 2.90, 0.16, 0.62, (0, -0.16, 1.32), m_cream, 0.07, 3, parent=olap)
mk_txt("OLAP", (0, -0.26, 1.44), 0.36, m_wood, 0.022, parent=olap)
mk_txt("Deep Analysis", (0, -0.26, 1.13), 0.155, m_ink, 0.012, parent=olap)

# Library floor & wooden bookshelf wall behind!
mk_cube("OlapFloor", 3.74, 1.48, 0.20, (0, 0.0, -1.04), m_cream, 0.06, 3, parent=olap)
mk_cube("BookShelf", 3.40, 0.24, 1.68, (0, 0.42, -0.08), m_wood, 0.05, 2, parent=olap)
book_mats = [m_coral, m_blue, m_amber, m_mint, m_purple, m_orange]
for row_z in (-0.54, -0.08, 0.38):
    mk_cube(f"ShBar_{row_z}", 3.24, 0.36, 0.06, (0, 0.26, row_z - 0.16), m_tan, 0.01, 1, parent=olap)
    for bi in range(11):
        bx = -1.42 + bi * 0.28
        mk_cube(f"Bk_{row_z}_{bi}", 0.18, 0.18, 0.30, (bx, 0.22, row_z + 0.02), book_mats[(bi + int(row_z * 10)) % 6], 0.02, 1, parent=olap)

# Curved mahogany analyst desk
mk_cube("Desk", 2.90, 0.72, 0.56, (0, -0.18, -0.64), m_tan, 0.07, 3, parent=olap)

# Left Chart Board (animated rising bars!)
mk_cube("ChBoard", 0.96, 0.08, 0.72, (-1.08, 0.02, 0.26), m_white, 0.04, 2, parent=olap)
olap_bars = []
for bi, (bx, bh, bm) in enumerate([(-1.32, 0.20, m_blue), (-1.16, 0.32, m_amber), (-1.00, 0.40, m_coral), (-0.84, 0.50, m_mint)]):
    br = mk_cube(f"OBar_{bi}", 0.11, 0.04, bh, (bx, -0.04, -0.02 + bh / 2), bm, 0.012, 2, parent=olap)
    olap_bars.append((br, bh))

# Right Desktop Monitor (Pie + Lines!)
mk_cube("OMonB", 0.92, 0.10, 0.64, (1.08, -0.06, 0.10), m_slate, 0.04, 2, parent=olap)
mk_cube("OMonS", 0.80, 0.03, 0.52, (1.08, -0.12, 0.10), m_screen, 0.015, 2, parent=olap)
mk_cyl("OPie", 0.15, 0.04, (0.94, -0.15, 0.12), m_blue, rot=(math.pi / 2, 0, 0), verts=22, parent=olap)
mk_cube("OPieC", 0.14, 0.045, 0.14, (1.01, -0.16, 0.18), m_coral, 0.02, 2, parent=olap)
mk_cube("OLine", 0.22, 0.03, 0.08, (1.28, -0.15, 0.16), m_mint, 0.01, 1, parent=olap)

# Cute Analyst ROBOT behind desk + waving magnifying glass!
bot_an = mk_bot("BotAnalyst", (0.0, 0.06, -0.58), m_blue, m_led_c, olap, scale=0.98)
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(-0.38, -0.32, -0.12))
mag = bpy.context.active_object; mag.parent = olap
bpy.ops.mesh.primitive_torus_add(major_radius=0.14, minor_radius=0.032, location=(0, 0, 0.10), rotation=(math.pi / 2, 0, 0))
mg_r = bpy.context.active_object; bpy.ops.object.shade_smooth(); mg_r.data.materials.append(m_amber); mg_r.parent = mag
mk_cyl("MagH", 0.032, 0.22, (0, 0, -0.10), m_wood, verts=14, parent=mag)

# Badge & Summary line
mk_cube("OlapBadge", 1.24, 0.14, 0.30, (1.16, -0.34, 0.68), m_mint, 0.055, 2, parent=olap)
mk_txt("Big Analysis!", (1.16, -0.42, 0.68), 0.14, m_white, 0.01, parent=olap)
mk_cube("OlapSum", 3.58, 0.16, 0.32, (0, -0.30, -1.26), m_cream, 0.06, 2, parent=olap)
mk_txt("Complex Queries • Historical Data • Insights", (0, -0.40, -1.26), 0.135, m_ink, 0.01, parent=olap)

# ══════════════════════════════════════════════════════════════════════════════
# 4. LIVE ANIMATION (EVERY COMPONENT MOVING!)
# ══════════════════════════════════════════════════════════════════════════════
items = [(it_apple, 0.0), (it_milk, 0.33), (it_bread, 0.66)]
for f in range(1, frames + 1, 3):
    t = f / fps
    # OLTP fast conveyor loop
    for it, ph in items:
        u = ((f / frames) * 2.1 + ph) % 1.0
        it.location = (-1.38 + u * 1.16, -0.22, -0.10)
        it.keyframe_insert("location", frame=f)
    # Receipt printing pulse
    rcpt.scale = (1.0, 1.0, 0.60 + 0.45 * (0.5 + 0.5 * math.sin(t * 5.0)))
    rcpt.keyframe_insert("scale", frame=f)
    # Robots bobbing & nodding
    bot_cash.location = (-0.18, 0.14, -0.44 + 0.03 * math.sin(t * 3.4))
    bot_cust.location = (1.28, -0.12, -0.86 + 0.03 * math.sin(t * 3.4 + 1.2))
    bot_an.location = (0.0, 0.06, -0.58 + 0.03 * math.sin(t * 2.4))
    for bb in (bot_cash, bot_cust, bot_an):
        bb.keyframe_insert("location", frame=f)
    # VS medallion pulse
    s_vs = 1.0 + 0.08 * math.sin(t * 3.2)
    vs_piv.scale = (s_vs, s_vs, s_vs)
    vs_piv.keyframe_insert("scale", frame=f)
    # Magnifying glass scanning
    mag.location = (-0.38 + 0.24 * math.sin(t * 2.2), -0.32, -0.12 + 0.08 * math.cos(t * 2.2))
    mag.rotation_euler = (0.0, 0.22 * math.sin(t * 2.2), 0.0)
    mag.keyframe_insert("location", frame=f)
    mag.keyframe_insert("rotation_euler", frame=f)
    # OLAP bars growing dynamically!
    for bi, (br, bh) in enumerate(olap_bars):
        grow = 0.52 + 0.48 * (0.5 + 0.5 * math.sin(t * 2.6 + bi * 0.7))
        br.scale = (1.0, 1.0, grow)
        br.keyframe_insert("scale", frame=f)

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

# Gentle 3D camera dolly
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 42
cam = bpy.data.objects.new("Cam", cam_d)
bpy.context.collection.objects.link(cam)
scene.camera = cam
for f, cx, cy, cz, tz_tgt in [
    (1,              -0.34, -11.9, 0.28, 0.02),
    (frames // 2,     0.22, -11.0, 0.04, 0.00),
    (frames,         -0.05, -11.3, -0.06, 0.00),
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
print("REAL_BEAT5_3D_OK:", out_mp4, out_mp4.stat().st_size, "bytes")
