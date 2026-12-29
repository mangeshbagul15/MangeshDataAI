"""Blender 5.3 3D Craft Engine: Interview Scene 3 (toy_vinyl).

Dual glossy vinyl tablets (EXPECTED OUTPUT vs YOUR SQL OUTPUT); 6 glowing mint
check-orbs fly sequentially across the bridge to verify every row, then a glossy
mint `6 / 6 EXACT MATCH ✓ PASS` trophy badge rises!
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

out_mp4 = Path(cfg.get("output_mp4", "interview_s3_match.mp4"))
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
_tmp = Path(tempfile.mkdtemp(prefix="b_int_s3_"))
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(_tmp / "frame_")
world = bpy.data.worlds.new("W"); scene.world = world
bg = world.node_tree.nodes.get("Background") if world.node_tree else None
if bg: bg.inputs[0].default_value = (0.025, 0.036, 0.064, 1.0); bg.inputs[1].default_value = 0.80

def vinyl_mat(name, col, rough=0.20, coat=0.92, em=0.0):
    m = bpy.data.materials.new(name); nt = m.node_tree; b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Roughness"].default_value = rough
    if "Coat Weight" in b.inputs: b.inputs["Coat Weight"].default_value = coat
    if em > 0 and "Emission Strength" in b.inputs:
        b.inputs["Emission Color"].default_value = (*col, 1.0); b.inputs["Emission Strength"].default_value = em
    return m

def slab(name, sx, sy, sz, loc, m, bev_w=0.08):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(scale=True)
    mod = o.modifiers.new("Bevel", "BEVEL"); mod.width, mod.segments = bev_w, 4
    bpy.ops.object.shade_smooth(); o.data.materials.append(m)
    return o

def txt(body, loc, size, m, align="CENTER"):
    bpy.ops.object.text_add(location=loc, rotation=(math.pi / 2, 0, 0))
    t = bpy.context.active_object; t.data.body = body; t.data.size = size; t.data.extrude = 0.016
    t.data.align_x = align; t.data.align_y = "CENTER"; t.data.materials.append(m)
    return t

def pop_in(obj, sf, ef):
    tl = Vector(obj.location); ts = Vector(obj.scale)
    obj.scale = (0.01, 0.01, 0.01)
    obj.keyframe_insert("scale", frame=max(1, sf))
    obj.scale = ts * 1.07; obj.keyframe_insert("scale", frame=min(frames, ef - 2))
    obj.scale = ts; obj.keyframe_insert("scale", frame=min(frames, ef))

m_sky   = vinyl_mat("Sky",   (0.24, 0.68, 0.96), em=0.18)
m_mint  = vinyl_mat("Mint",  (0.22, 0.90, 0.64), em=0.25)
m_dark  = vinyl_mat("Dark",  (0.08, 0.12, 0.20), rough=0.32)
m_glow  = vinyl_mat("Glow",  (0.32, 1.00, 0.72), rough=0.12, em=2.6)
m_cream = vinyl_mat("Cream", (0.94, 0.96, 0.98), rough=0.26)
m_ink   = vinyl_mat("Ink",   (0.04, 0.12, 0.09), rough=0.28)
m_cor   = vinyl_mat("Cor",   (0.95, 0.45, 0.30), em=0.12)

# Top Header (dark ink for crisp high contrast!)
hdr = slab("Hdr", 3.5, 0.26, 0.50, (0, 0, 2.25), m_cor, 0.10)
ht = txt("RUN SQL • VERIFY", (0, -0.16, 2.25), 0.22, m_ink)
pop_in(hdr, cf(0.02), cf(0.11)); pop_in(ht, cf(0.02), cf(0.11))

# Dual Vinyl Tablets
l_tab = slab("ExpTab", 1.85, 0.26, 2.85, (-1.18, 0, 0.22), m_sky, 0.10)
r_tab = slab("ActTab", 1.85, 0.26, 2.85, (1.18, 0, 0.22), m_mint, 0.10)
l_hdr = txt("EXPECTED", (-1.18, -0.16, 1.38), 0.17, m_ink)
r_hdr = txt("YOUR SQL", (1.18, -0.16, 1.38), 0.17, m_ink)
for o in (l_tab, r_tab, l_hdr, r_hdr): pop_in(o, cf(0.04), cf(0.15))

rows = ["csk-dc  20-Nov", "csk-mi  22-Nov", "csk-rcb 24-Nov", "dc-mi   26-Nov", "dc-rcb  28-Nov", "mi-rcb  30-Nov"]
for idx, rtxt in enumerate(rows):
    rz = 0.96 - idx * 0.36
    lb = slab(f"L_{idx}", 1.60, 0.16, 0.27, (-1.18, -0.14, rz), m_dark, 0.05)
    lt = txt(rtxt, (-1.18, -0.25, rz), 0.115, m_cream)
    rb = slab(f"R_{idx}", 1.60, 0.16, 0.27, (1.18, -0.14, rz), m_dark, 0.05)
    rt = txt(rtxt, (1.18, -0.25, rz), 0.115, m_cream)
    lsf = cf(0.08 + idx * 0.025)
    pop_in(lb, lsf, min(frames, lsf + max(5, cf(0.06)))); pop_in(lt, lsf, min(frames, lsf + max(5, cf(0.06))))
    # Glowing mint verification orb shooting Left -> Right across the gap!
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.095, location=(-0.35, -0.22, rz))
    orb = bpy.context.active_object; bpy.ops.object.shade_smooth(); orb.data.materials.append(m_glow)
    sf = cf(0.18 + idx * 0.095)
    orb.location = (-0.35, -0.22, rz); orb.scale = (0.01, 0.01, 0.01)
    orb.keyframe_insert("location", frame=sf); orb.keyframe_insert("scale", frame=sf)
    orb.location = (0.0, -0.35, rz); orb.scale = (1.15, 1.15, 1.15)
    orb.keyframe_insert("location", frame=min(frames, sf + max(3, cf(0.03)))); orb.keyframe_insert("scale", frame=min(frames, sf + max(3, cf(0.03))))
    orb.location = (0.35, -0.22, rz); orb.scale = (0.85, 0.85, 0.85)
    orb.keyframe_insert("location", frame=min(frames, sf + max(6, cf(0.06)))); orb.keyframe_insert("scale", frame=min(frames, sf + max(6, cf(0.06))))
    # Flip right row bright once orb arrives!
    rsf = min(frames - 4, sf + max(4, cf(0.045)))
    pop_in(rb, rsf, min(frames, rsf + max(5, cf(0.06)))); pop_in(rt, rsf, min(frames, rsf + max(5, cf(0.06))))

# Bottom Glossy Mint PASS Badge rising cleanly!
pass_b = slab("Pass", 3.65, 0.30, 0.62, (0, -0.10, -1.92), m_mint, 0.14)
pass_t = txt("6 / 6 EXACT MATCH • PASS", (0, -0.28, -1.92), 0.19, m_ink)
pop_in(pass_b, cf(0.76), cf(0.88)); pop_in(pass_t, cf(0.76), cf(0.88))

for name, loc, energy, col, size in [
    ("Key",  (3.5, -5.5, 4.5), 210, (1.0, 0.98, 0.95), 4.0),
    ("Fill", (-4.2, -4.0, 2.0), 100, (0.45, 0.86, 1.0), 5.0),
    ("Rim",  (0.0, 3.8, 3.8),  160, (0.38, 1.0, 0.72), 4.0),
]:
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.color = col; ld.size = size
    lo = bpy.data.objects.new(name, ld); bpy.context.collection.objects.link(lo); lo.location = loc
    d = Vector((0, 0, 0)) - lo.location; lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

cam_d = bpy.data.cameras.new("Cam"); cam_d.lens = 48
cam = bpy.data.objects.new("Cam", cam_d); bpy.context.collection.objects.link(cam); scene.camera = cam
for f, cx, cy, cz in [(1, -0.30, -12.6, 0.30), (frames // 2, 0.0, -11.8, 0.08), (frames, 0.28, -12.0, -0.05)]:
    cam.location = (cx, cy, cz)
    d = Vector((0, 0, 0.05)) - cam.location; cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)

bpy.ops.render.render(animation=True)
out_mp4.parent.mkdir(parents=True, exist_ok=True)
subprocess.run(["ffmpeg", "-y", "-framerate", str(fps), "-i", str(_tmp / "frame_%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", "-movflags", "+faststart", str(out_mp4)], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
shutil.rmtree(_tmp, ignore_errors=True)
print("RENDERED_OK:", out_mp4)
