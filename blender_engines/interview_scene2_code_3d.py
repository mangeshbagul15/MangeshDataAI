"""Blender 5.3 3D Craft Engine: Interview Scene 2 (wood_montessori + papercraft).

Complete, properly indented SQL query inside a chunky beechwood & layered slate
IDE frame with high-contrast syntax highlighting, glowing gold left-gutter
active-line cursor (zero text overlap!), and 3 wooden Montessori callout blocks.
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

out_mp4 = Path(cfg.get("output_mp4", "interview_s2_code.mp4"))
res_x, res_y = int(cfg.get("width", 540)), int(cfg.get("height", 960))
fps = int(cfg.get("fps", 24))
duration = float(cfg.get("duration", 4.5))
frames = max(36, int(round(duration * fps))) if duration > 0 else int(cfg.get("frames", 108))


def cf(frac: float) -> int:
    return max(1, min(frames - 1, int(round(frac * frames))))


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
engines = {i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
scene.render.resolution_x, scene.render.resolution_y = res_x, res_y
scene.render.fps, scene.frame_start, scene.frame_end = fps, 1, frames
_tmp = Path(tempfile.mkdtemp(prefix="b_int_s2_"))
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(_tmp / "frame_")
world = bpy.data.worlds.new("W")
scene.world = world
bg = world.node_tree.nodes.get("Background") if world.node_tree else None
if bg:
    bg.inputs[0].default_value = (0.042, 0.042, 0.064, 1.0)
    bg.inputs[1].default_value = 0.82


def craft_mat(name, col, rough=0.78, bump=0.05, em=0.0):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Roughness"].default_value = rough
    if em > 0 and "Emission Strength" in b.inputs:
        b.inputs["Emission Color"].default_value = (*col, 1.0)
        b.inputs["Emission Strength"].default_value = em
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 42.0
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = bump
    bmp.inputs["Distance"].default_value = 0.012
    nt.links.new(n.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], b.inputs["Normal"])
    return m


def slab(name, sx, sy, sz, loc, m, bev_w=0.06):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(scale=True)
    mod = o.modifiers.new("Bevel", "BEVEL")
    mod.width, mod.segments = bev_w, 3
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    return o


def txt(body, loc, size, m, align="CENTER"):
    bpy.ops.object.text_add(location=loc, rotation=(math.pi / 2, 0, 0))
    t = bpy.context.active_object
    t.data.body = body
    t.data.size = size
    t.data.extrude = 0.014
    t.data.align_x = align
    t.data.align_y = "CENTER"
    t.data.materials.append(m)
    return t


def pop_in(obj, sf, ef, dy=-1.0):
    tl = Vector(obj.location)
    ts = Vector(obj.scale)
    obj.location.y += dy
    obj.scale = (0.01, 0.01, 0.01)
    obj.keyframe_insert("location", frame=max(1, sf))
    obj.keyframe_insert("scale", frame=max(1, sf))
    obj.location = tl
    obj.scale = ts * 1.04
    obj.keyframe_insert("location", frame=min(frames, max(sf + 1, ef - 2)))
    obj.keyframe_insert("scale", frame=min(frames, max(sf + 1, ef - 2)))
    obj.scale = ts
    obj.keyframe_insert("scale", frame=min(frames, ef))


# High-contrast craft palette
m_wood  = craft_mat("Wood",  (0.76, 0.58, 0.36), rough=0.58, bump=0.10)
m_slate = craft_mat("Slate", (0.075, 0.102, 0.165), rough=0.84, bump=0.03)
m_bar   = craft_mat("RowBg", (0.105, 0.138, 0.215), rough=0.85, bump=0.02)
m_sky   = craft_mat("Sky",   (0.38, 0.78, 1.00), rough=0.65, em=0.45)
m_vio   = craft_mat("Vio",   (0.68, 0.56, 0.96), rough=0.72, em=0.12)
m_mint  = craft_mat("Mint",  (0.30, 0.94, 0.70), rough=0.62, em=0.52)
m_gold  = craft_mat("Gold",  (1.00, 0.84, 0.24), rough=0.55, em=0.52)
m_coral = craft_mat("Coral", (1.00, 0.58, 0.44), rough=0.62, em=0.42)
m_cream = craft_mat("Cream", (0.96, 0.96, 0.94), rough=0.60, em=0.32)
m_ink   = craft_mat("Ink",   (0.05, 0.07, 0.10), rough=0.45, bump=0.02)

# Top Badge (dark ink on lavender for crisp contrast)
hdr = slab("Hdr", 3.6, 0.28, 0.50, (0, 0, 2.86), m_vio, 0.10)
ht = txt("CANDIDATE • LIVE SQL", (0, -0.17, 2.86), 0.21, m_ink)
pop_in(hdr, cf(0.01), cf(0.10))
pop_in(ht, cf(0.01), cf(0.10))

# Taller Wooden Frame + Layered Slate IDE Board to hold ALL 16 indented lines cleanly!
frame = slab("WoodFrame", 4.46, 0.30, 4.78, (0, 0.12, 0.10), m_wood, 0.10)
ide = slab("IdeBg", 4.16, 0.24, 4.48, (0, 0.0, 0.10), m_slate, 0.07)
pop_in(frame, cf(0.03), cf(0.12), dy=1.2)
pop_in(ide, cf(0.04), cf(0.14), dy=1.2)

# macOS window dots + filename tab
for di, (dx, dc) in enumerate([
    (-1.74, (0.98, 0.34, 0.32)),
    (-1.50, (0.98, 0.78, 0.20)),
    (-1.26, (0.24, 0.85, 0.45)),
]):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.068, location=(dx, -0.15, 2.12))
    dot = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    dot.data.materials.append(craft_mat(f"Dot{di}", dc, 0.4, 0.02, 0.28))
    pop_in(dot, cf(0.05), cf(0.14), dy=1.2)

fn_lbl = txt("ipl_schedule.sql", (1.80, -0.16, 2.12), 0.12, m_cream, align="RIGHT")
pop_in(fn_lbl, cf(0.05), cf(0.14), dy=1.2)

# Complete, properly indented SQL query (17 crisp lines)
sql_lines = [
    ("WITH pairs AS (",                      m_sky),
    ("  SELECT",                             m_sky),
    ("    a.team AS team_a,",                m_cream),
    ("    b.team AS team_b,",                m_cream),
    ("    ROW_NUMBER() OVER (",              m_gold),
    ("      ORDER BY a.team, b.team",        m_sky),
    ("    ) AS rn",                          m_cream),
    ("  FROM teams a",                       m_sky),
    ("  JOIN teams b",                       m_sky),
    ("    ON a.team < b.team",               m_mint),
    (")",                                    m_sky),
    ("SELECT",                               m_sky),
    ("  team_a,",                            m_cream),
    ("  team_b,",                            m_cream),
    ("  DATEADD(day, (rn - 1) * 2,",         m_gold),
    ("          '2025-11-20') AS match_dt",  m_coral),
    ("FROM pairs ORDER BY rn;",              m_sky),
]

top_z = 1.78
step_z = 0.228
for idx, (ln, lmat) in enumerate(sql_lines):
    lz = top_z - idx * step_z
    # Highlight subtle row band behind the 2 key logic lines (ROW_NUMBER & ON a.team < b.team & DATEADD)
    if idx in (4, 9, 14):
        rb = slab(f"HL_{idx}", 3.74, 0.04, 0.20, (0.04, -0.125, lz), m_bar, 0.015)
        sf_b = cf(0.12 + idx * 0.036)
        pop_in(rb, sf_b, min(frames, sf_b + max(5, cf(0.06))), dy=-0.6)
    lt = txt(ln, (-1.82, -0.22, lz), 0.132, lmat, align="LEFT")
    sf = cf(0.11 + idx * 0.036)
    ef = min(frames, sf + max(5, cf(0.06)))
    pop_in(lt, sf, ef, dy=-0.7)

# Animated glowing gold active-line cursor sliding down the left gutter (never overlaps text!)
m_scan = craft_mat("ScanGold", (1.0, 0.82, 0.18), rough=0.35, em=2.0)
scan = slab("ScanBar", 0.075, 0.06, 0.20, (-1.94, -0.20, top_z), m_scan, 0.015)
scan.scale = (0.01, 0.01, 0.01)
scan.keyframe_insert("scale", frame=1)
scan.scale = (1.0, 1.0, 1.0)
scan.keyframe_insert("scale", frame=cf(0.12))
for frac, line_idx in [
    (0.14, 0),
    (0.28, 4),
    (0.46, 9),
    (0.64, 14),
    (0.76, 16),
    (1.00, 16),
]:
    scan.location.z = top_z - line_idx * step_z
    scan.keyframe_insert("location", frame=cf(frac) if frac < 1.0 else frames)

# 3 Wooden Montessori Callout Pills below the taller IDE
pills = [
    ("1. Self-Join", -1.42, m_sky),
    ("2. a < b (6)", 0.0, m_mint),
    ("3. (rn-1) x 2", 1.42, m_gold),
]
for pi, (pl, px, pm) in enumerate(pills):
    pb = slab(f"Pill_{pi}", 1.28, 0.26, 0.44, (px, -0.05, -2.72), pm, 0.08)
    pt = txt(pl, (px, -0.21, -2.72), 0.145, m_ink)
    sf = cf(0.68 + pi * 0.07)
    ef = min(frames, sf + max(6, cf(0.08)))
    pop_in(pb, sf, ef, dy=-1.1)
    pop_in(pt, sf, ef, dy=-1.1)

for name, loc, energy, col, size in [
    ("Key",  (3.8, -5.8, 4.5), 195, (1.0, 0.96, 0.88), 4.2),
    ("Fill", (-4.2, -3.5, 2.2), 95, (0.58, 0.84, 1.0), 5.0),
    ("Rim",  (0.0, 3.8, 3.6),  125, (0.95, 0.80, 0.42), 4.0),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.color = col
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(lo)
    lo.location = loc
    d = Vector((0, 0, 0)) - lo.location
    lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

# Pull camera slightly back so taller SQL IDE + top badge + 3 pills fit cleanly with balanced margins!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 45
cam = bpy.data.objects.new("Cam", cam_d)
bpy.context.collection.objects.link(cam)
scene.camera = cam
for f, cx, cy, cz in [
    (1, 0.25, -13.2, 0.25),
    (frames // 2, 0.0, -12.6, 0.05),
    (frames, -0.18, -12.8, 0.0),
]:
    cam.location = (cx, cy, cz)
    d = Vector((0, 0, 0.05)) - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_euler", frame=f)

bpy.ops.render.render(animation=True)
out_mp4.parent.mkdir(parents=True, exist_ok=True)
subprocess.run(
    [
        "ffmpeg", "-y", "-framerate", str(fps),
        "-i", str(_tmp / "frame_%04d.png"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22",
        "-movflags", "+faststart", str(out_mp4),
    ],
    check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
)
shutil.rmtree(_tmp, ignore_errors=True)
print("RENDERED_OK:", out_mp4)
