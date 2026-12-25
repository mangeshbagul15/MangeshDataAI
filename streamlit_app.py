"""MangeshDataAI — ClayReel Studio (Works on BOTH Local & Streamlit Community Cloud!)."""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

# Load Streamlit Cloud secrets into os.environ when running on Cloud
try:
    for _k, _v in st.secrets.items():
        if isinstance(_v, str) and _k not in os.environ:
            os.environ[_k] = _v
except Exception:
    pass

from backend.config import (
    AVAILABLE_VOICES,
    DEFAULT_VOICE,
    ENGINES_DIR,
    LOGOS_DIR,
    MOOD_PALETTES,
    PROJECTS_DIR,
)
from backend.engine_registry import ALL_ENGINES
from backend.planner import create_project_plan, save_json
from backend.tts import generate_tts

st.set_page_config(
    page_title="MangeshDataAI — ClayReel Studio",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Dark Clay Styling
st.markdown(
    """
    <style>
      .stApp { background: #1B1924; color: #F2EFF9; }
      .block-container { padding-top: 1.8rem !important; max-width: 1380px; }
      section[data-testid="stSidebar"] { background: #24212E; }
      div[data-testid="stMetric"] {
        background: #2D293A; border-radius: 20px; padding: 14px 18px;
        box-shadow: 8px 10px 22px rgba(0,0,0,0.38), inset 1px 1px 3px rgba(255,255,255,0.07);
        border: 1px solid rgba(255,255,255,0.06);
      }
      div[data-testid="stMetric"] [data-testid="stMetricValue"] { font-size: 1.7rem !important; }
      .stButton > button {
        border-radius: 16px; font-weight: 800; border: none;
      }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_inline_logos() -> dict[str, dict[str, str]]:
    cat_path = LOGOS_DIR / "catalog.json"
    if not cat_path.exists():
        return {}
    cat = json.loads(cat_path.read_text(encoding="utf-8"))
    out: dict[str, dict[str, str]] = {}
    for k, m in cat.items():
        svg_file = LOGOS_DIR / m["file"]
        if svg_file.exists():
            out[k] = {
                "svg": svg_file.read_text(encoding="utf-8", errors="ignore"),
                "tint": m.get("tint", "#FFFFFF"),
                "label": m.get("label", k.title()),
            }
    return out


@st.cache_data
def load_stage_bundles() -> tuple[str, str, str, str, str]:
    stage_html = (ENGINES_DIR / "stage.html").read_text(encoding="utf-8")
    presets_js = (ENGINES_DIR / "presets_200.js").read_text(encoding="utf-8") if (ENGINES_DIR / "presets_200.js").exists() else ""
    domain_js = (ENGINES_DIR / "domain_presets_200.js").read_text(encoding="utf-8") if (ENGINES_DIR / "domain_presets_200.js").exists() else ""
    packs_js = (ENGINES_DIR / "category_packs_1400.js").read_text(encoding="utf-8") if (ENGINES_DIR / "category_packs_1400.js").exists() else ""
    stage_js = (ENGINES_DIR / "stage.js").read_text(encoding="utf-8")
    return stage_html, presets_js, domain_js, packs_js, stage_js


def build_stage_html(project: dict, preview_time: float = 0.8) -> str:
    stage_html, presets_js, domain_js, packs_js, stage_js = load_stage_bundles()
    logos = load_inline_logos()
    payload = dict(project)
    payload["palette_tokens"] = MOOD_PALETTES.get(project.get("palette", "oled_obsidian"), next(iter(MOOD_PALETTES.values())))
    payload["logos"] = logos
    injected = stage_html.replace(
        "<!--__STAGE_SCRIPT__-->",
        (
            f"<script>window.__PROJECT__ = {json.dumps(payload, ensure_ascii=False)};</script>\n"
            f"<script>{presets_js}</script>\n"
            f"<script>{domain_js}</script>\n"
            f"<script>{packs_js}</script>\n"
            f"<script>{stage_js}</script>\n"
            f"<script>setTimeout(()=>window.seekToFrame({preview_time:.2f}), 60);</script>"
        ),
    )
    # Scale 1080x1920 cleanly inside the Streamlit iframe
    wrapper = f"""
    <div style="width:324px;height:576px;overflow:hidden;border-radius:26px;margin:0 auto;box-shadow:0 18px 42px rgba(0,0,0,0.55);border:6px solid #2F2B3F;">
      <iframe style="width:1080px;height:1920px;border:0;transform:scale(0.3);transform-origin:top left;"
              srcdoc='{injected.replace("&", "&amp;").replace(chr(39), "&#39;")}'></iframe>
    </div>"""
    return wrapper


def local_render_available() -> bool:
    return shutil.which("ffmpeg") is not None


# Header
st.markdown("### 🎬 MangeshDataAI — Dark Clay Director's Studio")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Clay Engines", f"{len(ALL_ENGINES):,}")
c2.metric("Official SVGs", f"{len(load_inline_logos())}")
c3.metric("Palettes", f"{len(MOOD_PALETTES)}", "10 Dark • 25 Color")
c4.metric("Mode", "Local" if local_render_available() else "Cloud", "MP4 Ready" if local_render_available() else "Preview + TTS")

# Sidebar Controls
with st.sidebar:
    st.markdown("## 🎛️ Controls")
    topic = st.text_area(
        "Topic / Scenario",
        value="Apache Kafka vs RabbitMQ in Data Engineering",
        height=85,
    )
    prewritten = st.text_area(
        "Pre-written Script (Optional — 0 LLM calls)",
        value="",
        height=70,
    )
    dur_mode = st.radio("Duration Mode", ["ai_decide", "manual"], horizontal=True)
    manual_dur = st.slider("Target Seconds", 15, 90, 28) if dur_mode == "manual" else 28

    pal_mode = st.radio("Palette Mode", ["dark", "color", "auto"], horizontal=True, format_func=lambda x: {"dark": "🖤 Dark", "color": "🎨 Color", "auto": "✨ Mix"}[x])
    pal_choices = [
        k for k, v in MOOD_PALETTES.items()
        if pal_mode == "auto" or (pal_mode == "dark" and v.get("mode") == "dark") or (pal_mode == "color" and v.get("mode", "color") != "dark")
    ]
    chosen_pal = st.selectbox("Palette (optional override)", ["Auto (No Repeat)"] + pal_choices)

    voice_ids = [v["id"] for v in AVAILABLE_VOICES]
    voice = st.selectbox("Edge-TTS Voice", voice_ids, index=voice_ids.index(DEFAULT_VOICE))
    speed = st.select_slider("Voice Speed", options=[0.9, 1.0, 1.1, 1.2], value=1.0)
    k_style = st.selectbox("Karaoke Style", ["pill", "bounce", "glow", "underline", "gradient", "neon", "mint", "sticker"])

    b1, b2 = st.columns(2)
    gen_local = b1.button("Plan (Local)", use_container_width=True)
    gen_ai = b2.button("✨ AI Plan", use_container_width=True, type="primary")

if gen_local or gen_ai or "project" not in st.session_state:
    with st.spinner("Building storyboard..."):
        st.session_state["project"] = create_project_plan(
            topic=topic.strip() or "Modern Data Pipeline",
            prewritten_script=prewritten.strip(),
            duration_mode=dur_mode,
            manual_duration=manual_dur,
            voice=voice,
            speed=speed,
            karaoke_style=k_style,
            palette=None if chosen_pal.startswith("Auto") else chosen_pal,
            palette_mode=pal_mode,
            use_ai=bool(gen_ai),
        )

proj = st.session_state["project"]
proj["karaoke_style"] = k_style

left, right = st.columns([1.0, 1.35])

with left:
    st.markdown(f"**Live 9:16 Stage** • `{proj.get('palette')}` • `{proj.get('source')}`")
    t_val = st.slider("Scrub Frame (seconds)", 0.0, float(proj.get("target_duration", 24.0)), 1.0, 0.2)
    components.html(build_stage_html(proj, t_val), height=595)

with right:
    st.markdown(f"#### {proj.get('title', '')}")
    st.caption(proj.get("subtitle", ""))

    for i, b in enumerate(proj.get("beats", [])):
        with st.expander(f"{b['label']} — `{b['engine']}` ({b['start']}s–{b['end']}s)", expanded=(i == 0)):
            b["spoken_text"] = st.text_input("Narration", value=b.get("spoken_text", ""), key=f"spk_{proj['id']}_{i}")
            eng_idx = ALL_ENGINES.index(b["engine"]) if b.get("engine") in ALL_ENGINES else 0
            b["engine"] = st.selectbox("Engine (1,462 available)", ALL_ENGINES, index=eng_idx, key=f"eng_{proj['id']}_{i}")

    proj["full_script"] = " ".join(b.get("spoken_text", "") for b in proj.get("beats", []))

    col_tts, col_exp = st.columns(2)
    if col_tts.button("🔊 Generate Edge-TTS Audio", use_container_width=True):
        with st.spinner("Generating voiceover..."):
            try:
                out_mp3 = PROJECTS_DIR / proj["id"] / "audio.mp3"
                res = generate_tts(proj["full_script"], out_mp3, voice=voice, speed=speed)
                st.audio(str(out_mp3), format="audio/mp3")
                st.success(f"TTS Ready: {res['voice']} ({res['duration']:.1f}s, {len(res['words'])} words)")
            except Exception as e:
                st.error(f"TTS error: {e}")

    # Local MP4 render vs Cloud HTML/SRT download
    if local_render_available():
        fps = st.select_slider("Export FPS (Local)", options=[10, 15, 30], value=15)
        if col_exp.button("🎬 Render 1080×1920 MP4", use_container_width=True, type="primary"):
            with st.spinner("Rendering 1080×1920 MP4 (Playwright + FFmpeg)..."):
                try:
                    from backend.renderer import render_project_mp4
                    pdir = PROJECTS_DIR / proj["id"]
                    pdir.mkdir(parents=True, exist_ok=True)
                    save_json(pdir / "project.json", proj)
                    mp4 = render_project_mp4(proj, fps=fps)
                    st.success(f"Rendered: {mp4.name}")
                    st.download_button("⬇ Download MP4", data=mp4.read_bytes(), file_name=mp4.name, mime="video/mp4")
                except Exception as e:
                    st.error(f"Render error: {e}")
    else:
        col_exp.info("Cloud mode: Download `.json` / `.srt` pack here; run `python run.py` locally for MP4 export.")

    st.download_button(
        "📋 Download project.json",
        data=json.dumps(proj, indent=2, ensure_ascii=False),
        file_name=f"{proj['id']}.json",
        mime="application/json",
    )
