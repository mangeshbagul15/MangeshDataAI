"""Blender 5.3 3D Craft Engine: Interview Scene 4 (felt_wool + clay).

Cozy needle-felted wool studio: `ROUND 2 • FOLLOW-UPS` badge + 3 plush rounded
shields (Q1 Home & Away, Q2 DISTINCT + NULL, Q3 10 Teams = 45) swinging into place
one by one + glowing mint `HIRED / ROUND 2 ✓` badge!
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

out_mp4 = Path(cfg.get("output_mp4", "interview_s4_followups.mp4"))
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
_tmp = Path(tempfile.mkdtemp(prefix="b_int_s4_"))
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(_tmp / "frame_")
world = bpy.data.worlds.new("W"); scene.world = world
bg = world.node_tree.nodes.get("Background") if world.node_tree else None
if bg: bg.inputs[0].default_value = (0.048, 0.045, 0.068, 1.0); bg.inputs[1].default_value = 0.85

def felt_mat(name, col, rough=0.95, bump=0.24, sheen=0.85, em=0.0):
    m = bpy.data.materials.new(name); nt = m.node_tree; b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Roughness"].default_value = rough
    if "Sheen Weight" in b.inputs: b.inputs["Sheen Weight"].default_value = sheen
    if em > 0 and "Emission Strength" in b.inputs:
        b.inputs["Emission Color"].default_value = (*col, 1.0); b.inputs["Emission Strength"].default_value = em
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 92.0
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value = bump; bmp.inputs["Distance"].default_value = 0.015
    nt.links.new(n.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], b.inputs["Normal"])
    return m

def slab(name, sx, sy, sz, loc, m, bev_w=0.11):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(scale=True)
    mod = o.modifiers.new("Bevel", "BEVEL"); mod.width, mod.segments = bev_w, 4
    bpy.ops.object.shade_smooth(); o.data.materials.append(m)
    return o

def txt(body, loc, size, m, align="CENTER"):
    bpy.ops.object.text_add(location=loc, rotation=(math.pi / 2, 0, 0))
    t = bpy.context.active_object; t.data.body = body; t.data.size = size; t.data.extrude = 0.018
    t.data.align_x = align; t.data.align_y = "CENTER"; t.data.materials.append(m)
    return t

def swing_in(obj, sf, ef, x_from=-2.2):
    tl = Vector(obj.location); ts = Vector(obj.scale)
    obj.location.x = tl.x + x_from; obj.scale = (0.01, 0.01, 0.01)
    obj.keyframe_insert("location", frame=max(1, sf)); obj.keyframe_insert("scale", frame=max(1, sf))
    obj.location = tl; obj.scale = ts * 1.05
    obj.keyframe_insert("location", frame=min(frames, ef - 2)); obj.keyframe_insert("scale", frame=min(frames, ef - 2))
    obj.scale = ts; obj.keyframe_insert("scale", frame=min(frames, ef))

m_yel   = felt_mat("Yel",   (0.95, 0.78, 0.24))
m_coral = felt_mat("Coral", (0.94, 0.44, 0.42))
m_mint  = felt_mat("Mint",  (0.28, 0.86, 0.66), em=0.14)
m_cream = felt_mat("Cream", (0.96, 0.94, 0.88), rough=0.80, bump=0.12)
m_ink   = felt_mat("Ink",   (0.08, 0.09, 0.12), rough=0.55, bump=0.04)

# Header Banner
hdr = slab("Hdr", 3.6, 0.30, 0.56, (0, 0, 2.25), m_mint, 0.12)
ht = txt("ROUND 2 • FOLLOW-UPS", (0, -0.18, 2.25), 0.20, m_ink)
swing_in(hdr, cf(0.02), cf(0.11), x_from=0.0); swing_in(ht, cf(0.02), cf(0.11), x_from=0.0)

# 3 Plush Felt Q&A Cards synced evenly across the spoken follow-ups!
card_fracs = cfg.get("card_fracs", [0.14, 0.42, 0.68])
cards = [
    ("Q1: HOME & AWAY?",      "Change < to <> (12 matches)",         m_yel,   1.02, -2.5),
    ("Q2: DUPLICATE / NULL?", "SELECT DISTINCT + IS NOT NULL",       m_coral, -0.05, 2.5),
    ("Q3: 10 TEAMS = ?",      "n(n-1)/2 = 10 x 9 / 2 = 45 matches",  m_mint,  -1.12, -2.5),
]
for idx, (q, a, cm, cz, xf) in enumerate(cards):
    c = slab(f"Card_{idx}", 4.05, 0.30, 0.86, (0, 0, cz), cm, 0.12)
    qt = txt(q, (0, -0.18, cz + 0.18), 0.19, m_ink)
    at = txt(a, (0, -0.18, cz - 0.16), 0.155, m_ink)
    sf = cf(float(card_fracs[idx]))
    ef = min(frames, sf + max(8, cf(0.10)))
    for o in (c, qt, at): swing_in(o, sf, ef, x_from=xf)

# Bottom Save Pill
bot = slab("Bot", 3.4, 0.28, 0.46, (0, 0, -2.20), m_cream, 0.11)
bt = txt("SAVE FOR NEXT INTERVIEW", (0, -0.17, -2.20), 0.16, m_ink)
swing_in(bot, cf(0.84), cf(0.93), x_from=0.0); swing_in(bt, cf(0.84), cf(0.93), x_from=0.0)

for name, loc, energy, col, size in [
    ("Key",  (3.2, -5.5, 4.2), 200, (1.0, 0.94, 0.84), 4.5),
    ("Fill", (-4.2, -3.5, 2.2), 95, (0.62, 0.84, 1.0), 5.0),
    ("Rim",  (0.0, 3.8, 3.5),  135, (1.0, 0.82, 0.50), 4.2),
]:
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.color = col; ld.size = size
    lo = bpy.data.objects.new(name, ld); bpy.context.collection.objects.link(lo); lo.location = loc
    d = Vector((0, 0, 0)) - lo.location; lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

cam_d = bpy.data.cameras.new("Cam"); cam_d.lens = 48
cam = bpy.data.objects.new("Cam", cam_d); bpy.context.collection.objects.link(cam); scene.camera = cam
for f, cx, cy, cz in [(1, 0.30, -12.6, 0.30), (frames // 2, 0.0, -11.8, 0.05), (frames, -0.25, -12.0, -0.05)]:
    cam.location = (cx, cy, cz)
    d = Vector((0, 0, 0.0)) - cam.location; cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)

bpy.ops.render.render(animation=True)
out_mp4.parent.mkdir(parents=True, exist_ok=True)
subprocess.run(["ffmpeg", "-y", "-framerate", str(fps), "-i", str(_tmp / "frame_%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", "-movflags", "+faststart", str(out_mp4)], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
shutil.rmtree(_tmp, ignore_errors=True)
print("RENDERED_OK:", out_mp4)
