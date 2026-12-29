"""Universal Dynamic Blender 5.3 3D Craft Engine (Transparent RGBA, Zero Hardcode).

Renders ANY topic's beat JSON into crisp, punchy, Standard-color transparent RGBA
PNG frames (`film_transparent = True`) so MangeshDataAI's live `Palette Mode`
background shines directly behind the 3D craft objects!

Supported `scene_type` values:
  - "prompt"    : clay_plasticine  (Badge + Question + Input Table + Expected Rows + Rule Pill)
  - "code"      : wood_montessori + papercraft (Walnut IDE + Auto-Syntax Code + Gutter Cursor + 3 Pills)
  - "verify"    : toy_vinyl        (Dual Glossy Tablets + Glowing Check-Orbs + PASS Badge)
  - "followups" : felt_wool + clay (Round 2 Header + 3 Plush Q&A Cards + Footer Pill)

Usage:
  blender --background --python dynamic_craft_3d.py -- --config beat.json
"""
from __future__ import annotations

import json
import math
import re
import sys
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

scene_type = str(cfg.get("scene_type", "prompt")).lower().strip()
out_dir = Path(cfg.get("output_dir", "dynamic_frames"))
out_dir.mkdir(parents=True, exist_ok=True)
res_x = int(cfg.get("width", 720))
res_y = int(cfg.get("height", 1280))
fps = int(cfg.get("fps", 24))
duration = float(cfg.get("duration", 4.5))
frames = max(1, int(round(duration * fps))) if not cfg.get("single_frame") else 1


def cf(frac: float) -> int:
    return max(1, min(frames, int(round(frac * frames))))


def fit_size(text: str, max_width: float, base_size: float, char_factor: float = 0.58) -> float:
    """Auto-scale Blender text size so ANY topic string fits cleanly inside its slab."""
    n = max(1, len(text or ""))
    est_w = n * base_size * char_factor
    if est_w <= max_width:
        return base_size
    return max(0.045, base_size * (max_width / est_w))


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
engines = {i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
scene.render.resolution_x = res_x
scene.render.resolution_y = res_y
scene.render.fps = fps
scene.frame_start = 1
scene.frame_end = frames
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.filepath = str(out_dir / "frame_")

# Punchy Standard color management (NO milky AgX washout!)
try:
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
except Exception:
    pass
scene.view_settings.exposure = -0.15

world = bpy.data.worlds.new("W")
scene.world = world
bg = world.node_tree.nodes.get("Background") if world.node_tree else None
if bg:
    bg.inputs[0].default_value = (0.10, 0.12, 0.18, 1.0)
    bg.inputs[1].default_value = 0.25


def make_mat(name, col, rough=0.46, bump=0.18, coat=0.22, sheen=0.0, em=0.0, scale=32.0):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Roughness"].default_value = rough
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
    if sheen > 0 and "Sheen Weight" in b.inputs:
        b.inputs["Sheen Weight"].default_value = sheen
    if em > 0 and "Emission Strength" in b.inputs:
        b.inputs["Emission Color"].default_value = (*col, 1.0)
        b.inputs["Emission Strength"].default_value = em
    if bump > 0:
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump
        bmp.inputs["Distance"].default_value = 0.02
        nt.links.new(n.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], b.inputs["Normal"])
    return m


def slab(name, sx, sy, sz, loc, m, bev=0.10, seg=5):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(scale=True)
    mod = o.modifiers.new("Bevel", "BEVEL")
    mod.width, mod.segments = bev, seg
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    return o


def _load_font(mono: bool = False):
    """Load crisp BOLD system font so 3D text stays razor-sharp on mobile 9:16 screens."""
    paths = (
        ["C:/Windows/Fonts/consolab.ttf", "C:/Windows/Fonts/courbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"]
        if mono
        else ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
    )
    for p in paths:
        if Path(p).exists():
            try:
                return bpy.data.fonts.load(p, check_existing=True)
            except Exception:
                pass
    return None


_UI_FONT = _load_font(mono=False)
_CODE_FONT = _load_font(mono=True)


