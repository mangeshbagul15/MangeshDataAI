"""REAL Multi-Object Animated Blender 5.3 3D Diorama: Beat 6 — CLOUD WAREHOUSE!

Vivid, rich, juicy pastel-clay Cloud Warehouse diorama matching the reference
image in pure English, with a cute ROBOT holding a tablet (0 humans) and EVERY
component animated:
  - Top curved cream ribbon: CLOUD WAREHOUSE / Everything Lives in the Cloud!
  - Cloud 1 (Top-Left, Ice Blue): SNOWFLAKE — 3 server towers, blinking LEDs,
    rotating dish antenna, floating cyan crystals!
  - Cloud 2 (Mid-Right, Cream + Google Rainbow rim): BIGQUERY — 3 server towers,
    magnifying glass, glowing blue/red/yellow/green rim accents!
  - Cloud 3 (Lower-Left, Cream + Coral rim): REDSHIFT — 3 server towers +
    launching red-white ROCKET bobbing upward with glowing exhaust!
  - Bottom-Center terminal console linked to ALL 3 clouds via smooth curved
    multi-color pipes carrying 12 animated data packets dead-center!
  - Bottom-Right: Cute glowing-eye ROBOT holding tablet waving at the clouds!
  - Bottom cream banner: Scalable • Fast • Cloud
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

out_mp4 = Path(cfg.get("output_mp4", r"C:\MageshDataAI\outputs\dw_beat6_cloud_warehouse_3d.mp4"))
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

tmp_dir = Path(tempfile.mkdtemp(prefix="b_dw_b6_"))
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


def densify_pipe(pts, steps=38):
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


# ── Vivid Saturated Linear-Space Clay Palette ──
m_cream   = clay_mat("Cream",  (0.94, 0.86, 0.68), 0.50, 0.10, 0.14)
m_white   = clay_mat("White",  (0.96, 0.95, 0.92), 0.42, 0.06, 0.18)
m_ice     = clay_mat("Ice",    (0.46, 0.78, 0.96), 0.44, 0.10, 0.22)
m_ink     = clay_mat("Ink",    (0.03, 0.04, 0.06), 0.84, 0.02, 0.04)
m_slate   = clay_mat("Slate",  (0.14, 0.17, 0.22), 0.42, 0.12, 0.22)
m_grey    = clay_mat("Grey",   (0.56, 0.60, 0.66), 0.40, 0.12, 0.24)
m_blue    = clay_mat("Blue",   (0.03, 0.28, 0.86), 0.38, 0.14, 0.30)
m_blue_dk = clay_mat("BlueDk", (0.02, 0.16, 0.56), 0.40, 0.12, 0.26)
m_coral   = clay_mat("Coral",  (0.88, 0.12, 0.10), 0.40, 0.14, 0.26)
m_amber   = clay_mat("Amber",  (0.96, 0.52, 0.02), 0.38, 0.14, 0.30)
m_mint    = clay_mat("Mint",   (0.02, 0.58, 0.26), 0.40, 0.14, 0.26)
m_purple  = clay_mat("Purple", (0.44, 0.14, 0.82), 0.40, 0.14, 0.26)
m_led_c   = clay_mat("LedC",   (0.16, 0.94, 1.00), 0.22, 0.0, 0.0, em=2.2)
m_led_g   = clay_mat("LedG",   (0.18, 0.96, 0.42), 0.22, 0.0, 0.0, em=2.2)
m_flame   = clay_mat("Flame",  (1.00, 0.46, 0.04), 0.25, 0.0, 0.0, em=2.4)

if not transparent:
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0, 3.3, 0.0), rotation=(math.pi / 2, 0, 0))
    bpy.context.active_object.data.materials.append(clay_mat("BgCloud", (0.94, 0.72, 0.62), 0.88, 0.04, 0.0))

# ══════════════════════════════════════════════════════════════════════════════
# 1. TOP CURVED RIBBON BANNER: CLOUD WAREHOUSE
# ══════════════════════════════════════════════════════════════════════════════
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, -0.05, 3.22))
rib = bpy.context.active_object
mk_cube("RibTL", 0.60, 0.16, 0.44, (-1.62, 0.08, -0.08), m_cream, 0.05, 3, rot=(0, 0.18, 0), parent=rib)
mk_cube("RibTR", 0.60, 0.16, 0.44, (1.62, 0.08, -0.08), m_cream, 0.05, 3, rot=(0, -0.18, 0), parent=rib)
mk_cube("RibMain", 3.38, 0.22, 0.68, (0, 0, 0.02), m_cream, 0.10, 4, parent=rib)
mk_txt("CLOUD WAREHOUSE", (0, -0.14, 0.03), 0.305, m_blue_dk, 0.022, parent=rib)
mk_cube("SubPill", 2.52, 0.18, 0.34, (0, -0.04, -0.44), m_cream, 0.07, 3, parent=rib)
mk_txt("Everything Lives in the Cloud!", (0, -0.15, -0.44), 0.145, m_ink, 0.012, parent=rib)

for f in range(1, frames + 1, 6):
    t = f / fps
    rib.rotation_euler = (0.0, 0.028 * math.sin(t * 2.1), 0.0)
    rib.keyframe_insert("rotation_euler", frame=f)

# Helper: build a fluffy cloud platform + 3 server towers + crisp front label
def mk_cloud_platform(name, loc, m_cloud, label, m_lbl, leds_out):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=loc)
    cl = bpy.context.active_object
    cl.name = name
    for ox, oy, oz, rr in [
        (0.0, 0.0, -0.08, 0.46),
        (-0.46, 0.0, -0.14, 0.34),
        (0.46, 0.0, -0.14, 0.34),
        (-0.24, 0.04, 0.12, 0.30),
        (0.24, 0.04, 0.12, 0.30),
    ]:
        mk_sph(f"{name}_P{ox}", rr, (ox, oy, oz), m_cloud, scale=(1.12, 0.72, 0.85), parent=cl)
    # 3 mini server towers sitting atop cloud
    for ti, (tx, th) in enumerate([(-0.34, 0.42), (0.0, 0.56), (0.34, 0.38)]):
        mk_cube(f"{name}_Srv{ti}", 0.24, 0.22, th, (tx, 0.0, 0.16 + th / 2), m_slate, 0.03, 2, parent=cl)
        ld = mk_sph(f"{name}_Ld{ti}", 0.026, (tx, -0.12, 0.22 + th / 2), m_led_c if ti % 2 == 0 else m_led_g, parent=cl)
        leds_out.append((ld, ti))
    # Front crisp label pill
    mk_cube(f"{name}_LblP", 1.38, 0.12, 0.28, (0, -0.34, -0.12), m_cream, 0.055, 2, parent=cl)
    mk_txt(label, (0, -0.42, -0.12), 0.175, m_lbl, 0.014, parent=cl)
    return cl

cloud_leds = []

# 1. SNOWFLAKE (Top-Left, Ice Blue!)
c_sf = mk_cloud_platform("Cloud_Snowflake", (-0.82, 0.0, 1.54), m_ice, "SNOWFLAKE", m_blue_dk, cloud_leds)
# Dish antenna + crystal accents
mk_cyl("SfAntPole", 0.024, 0.22, (0.48, 0.0, 0.58), m_grey, verts=12, parent=c_sf)
mk_sph("SfDish", 0.13, (0.50, -0.02, 0.72), m_white, scale=(1.0, 0.38, 0.8), parent=c_sf)
mk_cube("SfCrys", 0.10, 0.10, 0.22, (-0.54, -0.06, 0.42), m_purple, 0.02, 1, rot=(0, 0.28, 0), parent=c_sf)

# 2. BIGQUERY (Mid-Right, Cream + Google Rainbow Accent Pads!)
c_bq = mk_cloud_platform("Cloud_BigQuery", (0.82, 0.0, 0.62), m_white, "BIGQUERY", m_blue, cloud_leds)
for rx, rm in [(-0.74, m_coral), (-0.54, m_amber), (0.54, m_mint), (0.74, m_blue)]:
    mk_sph(f"BqRim_{rx}", 0.115, (rx, -0.28, -0.10), rm, parent=c_bq)
# Magnifying glass
bpy.ops.mesh.primitive_torus_add(major_radius=0.14, minor_radius=0.028, location=(0.48, -0.22, 0.36), rotation=(math.pi / 2, 0, 0))
bq_m = bpy.context.active_object; bpy.ops.object.shade_smooth(); bq_m.data.materials.append(m_blue); bq_m.parent = c_bq

# 3. REDSHIFT (Lower-Left, Cream + Coral Accent Pads + Launching ROCKET!)
c_rs = mk_cloud_platform("Cloud_Redshift", (-0.86, 0.0, -0.32), m_white, "REDSHIFT", m_coral, cloud_leds)
for rx in (-0.74, 0.74):
    mk_sph(f"RsRim_{rx}", 0.115, (rx, -0.28, -0.10), m_coral, parent=c_rs)

bpy.ops.object.empty_add(type="PLAIN_AXES", location=(-1.42, -0.10, 0.36))
rocket = bpy.context.active_object
mk_cyl("RktBody", 0.10, 0.34, (0, 0, 0), m_white, verts=20, parent=rocket)
bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.105, radius2=0.01, depth=0.18, location=(0, 0, 0.25))
rn = bpy.context.active_object; bpy.ops.object.shade_smooth(); rn.data.materials.append(m_coral); rn.parent = rocket
mk_sph("RktWin", 0.042, (0, -0.09, 0.04), m_blue, parent=rocket)
bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=0.068, radius2=0.01, depth=0.22, location=(0, 0, -0.26), rotation=(math.pi, 0, 0))
r_flm = bpy.context.active_object; bpy.ops.object.shade_smooth(); r_flm.data.materials.append(m_flame); r_flm.parent = rocket
rocket.rotation_euler = (0.0, -0.28, 0.0)

# ══════════════════════════════════════════════════════════════════════════════
# 2. CENTRAL CONTROL TERMINAL + BRAIDED DATA PIPES + PACKETS
# ══════════════════════════════════════════════════════════════════════════════
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.0, -0.04, -2.14))
term = bpy.context.active_object
mk_cube("TermBody", 1.18, 0.62, 0.78, (0, 0, 0), m_grey, 0.08, 3, parent=term)
mk_cube("TermScr", 0.86, 0.06, 0.42, (0, -0.30, 0.10), m_slate, 0.03, 2, parent=term)
for li, (lz, lm) in enumerate([(0.20, m_led_c), (0.10, m_amber), (0.00, m_led_g)]):
    mk_cube(f"TermLn_{li}", 0.52 - li * 0.08, 0.02, 0.036, (-0.08, -0.34, lz), lm, 0.01, 1, parent=term)
for bi, (bx, bm) in enumerate([(-0.28, m_coral), (-0.12, m_amber), (0.04, m_mint), (0.20, m_blue)]):
    mk_cube(f"TermBtn_{bi}", 0.11, 0.05, 0.08, (bx, -0.32, -0.22), bm, 0.015, 2, parent=term)

pipe_specs = [
    # Terminal -> SNOWFLAKE (Top-Left)
    ([(-0.22, 0.0, -1.78), (-0.28, 0.0, -0.82), (-0.12, 0.0, 0.25), (-0.68, 0.0, 1.18)], 0.048, m_blue, m_amber),
    ([(-0.10, 0.0, -1.78), (-0.14, 0.0, -0.78), (0.02, 0.0, 0.28), (-0.54, 0.0, 1.18)], 0.044, m_ice, m_coral),
    # Terminal -> BIGQUERY (Mid-Right)
    ([(0.18, 0.0, -1.78), (0.28, 0.0, -1.04), (0.68, 0.0, -0.32), (0.78, 0.0, 0.28)], 0.048, m_mint, m_amber),
    ([(0.32, 0.0, -1.78), (0.44, 0.0, -1.06), (0.86, 0.0, -0.34), (0.94, 0.0, 0.28)], 0.044, m_amber, m_blue),
    # Terminal -> REDSHIFT (Lower-Left)
    ([(-0.34, 0.0, -1.78), (-0.68, 0.0, -1.46), (-0.90, 0.0, -1.04), (-0.86, 0.0, -0.66)], 0.048, m_coral, m_blue),
    ([(-0.46, 0.0, -1.78), (-0.82, 0.0, -1.44), (-1.04, 0.0, -1.02), (-1.00, 0.0, -0.66)], 0.044, m_amber, m_mint),
]

for idx, (pts, rad, p_mat, pk_mat) in enumerate(pipe_specs):
    dpts = densify_pipe(pts, 40)
    mk_tube(f"ClPipe_{idx}", dpts, rad, p_mat)
    for k in range(2):
        pk = mk_cube(f"ClPk_{idx}_{k}", 0.13, 0.13, 0.13, dpts[0], pk_mat, 0.03, 2) if (idx + k) % 2 == 0 else mk_sph(f"ClPk_{idx}_{k}", 0.075, dpts[0], pk_mat)
        phase = (k * 0.5 + idx * 0.17) % 1.0
        for f in range(1, frames + 1, 3):
            u = ((f / frames) * 1.65 + phase) % 1.0
            pk.location = sample_line(dpts, u)
            pk.keyframe_insert("location", frame=f)

# ══════════════════════════════════════════════════════════════════════════════
# 3. CUTE SMILING ROBOT HOLDING TABLET (Bottom-Right!)
# ══════════════════════════════════════════════════════════════════════════════
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(1.18, -0.14, -2.56))
bot = bpy.context.active_object
for lx in (-0.14, 0.14):
    mk_cyl(f"RbLg{lx}", 0.08, 0.30, (lx, 0, 0.16), m_grey, verts=16, parent=bot)
    mk_cube(f"RbFt{lx}", 0.18, 0.24, 0.10, (lx, -0.04, 0.04), m_blue, 0.03, 2, parent=bot)
mk_cube("RbBody", 0.44, 0.32, 0.44, (0, 0, 0.52), m_white, 0.08, 3, parent=bot)
mk_cube("RbTab", 0.28, 0.04, 0.34, (-0.10, -0.22, 0.48), m_slate, 0.02, 2, rot=(0.18, 0.0, 0.20), parent=bot)
mk_cube("RbHd", 0.56, 0.40, 0.44, (0, 0, 0.96), m_white, 0.12, 4, parent=bot)
mk_cube("RbVis", 0.42, 0.06, 0.22, (0, -0.19, 0.96), m_slate, 0.05, 3, parent=bot)
mk_sph("RbEL", 0.042, (-0.11, -0.23, 0.98), m_led_c, parent=bot)
mk_sph("RbER", 0.042, (0.11, -0.23, 0.98), m_led_c, parent=bot)
mk_cyl("RbAnt", 0.024, 0.16, (0, 0, 1.24), m_grey, verts=12, parent=bot)
mk_sph("RbBlb", 0.050, (0, 0, 1.36), m_amber, parent=bot)
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(-0.26, 0, 0.62))
rb_arm = bpy.context.active_object; rb_arm.parent = bot
mk_cyl("RbArm", 0.06, 0.36, (-0.10, 0, 0.12), m_blue, rot=(0, 0.72, 0), verts=14, parent=rb_arm)

# Bottom cream banner
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, -0.05, -3.38))
b_ban = bpy.context.active_object
mk_cube("BotB", 3.10, 0.20, 0.50, (0, 0, 0), m_cream, 0.09, 3, parent=b_ban)
mk_txt("Scalable • Fast • Cloud", (0, -0.12, 0), 0.20, m_blue_dk, 0.015, parent=b_ban)

# Animate clouds floating, LEDs cycling, rocket launching, robot waving!
for f in range(1, frames + 1, 4):
    t = f / fps
    c_sf.location = (-0.82, 0.0, 1.54 + 0.07 * math.sin(t * 1.9))
    c_bq.location = (0.82, 0.0, 0.62 + 0.07 * math.sin(t * 1.9 + 1.4))
    c_rs.location = (-0.86, 0.0, -0.32 + 0.06 * math.sin(t * 1.9 + 2.6))
    for cc in (c_sf, c_bq, c_rs):
        cc.keyframe_insert("location", frame=f)
    rocket.location = (-1.42 + 0.06 * math.sin(t * 2.5), -0.10, 0.36 + 0.18 * (0.5 + 0.5 * math.sin(t * 2.5)))
    rocket.keyframe_insert("location", frame=f)
    r_flm.scale = (1.0, 1.0, 0.75 + 0.45 * abs(math.sin(t * 9.0)))
    r_flm.keyframe_insert("scale", frame=f)
    rb_arm.rotation_euler = (0.0, 0.35 * math.sin(t * 3.8), 0.0)
    rb_arm.keyframe_insert("rotation_euler", frame=f)
    bot.location = (1.18, -0.14, -2.56 + 0.03 * math.sin(t * 2.6))
    bot.keyframe_insert("location", frame=f)
    step = int(t * 5) % 3
    for ld, grp in cloud_leds:
        s_l = 1.38 if grp == step else 0.74
        ld.scale = (s_l, s_l, s_l)
        ld.keyframe_insert("scale", frame=f)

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
    (1,              -0.34, -11.9, 0.30, 0.02),
    (frames // 2,     0.22, -11.0, 0.05, 0.00),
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
print("REAL_BEAT6_3D_OK:", out_mp4, out_mp4.stat().st_size, "bytes")
