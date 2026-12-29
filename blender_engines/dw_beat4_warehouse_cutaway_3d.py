"""REAL Multi-Object Animated Blender 5.3 3D Diorama: Beat 4 — DATA WAREHOUSE (3-Floor Cutaway)!

Vivid, rich, juicy pastel-clay 3-floor cutaway warehouse matching the reference image
in pure English, with cute ROBOT characters (0 humans) and EVERY component animated:
  - Top Signboard on twin poles: DATA WAREHOUSE / Central Data Vault!
  - Floor 3 (Top — Historical Archives & Customer Data):
      Rows of dark server racks with blinking multi-color LEDs cycling continuously
  - Floor 2 (Middle — Sales, Marketing, Finance):
      3 colorful stacked pallet racks + 2 animated orange forklifts driven by
      cute glowing-eye ROBOTS gliding left <-> right carrying boxes!
  - Floor 1 (Bottom — Loading Dock & Dispatch):
      Twin conveyor belts carrying colorful cubes through scanner arches,
      cute clay delivery truck on left, waving inspector ROBOT on dock floor!
  - Rich Linear-space tuned colors + low ambient studio light + FFmpeg vivid grade.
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

out_mp4 = Path(cfg.get("output_mp4", r"C:\MageshDataAI\outputs\dw_beat4_warehouse_cutaway_3d.mp4"))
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

tmp_dir = Path(tempfile.mkdtemp(prefix="b_dw_b4_"))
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


def animate_pop_in(obj, start_f, end_scale=1.0):
    s0 = max(1, start_f)
    s1 = min(frames, s0 + 7)
    s2 = min(frames, s1 + 4)
    obj.scale = (0.001, 0.001, 0.001)
    obj.keyframe_insert("scale", frame=max(1, s0 - 1))
    obj.scale = (end_scale * 1.10, end_scale * 1.10, end_scale * 1.10)
    obj.keyframe_insert("scale", frame=s1)
    obj.scale = (end_scale, end_scale, end_scale)
    obj.keyframe_insert("scale", frame=s2)


# ── Vivid Saturated Linear-Space Clay Palette ──
m_cream   = clay_mat("Cream",  (0.92, 0.82, 0.62), 0.50, 0.12, 0.14)
m_wall_in = clay_mat("WallIn", (0.76, 0.66, 0.50), 0.56, 0.10, 0.08)
m_floor   = clay_mat("Floor",  (0.46, 0.50, 0.56), 0.54, 0.12, 0.14)
m_roof    = clay_mat("Roof",   (0.68, 0.24, 0.08), 0.48, 0.16, 0.16)
m_brown   = clay_mat("Brown",  (0.32, 0.14, 0.04), 0.54, 0.18, 0.12)
m_box_tan = clay_mat("BoxTan", (0.78, 0.48, 0.20), 0.50, 0.14, 0.12)
m_white   = clay_mat("White",  (0.96, 0.94, 0.90), 0.42, 0.06, 0.18)
m_ink     = clay_mat("Ink",    (0.03, 0.04, 0.06), 0.84, 0.02, 0.04)
m_slate   = clay_mat("Slate",  (0.14, 0.17, 0.22), 0.42, 0.12, 0.24)
m_rack    = clay_mat("Rack",   (0.24, 0.28, 0.34), 0.40, 0.10, 0.26, metal=0.45)
m_grey    = clay_mat("Grey",   (0.54, 0.58, 0.64), 0.42, 0.12, 0.22)
m_blue    = clay_mat("Blue",   (0.03, 0.28, 0.86), 0.38, 0.14, 0.30)
m_coral   = clay_mat("Coral",  (0.88, 0.10, 0.08), 0.40, 0.14, 0.26)
m_amber   = clay_mat("Amber",  (0.96, 0.48, 0.01), 0.38, 0.14, 0.30)
m_orange  = clay_mat("Orange", (0.96, 0.28, 0.02), 0.38, 0.14, 0.28)
m_mint    = clay_mat("Mint",   (0.02, 0.58, 0.24), 0.40, 0.14, 0.26)
m_purple  = clay_mat("Purple", (0.42, 0.14, 0.80), 0.40, 0.14, 0.26)
m_led_c   = clay_mat("LedC",   (0.16, 0.94, 1.00), 0.22, 0.0, 0.0, em=2.2)
m_led_g   = clay_mat("LedG",   (0.18, 0.96, 0.42), 0.22, 0.0, 0.0, em=2.2)
m_led_a   = clay_mat("LedA",   (1.00, 0.78, 0.08), 0.22, 0.0, 0.0, em=2.2)
m_led_r   = clay_mat("LedR",   (1.00, 0.24, 0.18), 0.22, 0.0, 0.0, em=2.2)

if not transparent:
    # Subtle soft split teal-top / warm-terracotta studio feel matching reference!
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0, 3.4, 2.2), rotation=(math.pi / 2, 0, 0))
    wall_top = bpy.context.active_object
    wall_top.data.materials.append(clay_mat("BgTop", (0.40, 0.68, 0.66), 0.88, 0.04, 0.0))
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0, 3.3, -11.4), rotation=(math.pi / 2, 0, 0))
    wall_bot = bpy.context.active_object
    wall_bot.data.materials.append(clay_mat("BgBot", (0.76, 0.38, 0.18), 0.88, 0.04, 0.0))

# ══════════════════════════════════════════════════════════════════════════════
# 1. TOP SIGNBOARD: DATA WAREHOUSE / Central Data Vault!
# ══════════════════════════════════════════════════════════════════════════════
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, -0.10, 2.98))
sign = bpy.context.active_object
for px in (-1.18, 1.18):
    mk_cyl(f"Pole_{px}", 0.085, 0.42, (px, 0.0, -0.68), m_grey, verts=16, parent=sign)
mk_cube("SignFrame", 3.36, 0.24, 1.16, (0, 0, 0), m_roof, 0.11, 4, parent=sign)
mk_cube("SignFace", 3.12, 0.20, 0.96, (0, -0.05, 0), m_cream, 0.08, 3, parent=sign)
mk_txt("DATA", (0, -0.17, 0.23), 0.39, m_roof, 0.024, parent=sign)
mk_txt("WAREHOUSE", (0, -0.17, -0.16), 0.34, m_roof, 0.024, parent=sign)
mk_cube("SubVault", 2.34, 0.18, 0.34, (0, -0.12, -0.62), m_cream, 0.075, 3, parent=sign)
mk_txt("Central Data Vault!", (0, -0.23, -0.62), 0.175, m_ink, 0.012, parent=sign)

for f in range(1, frames + 1, 6):
    t = f / fps
    sign.rotation_euler = (0.0, 0.024 * math.sin(t * 2.0), 0.0)
    sign.keyframe_insert("rotation_euler", frame=f)

# ══════════════════════════════════════════════════════════════════════════════
# 2. 3-FLOOR CUTAWAY BUILDING SHELL
# ══════════════════════════════════════════════════════════════════════════════
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0.20, -0.52))
bldg = bpy.context.active_object
# Back wall, left/right side walls, roof cap
mk_cube("BldgBack", 3.70, 0.18, 5.10, (0, 0.62, 0), m_wall_in, 0.05, 2, parent=bldg)
mk_cube("BldgSideL", 0.22, 1.38, 5.10, (-1.82, 0, 0), m_cream, 0.05, 2, parent=bldg)
mk_cube("BldgSideR", 0.22, 1.38, 5.10, (1.82, 0, 0), m_cream, 0.05, 2, parent=bldg)
mk_cube("BldgRoof", 4.10, 1.64, 0.28, (0, -0.04, 2.62), m_roof, 0.07, 3, parent=bldg)
# Floor slabs (Floor 3 top @ +0.86, Floor 2 mid @ -0.82, Floor 1 base @ -2.48)
mk_cube("Floor3", 3.68, 1.42, 0.18, (0, -0.02, 0.86), m_floor, 0.04, 2, parent=bldg)
mk_cube("Floor2", 3.68, 1.42, 0.18, (0, -0.02, -0.82), m_floor, 0.04, 2, parent=bldg)
mk_cube("Floor1", 3.84, 1.54, 0.20, (0, -0.04, -2.48), m_floor, 0.04, 2, parent=bldg)

# ══════════════════════════════════════════════════════════════════════════════
# 3. FLOOR 3 (TOP): HISTORICAL ARCHIVES & CUSTOMER DATA SERVER VAULT
# ══════════════════════════════════════════════════════════════════════════════
for lbl, lx in (("HISTORICAL ARCHIVES", -1.04), ("CUSTOMER DATA", 1.06)):
    mk_cube(f"F3Lbl_{lbl}", 1.44, 0.08, 0.26, (lx, 0.48, 2.22), m_cream, 0.04, 2, parent=bldg)
    mk_txt(lbl, (lx, 0.43, 2.22), 0.096, m_ink, 0.008, parent=bldg)

leds_all = []
led_mats = [m_led_c, m_led_g, m_led_a, m_led_r]
for ri, rx in enumerate((-1.26, -0.74, -0.22, 0.30, 0.82, 1.32)):
    mk_cube(f"SrvRack_{ri}", 0.42, 0.62, 1.02, (rx, 0.16, 1.46), m_slate, 0.04, 2, parent=bldg)
    for si in range(3):
        mk_cube(f"SrvSl_{ri}_{si}", 0.32, 0.02, 0.06, (rx, -0.155, 1.72 - si * 0.22), m_grey, 0.01, 1, parent=bldg)
        ld = mk_sph(f"SrvLd_{ri}_{si}", 0.026, (rx - 0.10 + si * 0.09, -0.165, 1.60 - si * 0.22), led_mats[(ri + si) % 4], parent=bldg)
        leds_all.append((ld, (ri * 3 + si) % 5))

for f in range(1, frames + 1, 5):
    t = f / fps
    step = int(t * 5) % 5
    for ld, grp in leds_all:
        sc = 1.40 if grp == step else 0.72
        ld.scale = (sc, sc, sc)
        ld.keyframe_insert("scale", frame=f)

# ══════════════════════════════════════════════════════════════════════════════
# 4. FLOOR 2 (MIDDLE): SALES | MARKETING | FINANCE RACKS + 2 FORKLIFT ROBOTS!
# ══════════════════════════════════════════════════════════════════════════════
dept_specs = [
    ("SALES",     -1.12, [m_coral, m_amber, m_mint, m_coral]),
    ("MARKETING",  0.00, [m_amber, m_blue, m_coral, m_blue]),
    ("FINANCE",    1.12, [m_mint, m_blue, m_amber, m_mint]),
]
for di, (dname, dx, b_mats) in enumerate(dept_specs):
    # Steel rack uprights
    for ux in (-0.42, 0.42):
        mk_cube(f"RkU_{di}_{ux}", 0.07, 0.56, 1.24, (dx + ux, 0.22, -0.12), m_rack, 0.015, 1, parent=bldg)
    # 2 shelf bars + colorful boxes!
    for sh_z in (-0.28, 0.20):
        mk_cube(f"RkSh_{di}_{sh_z}", 0.90, 0.56, 0.06, (dx, 0.22, sh_z), m_orange, 0.012, 1, parent=bldg)
        for bx_i, bx_off in enumerate((-0.22, 0.22)):
            mk_cube(f"RkBx_{di}_{sh_z}_{bx_i}", 0.34, 0.36, 0.32, (dx + bx_off, 0.20, sh_z + 0.19), b_mats[(bx_i + (0 if sh_z < 0 else 2)) % 4], 0.04, 2, parent=bldg)
    # Dept label pill
    mk_cube(f"DeptP_{di}", 0.78, 0.08, 0.22, (dx, -0.10, 0.56), m_cream, 0.04, 2, parent=bldg)
    mk_txt(dname, (dx, -0.15, 0.56), 0.10, m_ink, 0.008, parent=bldg)

# Cute Orange Mini-FORKLIFT driven by a glowing-eye ROBOT!
def mk_forklift_bot(name, x0, z0, dir_sgn):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(x0, -0.32, z0))
    fk = bpy.context.active_object
    fk.name = name
    fk.parent = bldg
    # Forklift body & wheels
    mk_cube(f"{name}_Body", 0.46, 0.34, 0.24, (0, 0, 0.18), m_orange, 0.045, 2, parent=fk)
    for wx in (-0.16, 0.16):
        mk_cyl(f"{name}_W{wx}", 0.10, 0.08, (wx, -0.16, 0.08), m_ink, rot=(math.pi / 2, 0, 0), verts=16, parent=fk)
    # Vertical mast + forks + carried tan box
    mk_cube(f"{name}_Mast", 0.05, 0.26, 0.54, (0.28 * dir_sgn, 0, 0.32), m_slate, 0.01, 1, parent=fk)
    mk_cube(f"{name}_Fork", 0.26, 0.22, 0.04, (0.40 * dir_sgn, 0, 0.12), m_grey, 0.01, 1, parent=fk)
    mk_cube(f"{name}_Box", 0.28, 0.28, 0.28, (0.44 * dir_sgn, 0, 0.28), m_box_tan, 0.035, 2, parent=fk)
    # Cute tiny ROBOT driver inside!
    mk_cube(f"{name}_RHead", 0.24, 0.20, 0.20, (-0.06 * dir_sgn, 0, 0.44), m_white, 0.055, 3, parent=fk)
    mk_cube(f"{name}_RVis", 0.18, 0.04, 0.10, (-0.06 * dir_sgn, -0.10, 0.44), m_slate, 0.02, 2, parent=fk)
    mk_sph(f"{name}_REL", 0.024, (-0.10 * dir_sgn, -0.12, 0.45), m_led_c, parent=fk)
    mk_sph(f"{name}_RER", 0.024, (-0.02 * dir_sgn, -0.12, 0.45), m_led_c, parent=fk)
    mk_sph(f"{name}_Ant", 0.030, (-0.06 * dir_sgn, 0, 0.60), m_amber, parent=fk)
    return fk

fk1 = mk_forklift_bot("ForkBot1", -1.02, -0.72, 1.0)
fk2 = mk_forklift_bot("ForkBot2", 1.02, -0.72, -1.0)

for f in range(1, frames + 1, 4):
    t = f / fps
    fk1.location = (-1.02 + 0.52 * math.sin(t * 1.45), -0.32, -0.72)
    fk2.location = (1.02 - 0.52 * math.sin(t * 1.45 + 0.9), -0.32, -0.72)
    fk1.keyframe_insert("location", frame=f)
    fk2.keyframe_insert("location", frame=f)

# ══════════════════════════════════════════════════════════════════════════════
# 5. FLOOR 1 (BOTTOM): CONVEYOR BELTS + DELIVERY TRUCK + INSPECTOR ROBOT!
# ══════════════════════════════════════════════════════════════════════════════
# Twin conveyor belts with scanner arches
for ci, cx in enumerate((-0.82, 0.86)):
    mk_cube(f"Conv_{ci}", 1.18, 0.34, 0.14, (cx, 0.04, -2.06), m_slate, 0.03, 2, parent=bldg)
    mk_cube(f"Scan_{ci}", 0.24, 0.42, 0.46, (cx - 0.40 if ci == 0 else cx + 0.40, 0.04, -1.78), m_grey, 0.04, 2, parent=bldg)

# Moving colorful boxes on bottom conveyors!
mv_mats = [m_blue, m_coral, m_amber, m_mint]
for i in range(4):
    ci = i % 2
    bx_start = -1.24 if ci == 0 else 1.28
    bx_dir = 1.0 if ci == 0 else -1.0
    mb = mk_cube(f"DockBox_{i}", 0.24, 0.24, 0.24, (bx_start, 0.04, -1.86), mv_mats[i], 0.04, 2, parent=bldg)
    phase = (i // 2) * 0.5
    for f in range(1, frames + 1, 3):
        u = ((f / frames) * 1.5 + phase) % 1.0
        mb.location = (bx_start + bx_dir * u * 0.96, 0.04, -1.86)
        mb.keyframe_insert("location", frame=f)

# Cute Clay Delivery Truck (bottom-left dock!)
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(-1.42, -0.58, -2.32))
trk = bpy.context.active_object; trk.parent = bldg
mk_cube("TrkCargo", 0.78, 0.54, 0.58, (0.20, 0, 0.40), m_white, 0.06, 3, parent=trk)
mk_cube("TrkCab", 0.46, 0.50, 0.42, (-0.34, 0, 0.30), m_amber, 0.06, 3, parent=trk)
mk_cube("TrkWin", 0.26, 0.42, 0.18, (-0.42, 0, 0.36), m_blue, 0.03, 2, parent=trk)
for wx in (-0.34, 0.30):
    mk_cyl(f"TrkW_{wx}", 0.13, 0.56, (wx, 0, 0.10), m_ink, rot=(math.pi / 2, 0, 0), verts=18, parent=trk)

# Cute Smiling Inspector ROBOT waving on bottom-right dock!
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.04, -0.44, -2.36))
ins = bpy.context.active_object; ins.parent = bldg
for lx in (-0.10, 0.10):
    mk_cyl(f"InLg{lx}", 0.06, 0.22, (lx, 0, 0.14), m_grey, verts=14, parent=ins)
    mk_cube(f"InFt{lx}", 0.14, 0.20, 0.08, (lx, -0.04, 0.04), m_blue, 0.03, 2, parent=ins)
mk_cube("InBody", 0.34, 0.24, 0.34, (0, 0, 0.40), m_white, 0.07, 3, parent=ins)
mk_sph("InDot", 0.035, (0, -0.13, 0.42), m_coral, parent=ins)
mk_cube("InHead", 0.42, 0.32, 0.32, (0, 0, 0.74), m_white, 0.09, 3, parent=ins)
mk_cube("InVis", 0.32, 0.05, 0.18, (0, -0.16, 0.74), m_slate, 0.04, 2, parent=ins)
mk_sph("InEL", 0.032, (-0.08, -0.19, 0.75), m_led_g, parent=ins)
mk_sph("InER", 0.032, (0.08, -0.19, 0.75), m_led_g, parent=ins)
mk_sph("InAnt", 0.042, (0, 0, 0.98), m_coral, parent=ins)
# Waving right arm
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.24, 0, 0.48))
ins_arm = bpy.context.active_object; ins_arm.parent = ins
mk_cyl("InArm", 0.048, 0.28, (0.08, 0, 0.06), m_mint, rot=(0, -0.75, 0), verts=14, parent=ins_arm)

for f in range(1, frames + 1, 4):
    t = f / fps
    trk.location = (-1.42, -0.58, -2.32 + 0.018 * abs(math.sin(t * 7.0)))
    trk.keyframe_insert("location", frame=f)
    ins_arm.rotation_euler = (0.0, 0.45 * math.sin(t * 4.5), 0.0)
    ins_arm.keyframe_insert("rotation_euler", frame=f)
    ins.location = (0.04, -0.44, -2.36 + 0.025 * math.sin(t * 2.8))
    ins.keyframe_insert("location", frame=f)

# Bottom cream summary pill
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, -0.05, -3.56))
bot = bpy.context.active_object
mk_cube("BotBanner", 3.40, 0.22, 0.64, (0, 0, 0), m_cream, 0.10, 4, parent=bot)
mk_txt("CENTRAL • ORGANIZED • FAST", (0, -0.13, 0.08), 0.185, m_ink, 0.014, parent=bot)
mk_txt("All Departments Connected", (0, -0.13, -0.15), 0.14, m_slate, 0.010, parent=bot)
animate_pop_in(bot, 10, 1.0)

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

# Gentle 3D camera dolly showing cutaway depth!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 42
cam = bpy.data.objects.new("Cam", cam_d)
bpy.context.collection.objects.link(cam)
scene.camera = cam
for f, cx, cy, cz, tz_tgt in [
    (1,              -0.36, -11.9, 0.30, -0.15),
    (frames // 2,     0.22, -11.0, 0.02, -0.25),
    (frames,         -0.05, -11.3, -0.10, -0.25),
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
print("REAL_BEAT4_3D_OK:", out_mp4, out_mp4.stat().st_size, "bytes")