def txt(body, loc, size, m, align="CENTER", ext=0.006, max_w=None, mono=False):
    if max_w is not None:
        size = fit_size(body, max_w, size, char_factor=0.55 if not mono else 0.56)
    bpy.ops.object.text_add(location=loc, rotation=(math.pi / 2, 0, 0))
    t = bpy.context.active_object
    t.data.body = str(body)
    t.data.size = size
    t.data.extrude = ext
    t.data.bevel_depth = 0.0
    t.data.align_x = align
    t.data.align_y = "CENTER"
    fnt = _CODE_FONT if mono else _UI_FONT
    if fnt is not None:
        t.data.font = fnt
    t.data.materials.append(m)
    return t


def pop_in(obj, sf, ef, dy=-1.0, dz=0.0):
    if frames <= 1:
        return
    tl = Vector(obj.location)
    ts = Vector(obj.scale)
    obj.location.y += dy
    obj.location.z += dz
    obj.scale = (0.01, 0.01, 0.01)
    obj.keyframe_insert("location", frame=max(1, sf))
    obj.keyframe_insert("scale", frame=max(1, sf))
    obj.location = tl
    obj.scale = ts * 1.05
    obj.keyframe_insert("location", frame=min(frames, max(sf + 1, ef - 2)))
    obj.keyframe_insert("scale", frame=min(frames, max(sf + 1, ef - 2)))
    obj.scale = ts
    obj.keyframe_insert("scale", frame=min(frames, ef))


def swing_in(obj, sf, ef, dx=-2.2):
    if frames <= 1:
        return
    tl = Vector(obj.location)
    ts = Vector(obj.scale)
    obj.location.x += dx
    obj.scale = (0.01, 0.01, 0.01)
    obj.keyframe_insert("location", frame=max(1, sf))
    obj.keyframe_insert("scale", frame=max(1, sf))
    obj.location = tl
    obj.scale = ts * 1.04
    obj.keyframe_insert("location", frame=min(frames, max(sf + 1, ef - 2)))
    obj.keyframe_insert("scale", frame=min(frames, max(sf + 1, ef - 2)))
    obj.scale = ts
    obj.keyframe_insert("scale", frame=min(frames, ef))


def add_lights(rim_col=(1.0, 0.78, 0.28)):
    for name, loc, energy, col, size in [
        ("Key",  (3.6, -5.2, 4.8), 260, (1.0, 0.96, 0.88), 2.4),
        ("Fill", (-4.8, -3.8, 1.5), 65,  (0.45, 0.72, 1.0), 4.0),
        ("Rim",  (0.0, 3.6, 3.6),  210, rim_col,           2.8),
    ]:
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.color = col
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 0)) - lo.location).to_track_quat("-Z", "Y").to_euler()


# Shared ultra-crisp text inks (glare-free pure black & high-contrast emissive white!)
m_ink   = make_mat("Ink", (0.01, 0.012, 0.018), 0.96, 0.0, 0.0)
m_white = make_mat("Wh",  (1.00, 1.00, 1.00),   0.60, 0.0, 0.0, em=0.92)

# Camera (gentle drift across 4.5s, holds smoothly at end!)
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 46
cam = bpy.data.objects.new("Cam", cam_d)
bpy.context.collection.objects.link(cam)
scene.camera = cam
cam_y = -10.5 if scene_type == "code" else -10.0
if frames <= 1:
    cam.location = (0.0, cam_y, 0.05)
    cam.rotation_euler = (Vector((0, 0, 0.05)) - cam.location).to_track_quat("-Z", "Y").to_euler()
