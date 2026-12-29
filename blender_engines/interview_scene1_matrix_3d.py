"""Blender 5.3 3D Craft Engine: Interview Scene 1 (clay_plasticine).

Interviewer hands over Question slab + Blue INPUT: teams (4 clay tiles) +
Mint EXPECTED OUTPUT (ALL 6 clay match tiles dropping in progressively) +
Yellow rule pill, with soft studio lighting & gentle camera dolly.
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

out_mp4 = Path(cfg.get("output_mp4", "interview_s1_prompt.mp4"))
res_x, res_y = int(cfg.get("width", 540)), int(cfg.get("height", 960))
fps = int(cfg.get("fps", 24))
duration = float(cfg.get("duration", 0.0))
frames = int(round(duration * fps)) if duration > 0 else int(cfg.get("frames", 60))
frames = max(36, frames)
def cf(frac: float) -> int:
    return max(1, min(frames - 1, int(round(frac * frames))))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
engines = {i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
scene.render.resolution_x, scene.render.resolution_y = res_x, res_y
scene.render.fps, scene.frame_start, scene.frame_end = fps, 1, frames
_tmp = Path(tempfile.mkdtemp(prefix="b_int_s1_"))
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(_tmp / "frame_")
world = bpy.data.worlds.new("W"); scene.world = world
bg = world.node_tree.nodes.get("Background") if world.node_tree else None
if bg: bg.inputs[0].default_value = (0.032, 0.042, 0.068, 1.0); bg.inputs[1].default_value = 0.78

def clay_mat(name, col, rough=0.56, bump=0.12, em=0.0):
    m = bpy.data.materials.new(name); nt = m.node_tree; b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Roughness"].default_value = rough
    if "Coat Weight" in b.inputs: b.inputs["Coat Weight"].default_value = 0.14
    if em > 0 and "Emission Strength" in b.inputs:
        b.inputs["Emission Color"].default_value = (*col, 1.0); b.inputs["Emission Strength"].default_value = em
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 34.0
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value = bump; bmp.inputs["Distance"].default_value = 0.015
    nt.links.new(n.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], b.inputs["Normal"])
    return m

def rounded_slab(name, sx, sy, sz, loc, mat_obj, bev_w=0.08):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(scale=True)
    mod = o.modifiers.new("Bevel", "BEVEL"); mod.width, mod.segments = bev_w, 3
    bpy.ops.object.shade_smooth(); o.data.materials.append(mat_obj)
    return o

def make_text(body, loc, size, mat_obj, align="CENTER"):
    bpy.ops.object.text_add(location=loc, rotation=(math.pi / 2, 0, 0))
    t = bpy.context.active_object
    t.data.body = body; t.data.size = size; t.data.extrude = 0.018
    t.data.align_x = align; t.data.align_y = "CENTER"
    t.data.materials.append(mat_obj)
    return t

def pop_in(obj, start_f, end_f, z_from=None, y_from=None):
    target_loc = Vector(obj.location)
    target_scl = Vector(obj.scale)
    obj.scale = (0.01, 0.01, 0.01)
    if z_from is not None: obj.location.z = z_from
    if y_from is not None: obj.location.y = y_from
    obj.keyframe_insert("scale", frame=max(1, start_f))
    obj.keyframe_insert("location", frame=max(1, start_f))
    obj.scale = target_scl * 1.06; obj.location = target_loc
    obj.keyframe_insert("scale", frame=min(frames, end_f - 2))
    obj.keyframe_insert("location", frame=min(frames, end_f - 2))
    obj.scale = target_scl; obj.location = target_loc
    obj.keyframe_insert("scale", frame=min(frames, end_f))

m_amber = clay_mat("Amber", (0.94, 0.65, 0.25))
m_blue  = clay_mat("Blue",  (0.32, 0.62, 0.88))
m_mint  = clay_mat("Mint",  (0.28, 0.82, 0.64))
m_cream = clay_mat("Cream", (0.94, 0.90, 0.80), rough=0.50)
m_yel   = clay_mat("Yel",   (0.98, 0.82, 0.22), em=0.12)
m_coral = clay_mat("Coral", (0.92, 0.44, 0.30))
m_ink   = clay_mat("Ink",   (0.08, 0.10, 0.14), rough=0.45)

# Top Interviewer Badge
badge = rounded_slab("Badge", 2.9, 0.28, 0.56, (0, 0, 2.35), m_coral, 0.12)
b_txt = make_text("INTERVIEWER", (0.0, -0.17, 2.35), 0.28, m_ink)
pop_in(badge, cf(0.02), cf(0.11), z_from=3.2); pop_in(b_txt, cf(0.02), cf(0.11), z_from=3.2)

# Amber Question Card
q_card = rounded_slab("QCard", 4.1, 0.28, 1.15, (0, 0, 1.32), m_amber, 0.10)
q_t1 = make_text("Q: Unique IPL Schedule", (0, -0.17, 1.56), 0.25, m_ink)
q_t2 = make_text("+2 day gap from 20-Nov-25", (0, -0.17, 1.12), 0.20, m_ink)
for o in (q_card, q_t1, q_t2): pop_in(o, cf(0.07), cf(0.18), y_from=1.6)

# Left Blue INPUT: teams Card + 4 Cream Tiles
in_card = rounded_slab("InCard", 1.75, 0.26, 2.35, (-1.12, 0, -0.68), m_blue, 0.09)
in_hdr = make_text("INPUT: teams", (-1.12, -0.16, 0.18), 0.17, m_ink)
pop_in(in_card, cf(0.16), cf(0.25), z_from=-1.6); pop_in(in_hdr, cf(0.16), cf(0.25), z_from=-1.6)
teams = cfg.get("teams", ["rcb", "mi", "csk", "dc"])[:4]
for idx, tm in enumerate(teams):
    tx = -1.50 if idx % 2 == 0 else -0.74
    tz = -0.35 if idx < 2 else -1.12
    tile = rounded_slab(f"Team_{idx}", 0.66, 0.22, 0.56, (tx, -0.16, tz), m_cream, 0.08)
    tt = make_text(tm, (tx, -0.30, tz), 0.20, m_ink)
    sf = cf(0.24 + idx * 0.045)
    pop_in(tile, sf, min(frames, sf + max(6, cf(0.08))), y_from=-1.6); pop_in(tt, sf, min(frames, sf + max(6, cf(0.08))), y_from=-1.6)

# Right Mint EXPECTED OUTPUT (6) Card + ALL 6 Cream Match Pills!
out_card = rounded_slab("OutCard", 2.25, 0.26, 2.35, (1.02, 0, -0.68), m_mint, 0.09)
out_hdr = make_text("EXPECTED (6)", (1.02, -0.16, 0.22), 0.17, m_ink)
pop_in(out_card, cf(0.42), cf(0.51), z_from=-1.6); pop_in(out_hdr, cf(0.42), cf(0.51), z_from=-1.6)
expected = cfg.get("expected", [
    "csk-dc  20-Nov",
    "csk-mi  22-Nov",
    "csk-rcb 24-Nov",
    "dc-mi   26-Nov",
    "dc-rcb  28-Nov",
    "mi-rcb  30-Nov",
])[:6]
for idx, row_s in enumerate(expected):
    rz = -0.10 - idx * 0.30
    rp = rounded_slab(f"Exp_{idx}", 1.92, 0.18, 0.23, (1.02, -0.15, rz), m_cream, 0.05)
    rt = make_text(row_s, (1.02, -0.27, rz), 0.125, m_ink)
    sf = cf(0.48 + idx * 0.048)
    pop_in(rp, sf, min(frames, sf + max(6, cf(0.07))), y_from=-1.6); pop_in(rt, sf, min(frames, sf + max(6, cf(0.07))), y_from=-1.6)

# Bottom Yellow Rule Pill
rule_card = rounded_slab("Rule", 3.6, 0.26, 0.48, (0, 0, -2.28), m_yel, 0.10)
rule_txt = make_text("No self-match  |  No mirror pair", (0, -0.16, -2.28), 0.18, m_ink)
pop_in(rule_card, cf(0.76), cf(0.86), z_from=-3.2); pop_in(rule_txt, cf(0.76), cf(0.86), z_from=-3.2)

# Lights (Key + Warm Rim + Teal Fill)
for name, loc, energy, col, size in [
    ("Key",  (3.2, -5.5, 4.5), 180, (1.0, 0.96, 0.88), 4.0),
    ("Fill", (-4.2, -4.0, 2.0), 85, (0.55, 0.85, 1.0), 5.0),
    ("Rim",  (0.0, 3.8, 3.8),  130, (1.0, 0.82, 0.42), 4.0),
]:
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.color = col; ld.size = size
    lo = bpy.data.objects.new(name, ld); bpy.context.collection.objects.link(lo); lo.location = loc
    d = Vector((0, 0, 0)) - lo.location; lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

# Gentle Dolly Camera
cam_d = bpy.data.cameras.new("Cam"); cam_d.lens = 48
cam = bpy.data.objects.new("Cam", cam_d); bpy.context.collection.objects.link(cam); scene.camera = cam
for f, cx, cy, cz in [(1, -0.30, -12.6, 0.30), (frames // 2, 0.0, -11.8, 0.05), (frames, 0.25, -12.0, -0.05)]:
    cam.location = (cx, cy, cz)
    d = Vector((0, 0, 0.0)) - cam.location; cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)

bpy.ops.render.render(animation=True)
out_mp4.parent.mkdir(parents=True, exist_ok=True)
subprocess.run(["ffmpeg", "-y", "-framerate", str(fps), "-i", str(_tmp / "frame_%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", "-movflags", "+faststart", str(out_mp4)], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
shutil.rmtree(_tmp, ignore_errors=True)
print("RENDERED_OK:", out_mp4)
