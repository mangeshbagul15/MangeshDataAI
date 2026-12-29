"""REAL Multi-Object Animated Blender 5.3 3D Diorama: Beat 2 — DATA SOURCES!

Faithfully builds the 4-shelf vertical pastel-clay diorama from the reference image
in pure English, with vibrant colorful clay materials and EVERY component animated:
  - Top curved cream ribbon banner: DATA SOURCES (gentle sway)
  - Shelf 1 (Peach): APP DATABASE — smartphone w/ cart, pulsing wavy arrows,
    4-ring blue DB cylinder w/ blinking LEDs, 3 smiling bobbing server cubes
  - Shelf 2 (Pink): CRM & SAAS — fluffy smiling cloud w/ rosy cheeks + 2 orbiting
    user avatar coins, laptop w/ animated rising bar chart + floating pie chart
  - Shelf 3 (Mint): FILES & CSV — 3 fanned green X spreadsheet sheets, wavy link
    tubes w/ traveling beads, golden folders w/ rising lined documents
  - Shelf 4 (Sky): WEBSITE LOGS — server towers printing curly log receipts,
    2 angled desktop monitors w/ colorful UI screens
  - Continuous colorful S-curve 3D data pipes wrapping Shelf 1 -> 2 -> 3 -> 4 ->
    central funnel arrow, carrying 18 animated clay cube/sphere data packets!
  - Bottom cream banner: COLLECT & EXTRACT! / All Data Sources Ready

Supports --transparent (optional RGBA PNGs for MangeshDataAI Palette Mode);
default renders warm pastel-cream studio cyclorama matching dw_beat1_real_blender_3d.mp4.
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

out_mp4 = Path(cfg.get("output_mp4", r"C:\MageshDataAI\outputs\dw_beat2_data_sources_3d.mp4"))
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

tmp_dir = Path(tempfile.mkdtemp(prefix="b_dw_b2_"))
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
    # Warm pastel peach-cream studio backdrop (deeper ambient so colors POP!)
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


def densify_pipe(pts, steps=36):
    """Build one smooth exact polyline used by BOTH the 3D pipe and moving packets (0 offset!)."""
    if len(pts) < 2:
        return [Vector(pts[0])]
    vecs = [Vector(p) for p in pts]
    out = []
    # Smooth corner-rounding via clamped quadratic Chaikin subdivision (guaranteed inside hull!)
    cur = vecs
    for _ in range(3):
        nxt = [cur[0]]
        for i in range(len(cur) - 1):
            a, b = cur[i], cur[i + 1]
            nxt.append(a.lerp(b, 0.25))
            nxt.append(a.lerp(b, 0.75))
        nxt.append(cur[-1])
        cur = nxt
    # Arc-length resample to exact count
    dists = [0.0]
    for i in range(1, len(cur)):
        dists.append(dists[-1] + (cur[i] - cur[i - 1]).length)
    total = max(1e-6, dists[-1])
    for s in range(steps):
        target = (s / (steps - 1)) * total
        j = 0
        while j < len(dists) - 2 and dists[j + 1] < target:
            j += 1
        span = max(1e-6, dists[j + 1] - dists[j])
        t = (target - dists[j]) / span
        out.append(cur[j].lerp(cur[j + 1], t))
    return out


def mk_tube(name, dense_pts, radius, m):
    """Smooth 3D clay pipe built directly from densified polyline (zero mismatch with packets!)."""
    cd = bpy.data.curves.new(name, "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = radius
    cd.bevel_resolution = 8
    sp = cd.splines.new("POLY")
    sp.points.add(len(dense_pts) - 1)
    for i, v in enumerate(dense_pts):
        sp.points[i].co = (v.x, v.y, v.z, 1.0)
    ob = bpy.data.objects.new(name, cd)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(m)
    return ob


def sample_polyline(dense_pts, u):
    """Exact linear lookup along densified pipe polyline — packet stays dead-center on pipe!"""
    n = len(dense_pts) - 1
    if n <= 0:
        return dense_pts[0]
    s = max(0.0, min(1.0, u)) * n
    i = min(n - 1, int(s))
    return dense_pts[i].lerp(dense_pts[i + 1], s - i)


def animate_pop_in(obj, start_f, end_scale=1.0):
    """Juicy elastic clay pop-in animation."""
    s0 = max(1, start_f)
    s1 = min(frames, s0 + 7)
    s2 = min(frames, s1 + 4)
    obj.scale = (0.001, 0.001, 0.001)
    obj.keyframe_insert("scale", frame=max(1, s0 - 1))
    if s0 == 1:
        obj.scale = (0.001, 0.001, 0.001)
        obj.keyframe_insert("scale", frame=1)
    obj.scale = (end_scale * 1.12, end_scale * 1.12, end_scale * 1.12)
    obj.keyframe_insert("scale", frame=s1)
    obj.scale = (end_scale, end_scale, end_scale)
    obj.keyframe_insert("scale", frame=s2)


# ── Vibrant Saturated Clay Palette (Linear-space tuned so colors truly POP!) ──
m_cream   = clay_mat("Cream",  (0.92, 0.82, 0.62), 0.50, 0.10, 0.14)
m_white   = clay_mat("White",  (0.96, 0.94, 0.90), 0.42, 0.06, 0.18)
m_ink     = clay_mat("Ink",    (0.03, 0.04, 0.06), 0.84, 0.02, 0.04)
m_peach   = clay_mat("Peach",  (0.92, 0.34, 0.08), 0.46, 0.18, 0.18)
m_pink    = clay_mat("Pink",   (0.92, 0.22, 0.34), 0.46, 0.18, 0.18)
m_mint_sh = clay_mat("MintSh", (0.10, 0.64, 0.28), 0.46, 0.18, 0.18)
m_sky_sh  = clay_mat("SkySh",  (0.10, 0.46, 0.86), 0.46, 0.18, 0.18)

m_blue    = clay_mat("Blue",   (0.03, 0.26, 0.84), 0.38, 0.14, 0.30)
m_blue_dk = clay_mat("BlueDk", (0.02, 0.14, 0.52), 0.40, 0.12, 0.26)
m_coral   = clay_mat("Coral",  (0.88, 0.10, 0.08), 0.40, 0.14, 0.26)
m_amber   = clay_mat("Amber",  (0.96, 0.48, 0.01), 0.38, 0.14, 0.30)
m_mint    = clay_mat("Mint",   (0.02, 0.56, 0.24), 0.40, 0.14, 0.26)
m_excel   = clay_mat("Excel",  (0.02, 0.34, 0.14), 0.42, 0.10, 0.22)
m_orange  = clay_mat("Orange", (0.94, 0.28, 0.02), 0.40, 0.14, 0.26)
m_slate   = clay_mat("Slate",  (0.14, 0.17, 0.22), 0.44, 0.12, 0.20)
m_grey    = clay_mat("Grey",   (0.56, 0.60, 0.66), 0.40, 0.12, 0.24)
m_grey_dk = clay_mat("GreyDk", (0.28, 0.32, 0.38), 0.44, 0.10, 0.20)
m_silver  = clay_mat("Silver", (0.82, 0.84, 0.87), 0.28, 0.06, 0.36, metal=0.68)
m_blush   = clay_mat("Blush",  (0.98, 0.56, 0.58), 0.50, 0.06, 0.10)
m_led_on  = clay_mat("LedOn",  (0.99, 0.86, 0.20), 0.25, 0.0, 0.0, em=1.8)
m_led_g   = clay_mat("LedG",   (0.24, 0.96, 0.52), 0.25, 0.0, 0.0, em=1.8)
m_screen  = clay_mat("Screen", (0.94, 0.97, 1.00), 0.35, 0.02, 0.20, em=0.12)

# Soft vertical backdrop plane behind the diorama (subtle warm gradient feel)
if not transparent:
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0, 3.2, 0.0), rotation=(math.pi / 2, 0, 0))
    wall = bpy.context.active_object
    wall.data.materials.append(clay_mat("Backdrop", (0.99, 0.90, 0.77), 0.88, 0.04, 0.0))

# ══════════════════════════════════════════════════════════════════════════════
# 1. TOP CURVED RIBBON BANNER: DATA SOURCES
# ══════════════════════════════════════════════════════════════════════════════
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, -0.05, 3.28))
ribbon_piv = bpy.context.active_object
# Ribbon tails left & right
mk_cube("RibTailL", 0.62, 0.16, 0.44, (-1.62, 0.08, -0.08), m_cream, 0.05, 3, rot=(0, 0.18, 0), parent=ribbon_piv)
mk_cube("RibTailR", 0.62, 0.16, 0.44, (1.62, 0.08, -0.08), m_cream, 0.05, 3, rot=(0, -0.18, 0), parent=ribbon_piv)
mk_cube("RibMain", 3.25, 0.22, 0.64, (0, 0, 0.02), m_cream, 0.10, 4, parent=ribbon_piv)
mk_txt("DATA SOURCES", (0, -0.14, 0.02), 0.34, m_ink, 0.022, parent=ribbon_piv)

for f in range(1, frames + 1, 6):
    t = f / fps
    ribbon_piv.rotation_euler = (0.0, 0.032 * math.sin(t * 2.2), 0.0)
    ribbon_piv.location = (0.0, -0.05, 3.28 + 0.04 * math.sin(t * 1.9))
    ribbon_piv.keyframe_insert("rotation_euler", frame=f)
    ribbon_piv.keyframe_insert("location", frame=f)

# Helper: build a pastel shelf slab + front cream label pill
def make_shelf(name, z, mat, label, start_f):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, z))
    root = bpy.context.active_object
    root.name = name
    mk_cube(f"{name}_Slab", 3.48, 1.02, 0.19, (0, 0, 0), mat, 0.065, 3, parent=root)
    mk_cube(f"{name}_Pill", 1.56, 0.16, 0.31, (0, -0.52, -0.02), m_cream, 0.065, 3, parent=root)
    mk_txt(label, (0, -0.62, -0.02), 0.155, m_ink, 0.012, parent=root)
    animate_pop_in(root, start_f, 1.0)
    return root

# ══════════════════════════════════════════════════════════════════════════════
# 2. SHELF 1 (PEACH): APP DATABASE
# ══════════════════════════════════════════════════════════════════════════════
s1 = make_shelf("Shelf1_AppDB", 1.82, m_peach, "APP DATABASE", start_f=4)

# Smartphone on left
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(-1.16, -0.05, 0.56))
phone = bpy.context.active_object; phone.parent = s1
mk_cube("PhBody", 0.62, 0.12, 0.96, (0, 0, 0), m_slate, 0.06, 3, rot=(0, -0.08, 0), parent=phone)
mk_cube("PhScr", 0.50, 0.025, 0.78, (0, -0.062, 0.02), m_screen, 0.02, 2, rot=(0, -0.08, 0), parent=phone)
# Shopping cart icon on phone screen
mk_cube("CartB", 0.24, 0.02, 0.14, (0.01, -0.082, 0.10), m_blue, 0.015, 2, parent=phone)
mk_cube("CartH", 0.10, 0.02, 0.04, (-0.11, -0.082, 0.18), m_blue, 0.01, 1, parent=phone)
mk_sph("CartW1", 0.032, (-0.06, -0.082, -0.01), m_blue_dk, parent=phone)
mk_sph("CartW2", 0.032, (0.07, -0.082, -0.01), m_blue_dk, parent=phone)
# Coral buy button + home dot
mk_cube("PhBtn", 0.30, 0.025, 0.10, (0, -0.082, -0.18), m_coral, 0.025, 2, parent=phone)
mk_sph("PhHome", 0.035, (0, -0.072, -0.41), m_grey, parent=phone)

# Blue wavy connector arrows phone -> DB
mk_tube("Arr1", densify_pipe([(-0.82, -0.08, 2.52), (-0.64, -0.08, 2.60), (-0.42, -0.08, 2.50)], 18), 0.032, m_blue)
mk_tube("Arr2", densify_pipe([(-0.82, -0.08, 2.26), (-0.62, -0.08, 2.18), (-0.42, -0.08, 2.28)], 18), 0.032, m_amber)

# Stacked 4-ring blue database cylinder
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(-0.02, -0.02, 0.12))
db = bpy.context.active_object; db.parent = s1
db_leds = []
for i in range(4):
    mk_cyl(f"DbR{i}", 0.36, 0.17, (0, 0, 0.10 + i * 0.21), m_blue if i % 2 == 0 else m_blue_dk, verts=32, parent=db)
    led = mk_sph(f"DbLed{i}", 0.032, (0.20, -0.32, 0.10 + i * 0.21), m_led_on if i % 2 == 0 else m_led_g, parent=db)
    db_leds.append(led)
mk_cyl("DbCap", 0.34, 0.05, (0, 0, 0.84), m_sky_sh, verts=32, parent=db)

# 3 cute smiling stacked server cubes on right
def mk_smile_cube(name, loc, parent):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=loc)
    cb = bpy.context.active_object; cb.parent = parent
    mk_cube(f"{name}_B", 0.44, 0.38, 0.36, (0, 0, 0), m_grey, 0.06, 3, parent=cb)
    mk_sph(f"{name}_EL", 0.028, (-0.09, -0.195, 0.06), m_ink, parent=cb)
    mk_sph(f"{name}_ER", 0.028, (0.09, -0.195, 0.06), m_ink, parent=cb)
    mk_cube(f"{name}_M", 0.10, 0.015, 0.025, (0, -0.195, -0.03), m_ink, 0.008, 1, parent=cb)
    mk_cube(f"{name}_V1", 0.14, 0.015, 0.02, (-0.08, -0.195, -0.11), m_grey_dk, 0.005, 1, parent=cb)
    return cb

c1 = mk_smile_cube("SvC1", (0.76, -0.02, 0.28), s1)
c2 = mk_smile_cube("SvC2", (1.24, -0.02, 0.28), s1)
c3 = mk_smile_cube("SvC3", (1.00, -0.02, 0.65), s1)

for f in range(1, frames + 1, 5):
    t = f / fps
    phone.rotation_euler = (0.04 * math.sin(t * 2.5), -0.06 + 0.05 * math.sin(t * 2.1), 0.0)
    phone.keyframe_insert("rotation_euler", frame=f)
    db.location = (-0.02, -0.02, 0.12 + 0.035 * math.sin(t * 2.4))
    db.keyframe_insert("location", frame=f)
    for i, led in enumerate(db_leds):
        s_led = 1.35 if (int(t * 6) % 4 == i) else 0.78
        led.scale = (s_led, s_led, s_led)
        led.keyframe_insert("scale", frame=f)
    c1.location = (0.76, -0.02, 0.28 + 0.022 * math.sin(t * 2.6))
    c2.location = (1.24, -0.02, 0.28 + 0.022 * math.sin(t * 2.6 + 1.2))
    c3.location = (1.00, -0.02, 0.65 + 0.032 * math.sin(t * 2.6 + 2.1))
    for cc in (c1, c2, c3):
        cc.keyframe_insert("location", frame=f)

# ══════════════════════════════════════════════════════════════════════════════
# 3. SHELF 2 (PINK): CRM & SAAS
# ══════════════════════════════════════════════════════════════════════════════
s2 = make_shelf("Shelf2_CRM", 0.42, m_pink, "CRM & SAAS", start_f=14)

# Cute smiling fluffy white cloud on left
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(-0.98, -0.05, 0.48))
cloud = bpy.context.active_object; cloud.parent = s2
for ox, oz, rr in [(0.0, 0.02, 0.30), (-0.28, -0.06, 0.22), (0.28, -0.06, 0.22), (-0.12, 0.18, 0.19), (0.14, 0.16, 0.18)]:
    mk_sph(f"Cl_{ox}", rr, (ox, 0, oz), m_white, scale=(1.0, 0.65, 0.95), parent=cloud)
mk_sph("ClEL", 0.032, (-0.11, -0.22, 0.04), m_ink, parent=cloud)
mk_sph("ClER", 0.032, (0.11, -0.22, 0.04), m_ink, parent=cloud)
mk_sph("ClBL", 0.045, (-0.20, -0.20, -0.04), m_blush, scale=(1.0, 0.35, 0.7), parent=cloud)
mk_sph("ClBR", 0.045, (0.20, -0.20, -0.04), m_blush, scale=(1.0, 0.35, 0.7), parent=cloud)
mk_cube("ClM", 0.11, 0.02, 0.028, (0, -0.225, -0.04), m_ink, 0.01, 1, parent=cloud)

# 2 floating avatar user badges (blue & amber coins)
def mk_avatar(name, loc, m_coin, parent):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=loc)
    av = bpy.context.active_object; av.parent = parent
    mk_cyl(f"{name}_C", 0.18, 0.08, (0, 0, 0), m_coin, rot=(math.pi / 2, 0, 0), verts=28, parent=av)
    mk_sph(f"{name}_H", 0.055, (0, -0.048, 0.05), m_white, parent=av)
    mk_cube(f"{name}_S", 0.14, 0.025, 0.07, (0, -0.048, -0.06), m_white, 0.03, 2, parent=av)
    return av

av1 = mk_avatar("AvBlue", (-0.30, -0.02, 0.76), m_blue, s2)
av2 = mk_avatar("AvYel", (-0.08, -0.02, 0.34), m_amber, s2)
# Link rods from cloud to avatars
mk_cube("Rod1", 0.42, 0.035, 0.035, (-0.54, 0.0, 0.66), m_grey_dk, 0.01, 1, rot=(0, -0.35, 0), parent=s2)
mk_cube("Rod2", 0.56, 0.035, 0.035, (-0.44, 0.0, 0.38), m_grey_dk, 0.01, 1, rot=(0, 0.18, 0), parent=s2)

# Laptop + rising bars + floating pie chart on right
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.94, -0.02, 0.14))
lap = bpy.context.active_object; lap.parent = s2
mk_cube("LapBase", 0.92, 0.56, 0.07, (0, -0.08, 0.04), m_silver, 0.025, 2, rot=(0.12, 0, 0), parent=lap)
mk_cube("LapLid", 0.88, 0.06, 0.58, (0, 0.18, 0.34), m_slate, 0.03, 2, rot=(-0.10, 0, 0), parent=lap)
mk_cube("LapScr", 0.78, 0.025, 0.48, (0, 0.14, 0.34), m_screen, 0.015, 2, rot=(-0.10, 0, 0), parent=lap)
bars = []
for bi, (bx, bh, bm) in enumerate([(-0.22, 0.14, m_mint), (-0.07, 0.24, m_amber), (0.08, 0.30, m_coral), (0.23, 0.38, m_blue)]):
    br = mk_cube(f"LapBar{bi}", 0.10, 0.03, bh, (bx, 0.11, 0.15 + bh / 2), bm, 0.012, 2, parent=lap)
    bars.append((br, bh))

# Floating pie chart window above-left of laptop
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.48, 0.12, 0.78))
pie_win = bpy.context.active_object; pie_win.parent = s2
mk_cube("PieCard", 0.62, 0.06, 0.44, (0, 0, 0), m_white, 0.035, 2, parent=pie_win)
mk_cyl("PieMain", 0.14, 0.04, (-0.12, -0.04, -0.02), m_blue, rot=(math.pi / 2, 0, 0), verts=24, parent=pie_win)
mk_cube("PieCut", 0.14, 0.045, 0.13, (-0.05, -0.045, 0.05), m_coral, 0.02, 2, parent=pie_win)
for li, lz in enumerate((0.06, -0.02, -0.10)):
    mk_cube(f"PieL{li}", 0.20, 0.02, 0.032, (0.14, -0.04, lz), m_grey_dk if li > 0 else m_amber, 0.01, 1, parent=pie_win)

for f in range(1, frames + 1, 5):
    t = f / fps
    cloud.location = (-0.98, -0.05, 0.48 + 0.05 * math.sin(t * 2.0))
    cloud.keyframe_insert("location", frame=f)
    av1.location = (-0.30, -0.02, 0.76 + 0.06 * math.sin(t * 2.3 + 0.6))
    av2.location = (-0.08, -0.02, 0.34 + 0.05 * math.sin(t * 2.1 + 1.8))
    av1.keyframe_insert("location", frame=f)
    av2.keyframe_insert("location", frame=f)
    pie_win.location = (0.48, 0.12, 0.78 + 0.045 * math.sin(t * 1.9 + 1.0))
    pie_win.keyframe_insert("location", frame=f)
    for bi, (br, bh) in enumerate(bars):
        grow = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(t * 2.4 + bi * 0.7))
        br.scale = (1.0, 1.0, grow)
        br.keyframe_insert("scale", frame=f)

# ══════════════════════════════════════════════════════════════════════════════
# 4. SHELF 3 (MINT): FILES & CSV
# ══════════════════════════════════════════════════════════════════════════════
s3 = make_shelf("Shelf3_Files", -0.98, m_mint_sh, "FILES & CSV", start_f=24)

# 3 fanned green Excel / CSV sheets on left
sheets = []
for si, (sx, sy, sz, rot_z) in enumerate([(-1.22, -0.06, 0.46, 0.08), (-0.82, 0.02, 0.54, -0.04), (-0.42, 0.08, 0.46, -0.10)]):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(sx, sy, sz))
    sh = bpy.context.active_object; sh.parent = s3
    mk_cube(f"ShP{si}", 0.52, 0.06, 0.62, (0, 0, 0), m_white, 0.03, 2, rot=(0, rot_z, 0), parent=sh)
    mk_cube(f"ShH{si}", 0.52, 0.07, 0.14, (0, -0.005, 0.24), m_excel, 0.02, 2, rot=(0, rot_z, 0), parent=sh)
    mk_txt("X", (-0.14, -0.048, 0.24), 0.135, m_white, 0.010, parent=sh)
    # Mini spreadsheet grid bars
    for gi in range(3):
        mk_cube(f"ShG{si}_{gi}", 0.36, 0.02, 0.035, (0, -0.035, 0.04 - gi * 0.10), m_mint, 0.008, 1, parent=sh)
    sheets.append(sh)

# 2 golden clay folders + rising white lined docs on right
docs = []
for fi, (fx, fy, fz) in enumerate([(0.68, -0.06, 0.36), (1.14, 0.08, 0.46)]):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(fx, fy, fz))
    fd = bpy.context.active_object; fd.parent = s3
    mk_cube(f"FdB{fi}", 0.52, 0.16, 0.38, (0, 0, 0), m_amber, 0.035, 2, parent=fd)
    mk_cube(f"FdT{fi}", 0.22, 0.16, 0.09, (-0.14, 0, 0.21), m_amber, 0.02, 2, parent=fd)
    dc = mk_cube(f"FdDoc{fi}", 0.38, 0.04, 0.48, (0.04, 0.02, 0.26), m_white, 0.02, 2, parent=fd)
    for li in range(3):
        mk_cube(f"DcL{fi}_{li}", 0.26, 0.02, 0.022, (0.0, -0.025, 0.12 - li * 0.09), m_grey_dk, 0.004, 1, parent=dc)
    docs.append(dc)

for f in range(1, frames + 1, 5):
    t = f / fps
    for si, sh in enumerate(sheets):
        sh.rotation_euler = (0.0, 0.045 * math.sin(t * 2.1 + si * 0.9), 0.0)
        sh.keyframe_insert("rotation_euler", frame=f)
    for fi, dc in enumerate(docs):
        dc.location = (0.04, 0.02, 0.22 + 0.09 * (0.5 + 0.5 * math.sin(t * 2.2 + fi * 1.4)))
        dc.keyframe_insert("location", frame=f)

# ══════════════════════════════════════════════════════════════════════════════
# 5. SHELF 4 (SKY BLUE): WEBSITE LOGS
# ══════════════════════════════════════════════════════════════════════════════
s4 = make_shelf("Shelf4_Logs", -2.36, m_sky_sh, "WEBSITE LOGS", start_f=34)

# Server towers left & right printing curly paper log receipts!
receipts = []
for ti, tx in enumerate((-1.26, 1.26)):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(tx, -0.02, 0.46))
    tw = bpy.context.active_object; tw.parent = s4
    mk_cube(f"TwM{ti}", 0.40, 0.40, 0.72, (0, 0, 0), m_slate if ti == 0 else m_grey, 0.045, 3, parent=tw)
    mk_cube(f"TwD1_{ti}", 0.26, 0.02, 0.05, (0, -0.205, 0.18), m_grey_dk, 0.01, 1, parent=tw)
    mk_cube(f"TwD2_{ti}", 0.26, 0.02, 0.05, (0, -0.205, 0.06), m_grey_dk, 0.01, 1, parent=tw)
    mk_sph(f"TwLed{ti}", 0.032, (-0.08, -0.21, -0.20), m_led_g, parent=tw)
    # Paper receipt flowing out
    rx_off = 0.22 if ti == 0 else -0.22
    rc = mk_cube(f"Rc{ti}", 0.24, 0.035, 0.46, (rx_off, -0.18, -0.10), m_white, 0.015, 2, rot=(0.24, 0, 0), parent=tw)
    for li in range(4):
        mk_cube(f"RcL{ti}_{li}", 0.16, 0.015, 0.022, (0, -0.02, 0.14 - li * 0.085), m_grey_dk, 0.004, 1, parent=rc)
    receipts.append(rc)

# 2 angled desktop monitors in center
mons = []
for mi, (mx, ry, ui_col) in enumerate([(-0.44, 0.12, m_blue), (0.44, -0.12, m_coral)]):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(mx, 0.0, 0.40))
    mn = bpy.context.active_object; mn.parent = s4
    mk_cube(f"MnSt{mi}", 0.12, 0.12, 0.18, (0, 0.04, -0.22), m_grey_dk, 0.02, 2, parent=mn)
    mk_cube(f"MnBase{mi}", 0.34, 0.24, 0.05, (0, 0.02, -0.30), m_grey, 0.02, 2, parent=mn)
    mk_cube(f"MnB{mi}", 0.64, 0.08, 0.46, (0, 0, 0.02), m_slate, 0.035, 2, rot=(0, 0, ry), parent=mn)
    mk_cube(f"MnS{mi}", 0.54, 0.025, 0.36, (0, -0.042, 0.02), m_screen, 0.015, 2, rot=(0, 0, ry), parent=mn)
    mk_cube(f"MnUI{mi}", 0.18, 0.02, 0.22, (-0.12, -0.055, 0.02), ui_col, 0.012, 1, parent=mn)
    mk_cube(f"MnUI2_{mi}", 0.20, 0.02, 0.07, (0.12, -0.055, 0.06), m_mint, 0.01, 1, parent=mn)
    mons.append(mn)

for f in range(1, frames + 1, 5):
    t = f / fps
    for ti, rc in enumerate(receipts):
        grow = 0.65 + 0.35 * (0.5 + 0.5 * math.sin(t * 2.5 + ti * 1.5))
        rc.scale = (1.0, 1.0, grow)
        rc.keyframe_insert("scale", frame=f)
    for mi, mn in enumerate(mons):
        mn.location = (-0.44 if mi == 0 else 0.44, 0.0, 0.40 + 0.03 * math.sin(t * 2.0 + mi))
        mn.keyframe_insert("location", frame=f)

# ══════════════════════════════════════════════════════════════════════════════
# 6. COLORFUL S-CURVE 3D PIPES + LIVE TRAVELING DATA PACKETS!
# ══════════════════════════════════════════════════════════════════════════════
pipe_specs = [
    # Right side: Shelf 1 -> Shelf 2
    ([(1.52, 0.0, 2.08), (1.92, 0.0, 1.98), (1.98, 0.0, 1.18), (1.90, 0.0, 0.56), (1.42, 0.0, 0.48)], 0.044, m_coral, m_blue),
    ([(1.52, 0.0, 1.92), (1.76, 0.0, 1.84), (1.82, 0.0, 1.18), (1.74, 0.0, 0.66), (1.42, 0.0, 0.60)], 0.044, m_blue, m_amber),
    # Left side: Shelf 2 -> Shelf 3
    ([(-1.42, 0.0, 0.56), (-1.94, 0.0, 0.46), (-2.00, 0.0, -0.32), (-1.92, 0.0, -0.84), (-1.46, 0.0, -0.92)], 0.044, m_coral, m_amber),
    ([(-1.42, 0.0, 0.40), (-1.78, 0.0, 0.30), (-1.84, 0.0, -0.32), (-1.76, 0.0, -0.72), (-1.46, 0.0, -0.78)], 0.044, m_mint, m_blue),
    # Right side: Shelf 3 -> Shelf 4 / Bottom
    ([(1.48, 0.0, -0.82), (1.92, 0.0, -0.92), (1.98, 0.0, -1.68), (1.90, 0.0, -2.26), (1.46, 0.0, -2.34)], 0.044, m_mint, m_coral),
    ([(1.48, 0.0, -0.98), (1.76, 0.0, -1.08), (1.82, 0.0, -1.68), (1.74, 0.0, -2.14), (1.46, 0.0, -2.20)], 0.044, m_amber, m_blue),
    # Bottom funnel merge (Shelf 4 -> Center arrow!)
    ([(-1.46, 0.0, -2.32), (-1.82, 0.0, -2.52), (-1.62, 0.0, -2.92), (-0.18, 0.0, -2.94), (-0.08, 0.0, -3.08)], 0.042, m_blue, m_amber),
    ([(-0.92, 0.0, -2.44), (-0.98, 0.0, -2.84), (-0.12, 0.0, -2.88), (-0.04, 0.0, -3.08)], 0.040, m_coral, m_blue),
    ([(0.0, 0.0, -2.46), (0.0, 0.0, -2.76), (0.0, 0.0, -3.08)], 0.042, m_mint, m_amber),
    ([(0.92, 0.0, -2.44), (0.98, 0.0, -2.84), (0.12, 0.0, -2.88), (0.04, 0.0, -3.08)], 0.040, m_amber, m_coral),
    ([(1.46, 0.0, -2.32), (1.82, 0.0, -2.52), (1.62, 0.0, -2.92), (0.18, 0.0, -2.94), (0.08, 0.0, -3.08)], 0.042, m_coral, m_mint),
    # Shelf 3 horizontal link: Excel sheets -> Golden folders
    ([(-0.18, -0.04, -0.52), (0.08, -0.04, -0.44), (0.28, -0.04, -0.58), (0.50, -0.04, -0.54)], 0.034, m_blue, m_orange),
    ([(-0.18, -0.04, -0.68), (0.08, -0.04, -0.74), (0.28, -0.04, -0.64), (0.50, -0.04, -0.68)], 0.034, m_amber, m_blue),
]

for idx, (pts, rad, p_mat, pkt_mat) in enumerate(pipe_specs):
    dpts = densify_pipe(pts, 40)
    mk_tube(f"Pipe_{idx}", dpts, rad, p_mat)
    # 2 animated data packets gliding dead-center along every pipe!
    for k in range(2):
        if (idx + k) % 2 == 0:
            pk = mk_cube(f"Pkt_{idx}_{k}", 0.135, 0.135, 0.135, dpts[0], pkt_mat, 0.030, 2)
        else:
            pk = mk_sph(f"Pkt_{idx}_{k}", 0.078, dpts[0], pkt_mat)
        phase = (k * 0.5 + idx * 0.13) % 1.0
        for f in range(1, frames + 1, 3):
            u = ((f / frames) * 1.45 + phase) % 1.0
            pk.location = sample_polyline(dpts, u)
            pk.rotation_euler = (u * 6.0, u * 4.0, 0.0)
            pk.keyframe_insert("location", frame=f)
            pk.keyframe_insert("rotation_euler", frame=f)

# Central grey collar + downward clay arrow at funnel exit
mk_cube("FunnelCollar", 0.44, 0.24, 0.12, (0, -0.02, -2.98), m_grey, 0.04, 2)
bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.16, radius2=0.01, depth=0.22, location=(0, -0.02, -3.14), rotation=(math.pi, 0, 0))
arrow = bpy.context.active_object
bpy.ops.object.shade_smooth()
arrow.data.materials.append(m_grey)

# ══════════════════════════════════════════════════════════════════════════════
# 7. BOTTOM BANNER PILL (PURE ENGLISH!)
# ══════════════════════════════════════════════════════════════════════════════
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, -0.05, -3.56))
bot_piv = bpy.context.active_object
mk_cube("BotBanner", 3.30, 0.22, 0.68, (0, 0, 0), m_cream, 0.10, 4, parent=bot_piv)
mk_txt("COLLECT & EXTRACT!", (0, -0.13, 0.09), 0.24, m_ink, 0.016, parent=bot_piv)
mk_txt("All Data Sources Ready", (0, -0.13, -0.16), 0.145, m_slate, 0.010, parent=bot_piv)
animate_pop_in(bot_piv, start_f=42, end_scale=1.0)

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
print("REAL_BEAT2_3D_OK:", out_mp4, out_mp4.stat().st_size, "bytes")