else:
    for f, cx, cy, cz in [(1, -0.18, cam_y - 0.35, 0.16), (frames // 2, 0.0, cam_y, 0.05), (frames, 0.14, cam_y - 0.08, 0.0)]:
        cam.location = (cx, cy, cz)
        cam.rotation_euler = (Vector((0, 0, 0.05)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)

data = cfg.get("data") or {}

if scene_type == "prompt":
    # Rich saturated clay_plasticine
    m_amber = make_mat("A", (0.96, 0.48, 0.06), 0.48, 0.24, 0.26, scale=28.0)
    m_blue  = make_mat("B", (0.08, 0.40, 0.86), 0.48, 0.24, 0.26, scale=28.0)
    m_mint  = make_mat("M", (0.04, 0.68, 0.44), 0.48, 0.24, 0.26, scale=28.0)
    m_cream = make_mat("C", (0.04, 0.06, 0.11), 0.34, 0.04, 0.35, scale=30.0)
    m_yel   = make_mat("Y", (0.98, 0.72, 0.02), 0.44, 0.18, 0.28, scale=28.0)
    m_coral = make_mat("R", (0.92, 0.20, 0.14), 0.46, 0.22, 0.26, scale=28.0)

    badge_t = str(data.get("badge", "INTERVIEWER"))
    q_t1 = str(data.get("question", "Interview Question"))
    q_t2 = str(data.get("subtitle", "Solve cleanly & handle edge cases"))
    in_title = str(data.get("input_title", "INPUT"))
    in_rows = [str(x) for x in (data.get("input_items") or ["row_1", "row_2", "row_3", "row_4"])][:6]
    out_title = str(data.get("output_title", f"EXPECTED ({len(data.get('output_rows') or []) or 2})"))
    out_rows = [str(x) for x in (data.get("output_rows") or ["res_1", "res_2"])][:6]
    rule_t = str(data.get("rule_pill", "Handle Ties  |  Handle NULL"))

    b = slab("Badge", 3.05, 0.34, 0.56, (0, 0, 2.38), m_coral, 0.14)
    bt = txt(badge_t, (0, -0.20, 2.38), 0.25, m_white, max_w=2.65)
    pop_in(b, cf(0.02), cf(0.12), dy=0.0, dz=0.8)
    pop_in(bt, cf(0.02), cf(0.12), dy=0.0, dz=0.8)

    qc = slab("QCard", 4.18, 0.34, 1.18, (0, 0, 1.32), m_amber, 0.13)
    qt1 = txt(q_t1, (0, -0.20, 1.56), 0.235, m_ink, max_w=3.80)
    qt2 = txt(q_t2, (0, -0.20, 1.12), 0.185, m_ink, max_w=3.80)
    for o in (qc, qt1, qt2):
        pop_in(o, cf(0.06), cf(0.18), dy=1.2)

    inc = slab("In", 1.90, 0.32, 2.38, (-1.08, 0, -0.68), m_blue, 0.12)
    inh = txt(in_title, (-1.08, -0.19, 0.22), 0.16, m_white, max_w=1.65)
    pop_in(inc, cf(0.14), cf(0.24), dz=-0.8)
    pop_in(inh, cf(0.14), cf(0.24), dz=-0.8)
    in_n = max(1, len(in_rows))
    in_step = min(0.44, 1.72 / in_n)
    in_h = max(0.22, in_step * 0.76)
    in_top = 0.22 - 0.38 - (1.72 - in_n * in_step) * 0.35
    for i, rw in enumerate(in_rows):
        rz = in_top - i * in_step
        r_obj = slab(f"InR{i}", 1.68, 0.24, in_h, (-1.08, -0.17, rz), m_cream, 0.06)
        r_txt = txt(rw, (-1.08, -0.31, rz), 0.185, m_white, max_w=1.52)
        sf = cf(0.20 + i * 0.05)
        pop_in(r_obj, sf, min(frames, sf + max(6, cf(0.10))), dy=-1.1)
        pop_in(r_txt, sf, min(frames, sf + max(6, cf(0.10))), dy=-1.1)

    ouc = slab("Out", 2.14, 0.32, 2.38, (1.06, 0, -0.68), m_mint, 0.12)
    ouh = txt(out_title, (1.06, -0.19, 0.22), 0.185, m_white, max_w=1.92)
    pop_in(ouc, cf(0.32), cf(0.42), dz=-0.8)
    pop_in(ouh, cf(0.32), cf(0.42), dz=-0.8)
    ou_n = max(1, len(out_rows))
    ou_step = min(0.56, 1.78 / ou_n)
    ou_h = max(0.22, ou_step * 0.76)
    ou_top = 0.22 - 0.36 - (1.78 - ou_n * ou_step) * 0.35
    for i, rw in enumerate(out_rows):
        rz = ou_top - i * ou_step
        r_obj = slab(f"OuR{i}", 1.92, 0.26, ou_h, (1.06, -0.17, rz), m_cream, 0.06)
        r_txt = txt(rw, (1.06, -0.32, rz), 0.185, m_white, max_w=1.76)
        sf = cf(0.40 + i * 0.055)
        pop_in(r_obj, sf, min(frames, sf + max(6, cf(0.10))), dy=-1.1)
        pop_in(r_txt, sf, min(frames, sf + max(6, cf(0.10))), dy=-1.1)

    rc = slab("Rule", 3.84, 0.32, 0.56, (0, 0, -2.28), m_yel, 0.13)
    rt = txt(rule_t, (0, -0.19, -2.28), 0.22, m_ink, max_w=3.55)
    pop_in(rc, cf(0.76), cf(0.88), dz=-0.7)
    pop_in(rt, cf(0.76), cf(0.88), dz=-0.7)
    add_lights((1.0, 0.78, 0.28))

elif scene_type == "code":
    # Honey-walnut wood_montessori + deep obsidian slate IDE
    m_wood  = make_mat("W", (0.58, 0.32, 0.12), 0.50, 0.22, 0.22, scale=22.0)
    m_slate = make_mat("S", (0.025, 0.035, 0.065), 0.78, 0.04, 0.05)
    m_bar   = make_mat("B", (0.065, 0.095, 0.165), 0.72, 0.02, 0.05)
    m_sky   = make_mat("K", (0.32, 0.82, 1.00), 0.45, 0.0, 0.0, em=0.95)
    m_vio   = make_mat("V", (0.42, 0.20, 0.88), 0.46, 0.16, 0.26)
    m_mint  = make_mat("M", (0.20, 1.00, 0.68), 0.45, 0.0, 0.0, em=0.95)
    m_gold  = make_mat("G", (1.00, 0.84, 0.18), 0.45, 0.0, 0.0, em=0.95)
    m_coral = make_mat("Co", (1.00, 0.62, 0.48), 0.45, 0.0, 0.0, em=0.90)
    m_cream = make_mat("C", (1.00, 1.00, 1.00), 0.45, 0.0, 0.0, em=0.90)

    def pick_line_mat(line_str: str):
        u = line_str.strip().upper()
        if any(k in u for k in ("WHERE ", "ON ", "AND ", "OR ")) and any(op in u for op in ("<", ">", "=", "IS NOT")):
            return m_mint
        if any(k in u for k in ("OVER", "ROW_NUMBER", "DENSE_RANK", "RANK(", "DATEADD", "LAG(", "LEAD(", "SUM(", "COUNT(", "DEF ")):
            return m_gold
        if "'" in line_str or '"' in line_str:
            return m_coral
        if re.match(r"^(WITH|SELECT|FROM|JOIN|LEFT|RIGHT|INNER|GROUP|ORDER|PARTITION|LIMIT|HAVING|CASE|WHEN|END|RETURN|IMPORT|FOR|IF)\b", u):
            return m_sky
        return m_cream

    badge_t = str(data.get("badge", "CANDIDATE • LIVE SQL"))
    filename = str(data.get("filename", "solution.sql"))
    raw_lines = data.get("lines") or ["SELECT *", "FROM table_a", "WHERE status = 'ok';"]
    lines = [str(x) for x in raw_lines][:17]
    callouts = [str(x) for x in (data.get("callouts") or ["1. Logic", "2. Filter", "3. Output"])][:3]

    hb = slab("Hdr", 3.68, 0.32, 0.52, (0, 0, 2.74), m_vio, 0.12)
    ht = txt(badge_t, (0, -0.19, 2.74), 0.21, m_white, max_w=3.30)
    pop_in(hb, cf(0.01), cf(0.10))
    pop_in(ht, cf(0.01), cf(0.10))

    wf = slab("WF", 4.46, 0.34, 4.46, (0, 0.12, 0.08), m_wood, 0.12)
    ib = slab("IB", 4.12, 0.26, 4.12, (0, 0.0, 0.08), m_slate, 0.08)
    pop_in(wf, cf(0.03), cf(0.12), dy=1.2)
    pop_in(ib, cf(0.04), cf(0.14), dy=1.2)

    for di, (dx, dc) in enumerate([(-1.72, (1.0, 0.18, 0.16)), (-1.48, (1.0, 0.72, 0.06)), (-1.24, (0.08, 0.92, 0.38))]):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.072, location=(dx, -0.16, 1.92))
        dot = bpy.context.active_object
        bpy.ops.object.shade_smooth()
        dot.data.materials.append(make_mat(f"D{di}", dc, 0.22, 0.0, 0.85, em=0.35))
        pop_in(dot, cf(0.05), cf(0.14), dy=1.2)
    fn_t = txt(filename, (1.82, -0.16, 1.92), 0.12, m_cream, "RIGHT", max_w=2.0)
    pop_in(fn_t, cf(0.05), cf(0.14), dy=1.2)

    ln_n = max(1, len(lines))
    step_z = min(0.32, 3.55 / ln_n)
    top_z = 1.62 - (3.55 - ln_n * step_z) * 0.25
    base_fs = min(0.16, max(0.12, step_z * 0.56))
    hl_indices = []
    for i, ln in enumerate(lines):
        lz = top_z - i * step_z
        lm = pick_line_mat(ln)
        if lm in (m_gold, m_mint):
            hl_indices.append(i)
            hb_row = slab(f"HL{i}", 3.68, 0.04, max(0.18, step_z * 0.86), (0.04, -0.135, lz), m_bar, 0.015)
            sf_b = cf(0.12 + i * (0.58 / max(1, ln_n)))
            pop_in(hb_row, sf_b, min(frames, sf_b + max(5, cf(0.07))), dy=-0.5)
        lt = txt(ln, (-1.80, -0.22, lz), base_fs, lm, "LEFT", max_w=3.55, mono=True)
        sf = cf(0.11 + i * (0.58 / max(1, ln_n)))
        pop_in(lt, sf, min(frames, sf + max(5, cf(0.07))), dy=-0.7)

    # Animated glowing gold left-gutter cursor (zero text overlap!)
    cur_z0 = top_z - (hl_indices[0] if hl_indices else 0) * step_z
    cur = slab("Cur", 0.09, 0.08, max(0.18, step_z * 0.86), (-1.92, -0.20, cur_z0), make_mat("Cur", (1.0, 0.80, 0.08), 0.2, 0.0, 0.5, em=2.2), 0.015)
    if frames > 1:
        targets = hl_indices if hl_indices else [0, ln_n - 1]
        cur.scale = (0.01, 0.01, 0.01)
        cur.keyframe_insert("scale", frame=1)
        cur.scale = (1.0, 1.0, 1.0)
        cur.keyframe_insert("scale", frame=cf(0.14))
        for ti, idx_t in enumerate(targets[:4]):
            cur.location.z = top_z - idx_t * step_z
            cur.keyframe_insert("location", frame=cf(0.16 + ti * (0.62 / max(1, min(4, len(targets))))))
        cur.location.z = top_z - targets[-1] * step_z
        cur.keyframe_insert("location", frame=frames)

    p_mats = [
        make_mat("P1", (0.08, 0.44, 0.90), 0.42, 0.14, 0.30),
        make_mat("P2", (0.04, 0.72, 0.48), 0.42, 0.14, 0.30),
        make_mat("P3", (0.98, 0.70, 0.04), 0.42, 0.14, 0.30),
    ]
    for pi, pl in enumerate(callouts):
        px = -1.42 + pi * 1.42
        pb = slab(f"P{pi}", 1.38, 0.30, 0.56, (px, -0.05, -2.56), p_mats[pi], 0.10)
        pt = txt(pl, (px, -0.23, -2.56), 0.185, m_white if pi < 2 else m_ink, max_w=1.24)
        sf = cf(0.68 + pi * 0.07)
        pop_in(pb, sf, min(frames, sf + max(6, cf(0.09))), dy=-1.0)
        pop_in(pt, sf, min(frames, sf + max(6, cf(0.09))), dy=-1.0)
    add_lights((1.0, 0.78, 0.30))

elif scene_type == "verify":
    # Deep glossy candied toy_vinyl
    m_sky  = make_mat("K", (0.05, 0.44, 0.94), 0.12, 0.0, 1.0, em=0.06)
    m_mint = make_mat("M", (0.02, 0.74, 0.48), 0.12, 0.0, 1.0, em=0.08)
    m_dark = make_mat("D", (0.025, 0.040, 0.075), 0.18, 0.0, 0.95)
    m_glow = make_mat("G", (0.16, 1.00, 0.64), 0.08, 0.0, 1.0, em=2.6)
    m_cor  = make_mat("R", (0.94, 0.24, 0.12), 0.12, 0.0, 1.0, em=0.06)

    badge_t = str(data.get("badge", "RUN SQL • VERIFY"))
    l_title = str(data.get("left_title", "EXPECTED"))
    r_title = str(data.get("right_title", "YOUR SQL"))
    rows = [str(x) for x in (data.get("rows") or ["Row 1", "Row 2", "Row 3"])][:6]
    pass_t = str(data.get("result_badge", f"{len(rows)} / {len(rows)} EXACT MATCH • PASS"))

    hb = slab("Hdr", 3.60, 0.34, 0.54, (0, 0, 2.28), m_cor, 0.14)
    ht = txt(badge_t, (0, -0.20, 2.28), 0.22, m_white, max_w=3.20)
    pop_in(hb, cf(0.02), cf(0.12))
    pop_in(ht, cf(0.02), cf(0.12))

    lt_tab = slab("LT", 1.90, 0.34, 2.88, (-1.18, 0, 0.22), m_sky, 0.14)
    rt_tab = slab("RT", 1.90, 0.34, 2.88, (1.18, 0, 0.22), m_mint, 0.14)
    lh = txt(l_title, (-1.18, -0.20, 1.38), 0.175, m_white, max_w=1.65)
    rh = txt(r_title, (1.18, -0.20, 1.38), 0.175, m_white, max_w=1.65)
    for o in (lt_tab, rt_tab, lh, rh):
        pop_in(o, cf(0.05), cf(0.16))

    rn = max(1, len(rows))
    r_step = min(0.68, 2.22 / rn)
    r_h = max(0.26, r_step * 0.68)
    r_top = 0.96 - (2.22 - rn * r_step) * 0.25
    for i, rw in enumerate(rows):
        rz = r_top - i * r_step
        lb = slab(f"L{i}", 1.70, 0.22, r_h, (-1.18, -0.17, rz), m_dark, 0.06)
        lt = txt(rw, (-1.18, -0.30, rz), 0.17, m_white, max_w=1.54)
        rb = slab(f"R{i}", 1.70, 0.22, r_h, (1.18, -0.17, rz), m_dark, 0.06)
        rt = txt(rw, (1.18, -0.30, rz), 0.17, m_white, max_w=1.54)
        lsf = cf(0.10 + i * 0.03)
        pop_in(lb, lsf, min(frames, lsf + max(5, cf(0.07))))
        pop_in(lt, lsf, min(frames, lsf + max(5, cf(0.07))))

        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.115 if rn <= 4 else 0.095, location=(0.0, -0.30, rz))
        orb = bpy.context.active_object
        bpy.ops.object.shade_smooth()
        orb.data.materials.append(m_glow)
        sf = cf(0.20 + i * (0.48 / max(1, rn)))
        if frames > 1:
            orb.location = (-0.34, -0.26, rz)
            orb.scale = (0.01, 0.01, 0.01)
            orb.keyframe_insert("location", frame=sf)
            orb.keyframe_insert("scale", frame=sf)
            orb.location = (0.0, -0.36, rz)
            orb.scale = (1.15, 1.15, 1.15)
            orb.keyframe_insert("location", frame=min(frames, sf + max(3, cf(0.05))))
            orb.keyframe_insert("scale", frame=min(frames, sf + max(3, cf(0.05))))
            orb.location = (0.0, -0.30, rz)
            orb.scale = (1.0, 1.0, 1.0)
            orb.keyframe_insert("location", frame=min(frames, sf + max(6, cf(0.09))))
            orb.keyframe_insert("scale", frame=min(frames, sf + max(6, cf(0.09))))
        rsf = min(frames - 2, sf + max(4, cf(0.05)))
        pop_in(rb, rsf, min(frames, rsf + max(5, cf(0.07))))
        pop_in(rt, rsf, min(frames, rsf + max(5, cf(0.07))))

    pb = slab("Pass", 3.74, 0.36, 0.64, (0, -0.10, -1.92), m_mint, 0.17)
    pt = txt(pass_t, (0, -0.31, -1.92), 0.185, m_white, max_w=3.40)
    pop_in(pb, cf(0.76), cf(0.89))
    pop_in(pt, cf(0.76), cf(0.89))
    add_lights((0.28, 1.0, 0.66))

else:  # "followups"
    # Vibrant plush felt_wool + clay
    m_yel   = make_mat("Y", (0.98, 0.68, 0.02), 0.94, 0.32, 0.0, sheen=1.0, scale=65.0)
    m_coral = make_mat("R", (0.92, 0.18, 0.22), 0.94, 0.32, 0.0, sheen=1.0, scale=65.0)
    m_mint  = make_mat("M", (0.04, 0.68, 0.44), 0.94, 0.32, 0.0, sheen=1.0, scale=65.0)
    m_cream = make_mat("C", (0.98, 0.94, 0.84), 0.78, 0.18, 0.0, sheen=0.55, scale=50.0)

    badge_t = str(data.get("badge", "ROUND 2 • FOLLOW-UPS"))
    footer_t = str(data.get("footer_pill", "SAVE FOR NEXT INTERVIEW"))
    raw_cards = data.get("cards") or [
        {"q": "Q1: Scale?", "a": "Explain time & space tradeoff"},
        {"q": "Q2: Edge Cases?", "a": "Handle duplicates & NULLs"},
        {"q": "Q3: Alternative?", "a": "Compare with window function"},
    ]
    cards = []
    for item in raw_cards[:3]:
        if isinstance(item, dict):
            cards.append((str(item.get("q", "Follow-Up")), str(item.get("a", ""))))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            cards.append((str(item[0]), str(item[1])))
        else:
            cards.append((str(item), ""))

    hb = slab("Hdr", 3.68, 0.36, 0.60, (0, 0, 2.28), m_mint, 0.16)
    ht = txt(badge_t, (0, -0.21, 2.28), 0.20, m_white, max_w=3.30)
    swing_in(hb, cf(0.02), cf(0.12), dx=0.0)
    swing_in(ht, cf(0.02), cf(0.12), dx=0.0)

    c_mats = [(m_yel, m_ink, -2.2), (m_coral, m_white, 2.2), (m_mint, m_white, -2.2)]
    c_zs = [1.02, -0.05, -1.12]
    for i, (q, a) in enumerate(cards):
        cm, tc, dx = c_mats[i % 3]
        cz = c_zs[i]
        c_obj = slab(f"C{i}", 4.18, 0.36, 0.92, (0, 0, cz), cm, 0.16)
        qt = txt(q, (0, -0.21, cz + 0.19), 0.225, tc, max_w=3.82)
        at = txt(a, (0, -0.21, cz - 0.17), 0.18, tc, max_w=3.82)
        sf = cf(0.14 + i * 0.22)
        ef = min(frames, sf + max(7, cf(0.14)))
        for o in (c_obj, qt, at):
            swing_in(o, sf, ef, dx=dx)

    bot = slab("Bot", 3.48, 0.34, 0.50, (0, 0, -2.20), m_cream, 0.13)
    bt = txt(footer_t, (0, -0.20, -2.20), 0.155, m_ink, max_w=3.15)
    swing_in(bot, cf(0.76), cf(0.88), dx=0.0)
    swing_in(bt, cf(0.76), cf(0.88), dx=0.0)
    add_lights((1.0, 0.78, 0.36))

if frames <= 1:
    scene.render.filepath = str(out_dir / "frame_00001.png")
    bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
print("DYNAMIC_CRAFT_OK:", scene_type, frames, out_dir)
