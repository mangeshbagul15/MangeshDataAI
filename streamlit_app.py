"""MangeshDataAI — Dark Clay Director's Studio (Option 3 UI).
Works seamlessly on BOTH Local and Streamlit Community Cloud!
"""
from __future__ import annotations

import base64
import html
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
    ASSETS_DIR,
    AVAILABLE_VOICES,
    DEFAULT_FPS,
    DEFAULT_RESOLUTION,
    DEFAULT_VOICE,
    ENGINES_DIR,
    EXPORT_FPS_OPTIONS,
    EXPORT_RESOLUTIONS,
    LOGOS_DIR,
    MOOD_PALETTES,
    PROJECTS_DIR,
)
from backend.director_chat import run_director_chat
from backend.engine_registry import ALL_ENGINES
from backend.planner import create_project_plan, save_json
from backend.tts import align_beats_to_words, generate_expressive_beats_tts, generate_tts

st.set_page_config(
    page_title="MangeshDataAI — Dark Clay Director's Studio",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Option 3: Dark Clay Director's Studio CSS
st.markdown(
    """
    <style>
      /* Base shell */
      .stApp {
        background:
          radial-gradient(circle at 12% 8%, rgba(88, 70, 178, 0.22) 0%, transparent 42%),
          radial-gradient(circle at 88% 14%, rgba(30, 152, 138, 0.16) 0%, transparent 38%),
          radial-gradient(circle at 50% 92%, rgba(56, 98, 178, 0.14) 0%, transparent 46%),
          #0E0D15;
        color: #F2EFF9;
        font-family: "Inter", "Segoe UI", Roboto, sans-serif;
      }
      header[data-testid="stHeader"] { background: transparent !important; height: 2.2rem !important; }
      section[data-testid="stSidebar"] { display: none; }
      [data-testid="collapsedControl"] { display: none; }
      .block-container {
        padding: 1.8rem 1.8rem 2.2rem 1.8rem !important;
        max-width: 100% !important;
        width: 100% !important;
      }

      /* Full-width responsive tab bar (recessed clay groove + glowing active pill) */
      div[data-testid="stTabs"] [role="tablist"] {
        background: #14131F;
        border: 1px solid rgba(255,255,255,0.07);
        border-radius: 18px;
        padding: 6px;
        gap: 8px;
        flex-wrap: nowrap;
        overflow-x: auto;
        scrollbar-width: none;
        box-shadow: inset 3px 3px 8px rgba(0,0,0,0.5);
        margin-bottom: 12px;
      }
      div[data-testid="stTabs"] [role="tablist"]::-webkit-scrollbar { display: none; }
      div[data-testid="stTabs"] button[role="tab"] {
        white-space: nowrap;
        flex-shrink: 0;
        padding: 8px 16px;
        border-radius: 13px !important;
        color: #B4AEC9 !important;
        font-weight: 800 !important;
        border: 1px solid transparent !important;
        transition: all 0.15s ease;
      }
      div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
        background: linear-gradient(145deg, rgba(86,224,181,0.22), rgba(40,180,136,0.16)) !important;
        color: #6AF0C5 !important;
        border: 1px solid rgba(86,224,181,0.42) !important;
        box-shadow: 0 4px 16px rgba(40,180,136,0.22), inset 0 1px 0 rgba(215,255,242,0.25) !important;
      }
      div[data-testid="stTabs"] [data-baseweb="tab-highlight"] {
        display: none !important;
      }

      /* Seamless fluid iframe scaling inside Stage preview */
      iframe { max-width: 100% !important; }

      /* Top Studio Header Bar */
      .clay-topbar {
        background: linear-gradient(145deg, #2A2636, #211E2C);
        border-radius: 26px;
        padding: 14px 20px;
        margin-bottom: 16px;
        border: 1px solid rgba(255,255,255,0.07);
        box-shadow: 14px 18px 36px rgba(0,0,0,0.48), -6px -6px 18px rgba(62,56,84,0.18), inset 1px 2px 3px rgba(255,255,255,0.08);
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
      }
      .clay-brand {
        display: flex;
        align-items: center;
        gap: 14px;
      }
      .clay-play-icon {
        width: 46px;
        height: 46px;
        border-radius: 16px;
        background: linear-gradient(145deg, #FF8E72, #F26341);
        box-shadow: 0 8px 20px rgba(242,99,65,0.38), inset 2px 2px 4px rgba(255,224,214,0.55);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 20px;
        color: #fff;
        font-weight: 900;
      }
      .clay-title {
        font-size: 1.18rem;
        font-weight: 900;
        color: #FFFFFF;
        letter-spacing: -0.01em;
        line-height: 1.2;
      }
      .clay-sub {
        font-size: 0.76rem;
        color: #9E98B3;
        margin-top: 2px;
      }
      .clay-pills {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        align-items: center;
      }
      .pill-mint {
        background: rgba(40,180,136,0.16);
        color: #56E0B5;
        border: 1px solid rgba(86,224,181,0.35);
        padding: 5px 12px;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 800;
      }
      .pill-lav {
        background: rgba(118,98,236,0.18);
        color: #B8ACFF;
        border: 1px solid rgba(164,148,255,0.35);
        padding: 5px 12px;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 800;
      }
      .pill-dark {
        background: #1B1824;
        color: #CFC9E2;
        border: 1px solid rgba(255,255,255,0.06);
        padding: 5px 12px;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 700;
        box-shadow: inset 3px 3px 7px rgba(0,0,0,0.45);
      }

      /* Base Dark Clay Panels + Color-Coded Jewel Section Variants */
      .clay-sec-mark { display: none; }
      div[data-testid="stVerticalBlockBorderWrapper"] {
        background: linear-gradient(155deg, #252236, #191726) !important;
        border-radius: 24px !important;
        border: 1px solid rgba(255,255,255,0.08) !important;
        box-shadow: 12px 16px 34px rgba(0,0,0,0.46), -4px -4px 12px rgba(72,64,108,0.14), inset 0 1px 0 rgba(255,255,255,0.10), inset 0 -8px 20px rgba(0,0,0,0.22) !important;
        padding: 16px 18px !important;
      }
      /* Section 1: Royal Indigo-Violet Clay (Topic, Script & Settings) */
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.clay-sec-indigo) {
        background: linear-gradient(155deg, #272049 0%, #181430 100%) !important;
        border: 1px solid rgba(158, 134, 255, 0.30) !important;
        box-shadow: 0 16px 36px rgba(0,0,0,0.48), 0 0 28px rgba(118,98,236,0.10), inset 0 1px 0 rgba(214,200,255,0.22), inset 0 -10px 24px rgba(12,9,28,0.45) !important;
      }
      /* Section 2 Left: Cobalt-Blue Clay (Live 9:16 Stage) */
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.clay-sec-cobalt) {
        background: linear-gradient(155deg, #162442 0%, #0F1930 100%) !important;
        border: 1px solid rgba(96, 165, 250, 0.28) !important;
        box-shadow: 0 16px 36px rgba(0,0,0,0.48), 0 0 28px rgba(59,130,246,0.10), inset 0 1px 0 rgba(191,219,254,0.20), inset 0 -10px 24px rgba(8,14,28,0.45) !important;
      }
      /* Section 2 Right: Teal-Emerald Clay (Export & Render Monitor) */
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.clay-sec-emerald) {
        background: linear-gradient(155deg, #12302B 0%, #0C211E 100%) !important;
        border: 1px solid rgba(52, 211, 153, 0.28) !important;
        box-shadow: 0 16px 36px rgba(0,0,0,0.48), 0 0 28px rgba(16,185,129,0.10), inset 0 1px 0 rgba(167,243,208,0.20), inset 0 -10px 24px rgba(6,22,19,0.45) !important;
      }
      /* Multi-Track Timeline: Midnight Plum Clay */
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.clay-sec-plum) {
        background: linear-gradient(155deg, #2B1E40 0%, #1B1329 100%) !important;
        border: 1px solid rgba(216, 132, 255, 0.26) !important;
        box-shadow: 0 16px 36px rgba(0,0,0,0.48), 0 0 26px rgba(192,132,252,0.09), inset 0 1px 0 rgba(240,210,255,0.18), inset 0 -10px 24px rgba(18,10,28,0.45) !important;
      }
      /* AI Director Chat: Deep Ocean-Cyan Clay */
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.clay-sec-cyan) {
        background: linear-gradient(155deg, #122B3C 0%, #0C1D29 100%) !important;
        border: 1px solid rgba(56, 189, 248, 0.28) !important;
        box-shadow: 0 16px 36px rgba(0,0,0,0.48), 0 0 26px rgba(14,165,233,0.10), inset 0 1px 0 rgba(186,230,253,0.20), inset 0 -10px 24px rgba(6,18,26,0.45) !important;
      }
      /* Asset Library: Slate-Sapphire Clay */
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.clay-sec-slate) {
        background: linear-gradient(155deg, #1E243D 0%, #131729 100%) !important;
        border: 1px solid rgba(129, 140, 248, 0.26) !important;
        box-shadow: 0 16px 36px rgba(0,0,0,0.48), inset 0 1px 0 rgba(199,210,254,0.18), inset 0 -10px 24px rgba(10,12,24,0.45) !important;
      }
      /* Styled Quota Expander (Ocean-Cyan Clay Strip) */
      div[data-testid="stExpander"] details {
        background: linear-gradient(145deg, #122638, #0D1C2B) !important;
        border: 1px solid rgba(56, 189, 248, 0.26) !important;
        border-radius: 16px !important;
        box-shadow: 0 8px 22px rgba(0,0,0,0.34), inset 0 1px 0 rgba(186,230,253,0.14) !important;
      }
      /* Styled Warning/Status Banner (Warm Amber-Gold Clay Strip) */
      div[data-testid="stAlert"] {
        background: linear-gradient(145deg, #312512, #241B0D) !important;
        border: 1px solid rgba(251, 191, 36, 0.34) !important;
        border-radius: 16px !important;
        box-shadow: 0 8px 22px rgba(0,0,0,0.32), inset 0 1px 0 rgba(254,240,138,0.16) !important;
      }
      .panel-head {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 10px;
      }
      .panel-title {
        font-size: 0.86rem;
        font-weight: 800;
        color: #FFFFFF;
        letter-spacing: 0.01em;
      }
      .panel-badge {
        font-size: 0.72rem;
        font-weight: 800;
        color: #56E0B5;
      }
      .panel-badge-lav {
        background: #3A3350;
        color: #FFD84D;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.70rem;
        font-weight: 800;
      }
      .sub-label {
        font-size: 0.73rem;
        font-weight: 800;
        color: #B6B0C9;
        margin: 10px 0 6px 0;
        text-transform: uppercase;
        letter-spacing: 0.04em;
      }

      /* Inputs & Inset Clay Controls (Seamless Dark Dropdowns + Scrollbars) */
      textarea, input[type="text"] {
        background: #1B1824 !important;
        border-radius: 14px !important;
        border: 1px solid rgba(255,255,255,0.09) !important;
        box-shadow: inset 4px 4px 9px rgba(0,0,0,0.48), inset -2px -2px 5px rgba(70,64,92,0.12) !important;
        color: #F4F1FC !important;
      }
      div[data-baseweb="select"] {
        background: #1B1824 !important;
        border-radius: 14px !important;
        border: 1px solid rgba(255,255,255,0.09) !important;
        box-shadow: inset 4px 4px 9px rgba(0,0,0,0.48), inset -2px -2px 5px rgba(70,64,92,0.12) !important;
      }
      div[data-baseweb="select"] > div {
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: #F4F1FC !important;
      }
      div[data-baseweb="select"] svg {
        fill: #B8ACFF !important;
        color: #B8ACFF !important;
      }
      div[data-baseweb="input"] {
        background: #1B1824 !important;
        border-radius: 14px !important;
        border: none !important;
      }
      /* Custom sleek scrollbars across studio */
      ::-webkit-scrollbar { width: 8px; height: 8px; }
      ::-webkit-scrollbar-track { background: #191622; border-radius: 999px; }
      ::-webkit-scrollbar-thumb { background: #4B4366; border-radius: 999px; }
      ::-webkit-scrollbar-thumb:hover { background: #7662EC; }
      .stTextArea label, .stTextInput label, .stSelectbox label, .stRadio label, .stSlider label {
        color: #B6B0C9 !important;
        font-size: 0.74rem !important;
        font-weight: 700 !important;
      }

      /* Clay Buttons (Regular + Download Buttons) */
      .stButton > button,
      [data-testid="stDownloadButton"] > button {
        border-radius: 15px !important;
        font-weight: 800 !important;
        border: 1px solid rgba(255,255,255,0.1) !important;
        background: #231F2E !important;
        color: #EAE6F7 !important;
        box-shadow: 5px 6px 14px rgba(0,0,0,0.34), inset 1px 1px 2px rgba(255,255,255,0.07) !important;
        transition: transform 0.12s ease !important;
      }
      .stButton > button:hover,
      [data-testid="stDownloadButton"] > button:hover {
        transform: translateY(-1px) !important;
        border-color: rgba(164,148,255,0.5) !important;
        color: #FFFFFF !important;
      }
      /* Primary Mint CTA Button (Render & Export MP4 / AI Plan) */
      .stButton > button[kind="primary"] {
        background: linear-gradient(145deg, #56E0B5, #28B488) !important;
        color: #092B20 !important;
        border: none !important;
        box-shadow: 0 8px 20px rgba(40,180,136,0.35), inset 2px 2px 4px rgba(215,255,242,0.55) !important;
      }
      .stButton > button[kind="primary"]:hover {
        color: #062118 !important;
        filter: brightness(1.05);
      }

      /* Scrubber readout */
      .scrubber-bar {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 10px;
        margin-top: 6px;
        font-size: 0.78rem;
        font-weight: 800;
        color: #CFC9E2;
      }
      .play-dot {
        width: 28px;
        height: 28px;
        border-radius: 999px;
        background: linear-gradient(145deg, #FF8E72, #F26341);
        color: #fff;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 11px;
        box-shadow: 0 4px 12px rgba(242,99,65,0.38);
      }
      .seek-code {
        color: #56E0B5;
        font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
        font-size: 0.74rem;
      }

      /* Multi-track beat timeline with horizontal scroll */
      .timeline-wrap {
        display: flex;
        gap: 10px;
        width: 100%;
        margin: 6px 0 12px 0;
        flex-wrap: nowrap;
        overflow-x: auto;
        padding-bottom: 8px;
      }
      .tl-chip {
        border-radius: 14px;
        padding: 8px 12px;
        min-width: 168px;
        flex-shrink: 0;
        color: #fff;
        box-shadow: 5px 6px 14px rgba(0,0,0,0.32), inset 1px 1px 3px rgba(255,255,255,0.22);
      }
      .tl-top {
        font-size: 0.74rem;
        font-weight: 900;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .tl-sub {
        font-size: 0.65rem;
        opacity: 0.9;
        font-family: ui-monospace, monospace;
      }

      /* ---------- Responsive: Ultrawide / Large Desktop (>= 1600px) ---------- */
      @media (min-width: 1600px) {
        .block-container {
          padding: 1.6rem 2.2rem 2.4rem 2.2rem !important;
          max-width: 100% !important;
        }
        .clay-topbar { padding: 14px 24px; }
        .clay-title { font-size: 1.24rem; }
      }

      /* ---------- Responsive: Laptop / Tablet (768px – 1199px) ---------- */
      @media (max-width: 1199px) {
        .block-container {
          padding: 1.4rem 1.1rem 2rem 1.1rem !important;
        }
        .clay-topbar {
          padding: 12px 16px;
          gap: 10px;
        }
        div[data-testid="stHorizontalBlock"] {
          flex-wrap: wrap !important;
        }
        div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
          min-width: 150px !important;
        }
      }

      /* ---------- Responsive: Mobile (<= 767px) ---------- */
      @media (max-width: 767px) {
        .block-container {
          padding: 0.9rem 0.65rem 1.8rem 0.65rem !important;
        }
        .clay-topbar {
          flex-direction: column;
          align-items: flex-start;
          padding: 12px 14px;
          border-radius: 18px;
          gap: 10px;
        }
        .clay-brand { gap: 10px; }
        .clay-play-icon {
          width: 38px;
          height: 38px;
          border-radius: 12px;
          font-size: 16px;
          flex-shrink: 0;
        }
        .clay-title { font-size: 1.0rem; }
        .clay-sub { font-size: 0.68rem; }
        .clay-pills {
          width: 100%;
          gap: 6px;
          overflow-x: auto;
          flex-wrap: nowrap;
          padding-bottom: 2px;
          scrollbar-width: none;
        }
        .clay-pills::-webkit-scrollbar { display: none; }
        .pill-mint, .pill-lav, .pill-dark {
          font-size: 0.66rem;
          padding: 4px 9px;
          white-space: nowrap;
          flex-shrink: 0;
        }
        div[data-testid="stVerticalBlockBorderWrapper"] {
          border-radius: 16px !important;
          padding: 10px 10px !important;
        }
        /* Stack multi-column rows cleanly on phone screens */
        div[data-testid="stHorizontalBlock"] {
          flex-direction: column !important;
          gap: 0.55rem !important;
        }
        div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
          width: 100% !important;
          min-width: 100% !important;
          flex: 1 1 100% !important;
        }
        /* Touch-friendly buttons & dropdowns */
        .stButton > button,
        [data-testid="stDownloadButton"] > button {
          min-height: 44px !important;
          width: 100% !important;
        }
        div[data-testid="stSelectbox"],
        div[data-baseweb="select"] {
          width: 100% !important;
          min-width: 100% !important;
        }
        div[data-baseweb="select"] > div {
          min-height: 44px !important;
        }
        .tl-chip {
          min-width: 142px;
          padding: 7px 10px;
        }
        .panel-head {
          flex-wrap: wrap;
          gap: 6px;
        }
      }
    </style>
    """,
    unsafe_allow_html=True,
)


def _logos_disk_sig() -> tuple[float, int]:
    cat_path = LOGOS_DIR / "catalog.json"
    mtime = cat_path.stat().st_mtime if cat_path.exists() else 0.0
    svg_n = sum(1 for _ in LOGOS_DIR.glob("*.svg")) if LOGOS_DIR.exists() else 0
    return (round(mtime, 2), svg_n)


@st.cache_data
def _load_inline_logos_cached(sig: tuple[float, int]) -> dict[str, dict[str, str]]:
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


def load_inline_logos() -> dict[str, dict[str, str]]:
    return _load_inline_logos_cached(_logos_disk_sig())


@st.cache_data
def load_stage_bundles() -> tuple[str, str, str, str, str, str, str, str, str]:
    stage_html = (ENGINES_DIR / "stage.html").read_text(encoding="utf-8")
    presets_js = (ENGINES_DIR / "presets_200.js").read_text(encoding="utf-8") if (ENGINES_DIR / "presets_200.js").exists() else ""
    domain_js = (ENGINES_DIR / "domain_presets_200.js").read_text(encoding="utf-8") if (ENGINES_DIR / "domain_presets_200.js").exists() else ""
    packs_js = (ENGINES_DIR / "category_packs_1400.js").read_text(encoding="utf-8") if (ENGINES_DIR / "category_packs_1400.js").exists() else ""
    clay_topos_js = (ENGINES_DIR / "clay_topologies_500.js").read_text(encoding="utf-8") if (ENGINES_DIR / "clay_topologies_500.js").exists() else ""
    clay_core_js = (ENGINES_DIR / "clay_core_pack_200.js").read_text(encoding="utf-8") if (ENGINES_DIR / "clay_core_pack_200.js").exists() else ""
    interview_js = (ENGINES_DIR / "interview_pack_12.js").read_text(encoding="utf-8") if (ENGINES_DIR / "interview_pack_12.js").exists() else ""
    pipe_ai_js = (ENGINES_DIR / "pipeline_ai_pack_12.js").read_text(encoding="utf-8") if (ENGINES_DIR / "pipeline_ai_pack_12.js").exists() else ""
    stage_js = (ENGINES_DIR / "stage.js").read_text(encoding="utf-8")
    return stage_html, presets_js, domain_js, packs_js, clay_topos_js, clay_core_js, interview_js, pipe_ai_js, stage_js


def build_asset_grid_html(logos: dict[str, dict[str, str]], query: str) -> str:
    q = query.strip().lower()
    items = [
        (k, v)
        for k, v in logos.items()
        if not q or q in k.lower() or q in v.get("label", "").lower()
    ][:48]
    tiles = []
    for k, v in items:
        svg_bytes = v["svg"].encode("utf-8")
        b64 = base64.b64encode(svg_bytes).decode("ascii")
        label = html.escape(v.get("label", k)[:11])
        tiles.append(
            f"""
            <div class="tile" title="{html.escape(v.get('label', k))}">
              <div class="icon-wrap"><img src="data:image/svg+xml;base64,{b64}" alt="{label}" /></div>
              <div class="lbl">{label}</div>
            </div>
            """
        )
    if not tiles:
        tiles.append('<div class="empty">No matching logos found</div>')
    return f"""
    <!doctype html><html><head><style>
      html, body {{ margin:0; padding:2px 4px 2px 2px; background:transparent; font-family:Inter,Segoe UI,sans-serif; overflow-y:auto; height:100%; box-sizing:border-box; }}
      ::-webkit-scrollbar {{ width:6px; }}
      ::-webkit-scrollbar-track {{ background:#191622; border-radius:999px; }}
      ::-webkit-scrollbar-thumb {{ background:#4E456B; border-radius:999px; }}
      ::-webkit-scrollbar-thumb:hover {{ background:#7662EC; }}
      .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(122px,1fr)); gap:10px; padding-bottom:6px; }}
      .tile {{
        background:#1E1B29;
        border-radius:15px;
        padding:9px 5px 7px 5px;
        text-align:center;
        border:1px solid rgba(255,255,255,0.06);
        box-shadow:inset 3px 3px 7px rgba(0,0,0,0.42), inset -1px -1px 4px rgba(80,72,110,0.14);
      }}
      .tile:hover {{ border-color:rgba(164,148,255,0.48); transform:translateY(-1px); }}
      .icon-wrap {{
        width:30px; height:30px; margin:0 auto 5px auto;
        display:flex; align-items:center; justify-content:center;
        background:rgba(255,255,255,0.06); border-radius:9px; padding:4px;
      }}
      .icon-wrap img {{ width:100%; height:100%; object-fit:contain; }}
      .lbl {{ font-size:10px; font-weight:700; color:#CFC9E2; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
      .empty {{ grid-column:span 3; text-align:center; color:#8D87A3; font-size:11px; padding:24px 0; }}
    </style></head><body><div class="grid">{''.join(tiles)}</div></body></html>
    """


def build_stage_html(project: dict, preview_time: float = 0.8) -> str:
    stage_html, presets_js, domain_js, packs_js, clay_topos_js, clay_core_js, interview_js, pipe_ai_js, stage_js = load_stage_bundles()
    logos = load_inline_logos()
    payload = dict(project)
    payload["palette_tokens"] = MOOD_PALETTES.get(
        project.get("palette", "oled_obsidian"),
        next(iter(MOOD_PALETTES.values())),
    )
    payload["logos"] = logos
    injected = stage_html.replace(
        "<!--__STAGE_SCRIPT__-->",
        (
            f"<script>window.__PROJECT__ = {json.dumps(payload, ensure_ascii=False)};</script>\n"
            f"<script>{presets_js}</script>\n"
            f"<script>{domain_js}</script>\n"
            f"<script>{packs_js}</script>\n"
            f"<script>{clay_topos_js}</script>\n"
            f"<script>{clay_core_js}</script>\n"
            f"<script>{interview_js}</script>\n"
            f"<script>{pipe_ai_js}</script>\n"
            f"<script>{stage_js}</script>\n"
            f"<script>setTimeout(()=>window.seekToFrame({preview_time:.2f}), 60);</script>"
        ),
    )
    escaped = injected.replace("&", "&amp;").replace("'", "&#39;")
    return f"""
    <!doctype html><html><body style="margin:0;background:transparent;display:flex;justify-content:center;padding:6px 0;">
      <div style="
        background:linear-gradient(155deg,#3A354A,#211E2C);
        border-radius:32px;
        padding:9px;
        box-shadow:16px 22px 40px rgba(0,0,0,0.58), -5px -5px 14px rgba(82,74,112,0.22), inset 1px 1px 3px rgba(255,255,255,0.14);
      ">
        <div style="width:270px;height:480px;overflow:hidden;border-radius:24px;background:#14121D;">
          <iframe style="width:1080px;height:1920px;border:0;transform:scale(0.25);transform-origin:top left;"
                  srcdoc='{escaped}'></iframe>
        </div>
      </div>
    </body></html>
    """


def local_render_available() -> bool:
    return shutil.which("ffmpeg") is not None


def fmt_mmss(sec: float) -> str:
    s = max(0, int(round(sec)))
    return f"{s // 60:02d}:{s % 60:02d}"


# --- State Defaults ---
TEMPLATES = [
    ("Pipeline Flow (L→R)", "Real-time CDC with Debezium + Kafka to Snowflake"),
    ("Medallion Stack", "Databricks Medallion Architecture: Bronze Silver Gold"),
    ("Before vs After", "Apache Kafka vs RabbitMQ in Data Engineering"),
    ("AI Agent Loop", "Multi-Agent RAG Pipeline with MCP Tools & Vector DB"),
    ("SQL Partition", "PostgreSQL Full Table Scan vs Partition Pruning"),
]

if "topic_input" not in st.session_state:
    st.session_state["topic_input"] = ""
if "active_tpl" not in st.session_state:
    st.session_state["active_tpl"] = ""
if "stage_view_mode" not in st.session_state:
    st.session_state["stage_view_mode"] = "📱 Live Stage Scrub"
if "karaoke_style" not in st.session_state:
    st.session_state["karaoke_style"] = "pill"
if "chat_history" not in st.session_state:
    st.session_state["chat_history"] = [
        {
            "role": "assistant",
            "content": "नमस्कार! मी तुमचा **AI Video Director** आहे. तुम्ही **Summary** विचारू शकता किंवा थेट बदल सांगू शकता — उदा. *\"OLED dark kar\"*, *\"Beat 1 hook punchy kar\"*, *\"Beat 2 la kafka_partitions lav\"*.",
        }
    ]
if "undo_stack" not in st.session_state:
    st.session_state["undo_stack"] = []
if "chat_suggestions" not in st.session_state:
    st.session_state["chat_suggestions"] = [
        "Summary de ya reel madhe kay banavlay?",
        "Palette OLED dark kar",
        "Beat 1 hook ajun punchy kar",
        "Yat ajun kay sudharna karta yeil suggest kar",
    ]

from backend.engine_registry import CORE_ENGINES
from backend.tts import _TECH_PHRASE_MAP
try:
    from backend.clip_vault import sync_user_clips_into_engine_registry as _sync_vault
    _sync_vault()
except Exception:
    pass

logos = load_inline_logos()
is_local = local_render_available()
mode_badge = "Local • 1080×1920 MP4" if is_local else "Cloud Preview • 1080×1920"

# Compute 100% live real-time counts (zero hardcoded numbers!)
_dark_count = sum(1 for v in MOOD_PALETTES.values() if v.get("mode") == "dark" or "dark" in str(v.get("label", "")).lower() or "obsidian" in str(v.get("label", "")).lower() or "midnight" in str(v.get("label", "")).lower() or "oled" in str(v.get("label", "")).lower())
_color_count = max(0, len(MOOD_PALETTES) - _dark_count)
_audio_dir = ASSETS_DIR / "audio"
_audio_count = len([p for p in _audio_dir.iterdir() if p.is_file()]) if _audio_dir.exists() else 0

# --- Top Studio Header (100% Live Real-Time Dynamic Pills) ---
st.markdown(
    f"""
    <div class="clay-topbar">
      <div class="clay-brand">
        <div class="clay-play-icon">▶</div>
        <div>
          <div class="clay-title">MangeshDataAI — Dark Clay Director's Studio</div>
          <div class="clay-sub">PRO VIDEO EDITOR • Playwright + CSS-3D Clay + Edge-TTS + FFmpeg</div>
        </div>
      </div>
      <div class="clay-pills">
        <span class="pill-mint">● {mode_badge}</span>
        <span class="pill-lav">{len(CORE_ENGINES):,} Core • {len(ALL_ENGINES):,} Total</span>
        <span class="pill-dark">{len(logos):,} SVGs</span>
        <span class="pill-dark">{len(_TECH_PHRASE_MAP):,} TTS • {_audio_count} Audio</span>
        <span class="pill-dark">{len(MOOD_PALETTES)} Palettes ({_dark_count} Dark • {_color_count} Color)</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- Full-Width Horizontal Studio (5 Tabs — Zero Cramped Columns!) ---
tab_ctrl, tab_ai_clips, tab_vault, tab_chat, tab_assets = st.tabs([
    "⚙ Controls & Export",
    "🎞 AI Clips",
    "📦 Clip Vault",
    "💬 AI Chat",
    "🧩 Assets & Templates",
])

with tab_ctrl:
    # ── SECTION 1: FULL-WIDTH TOPIC & PRE-WRITTEN SCRIPT ─────────────────────
    with st.container(border=True):
        st.markdown(
            '<div class="clay-sec-mark clay-sec-indigo"></div>'
            '<div class="panel-head"><span class="panel-title">1. Topic, Script & Global Settings</span>'
            '<span class="panel-badge">Auto Anti-Repeat</span></div>',
            unsafe_allow_html=True,
        )
        ts_c1, ts_c2 = st.columns([1.0, 1.45], gap="medium")
        with ts_c1:
            topic = st.text_area(
                "Topic / Scenario",
                key="topic_input",
                height=104,
                placeholder="e.g. Apache Kafka vs RabbitMQ in Data Engineering",
            )
        with ts_c2:
            prewritten = st.text_area(
                "Pre-written Script (Optional — 0 LLM calls)",
                value="",
                height=104,
                placeholder="Paste your exact [engine: ...] Hindi/English reel script here...",
            )
            if prewritten.strip():
                import re as _re_val
                _tags = [m.group(1).strip() for m in _re_val.finditer(r"\[engine\s*:\s*([a-z0-9_]+)\]", prewritten, flags=_re_val.I)]
                if _tags:
                    from backend.clip_vault import list_user_clips as _lv_u, get_vault_storage_status as _vs_u
                    from backend.hf_i2v import list_ai_clips as _lv_a
                    _known = set(ALL_ENGINES) | {c["engine_id"] for c in _lv_u()} | {c["engine_id"] for c in _lv_a()}
                    _missing = [t for t in dict.fromkeys(_tags) if t not in _known]
                    if not _missing:
                        st.caption(f"🟢 **All {len(_tags)} `[engine: ...]` tag(s) ready locally!**")
                    else:
                        _r2_on = _vs_u().get("r2_enabled", False)
                        _r2_msg = " (Render सुरू होताच Cloudflare R2 मधून auto-check होईल!)" if _r2_on else " (आधी Clip Vault / AI Clips मध्ये सेव्ह करा!)"
                        st.warning(f"⚠️ Local मध्ये **{len(_missing)}** tag(s) सापडले नाहीत: `{'`, `'.join(_missing)}`{_r2_msg}")

        # Horizontal Global Settings Row (all readable, zero truncation!)
        s1, s2, s3, s4, s5, s6, s7 = st.columns([1.0, 1.1, 1.15, 1.25, 1.0, 1.2, 0.95], gap="small")
        with s1:
            dur_mode = st.selectbox(
                "Duration",
                ["ai_decide", "manual"],
                format_func=lambda x: "✨ AI Decide" if x == "ai_decide" else "⏱ Manual",
            )
        with s2:
            voice_ids = [v["id"] for v in AVAILABLE_VOICES]
            voice = st.selectbox("Voice (Hindi)", voice_ids, index=voice_ids.index(DEFAULT_VOICE))

        sfx_labels = {
            "auto": "Auto (Smart)",
            "subtle": "Subtle",
            "punchy": "Punchy",
            "off": "Off",
        }
        bgfx_labels = {
            "dot_beam": "Dot + Beam",
            "haze": "Studio Haze",
            "grid": "Tech Grid",
            "spotlight": "Spotlight",
            "pure": "Pure Dark",
        }
        if "sfx_mode" not in st.session_state:
            st.session_state["sfx_mode"] = "auto"
        if "backdrop_style" not in st.session_state:
            st.session_state["backdrop_style"] = "pure"

        with s3:
            sfx_mode = st.selectbox(
                "SFX",
                list(sfx_labels.keys()),
                index=list(sfx_labels.keys()).index(st.session_state["sfx_mode"]),
                format_func=lambda x: sfx_labels[x],
            )
        with s4:
            backdrop_style = st.selectbox(
                "Backdrop FX",
                list(bgfx_labels.keys()),
                index=list(bgfx_labels.keys()).index(st.session_state["backdrop_style"]),
                format_func=lambda x: bgfx_labels[x],
            )
        with s5:
            pal_mode = st.selectbox(
                "Palette",
                ["color", "dark", "auto"],
                format_func=lambda x: {"dark": "🖤 Dark", "color": "🎨 Color", "auto": "✨ Mix"}[x],
            )
        with s6:
            pal_choices = [
                k for k, v in MOOD_PALETTES.items()
                if pal_mode == "auto"
                or (pal_mode == "dark" and v.get("mode") == "dark")
                or (pal_mode == "color" and v.get("mode", "color") != "dark")
            ]
            chosen_pal = st.selectbox("Override", ["Auto (No Repeat)"] + pal_choices)
        with s7:
            k_map = {
                "pill": "Clay Pill",
                "bounce": "Bounce",
                "glow": "Glow",
                "underline": "Line",
                "gradient": "Grad",
                "neon": "Neon",
                "mint": "Mint",
                "sticker": "Sticker",
            }
            k_style = st.selectbox(
                "Karaoke",
                list(k_map.keys()),
                index=list(k_map.keys()).index(st.session_state["karaoke_style"]),
                format_func=lambda x: k_map[x],
            )
        st.session_state["sfx_mode"] = sfx_mode
        st.session_state["backdrop_style"] = backdrop_style
        st.session_state["karaoke_style"] = k_style

        _speed_labels = {
            0.8: "0.8× (Calm)",
            0.9: "0.9× (Clear)",
            0.95: "0.95× (Smooth)",
            1.0: "1.0× (Natural)",
            1.05: "1.05× (Crisp)",
            1.1: "1.1× (Reels)",
            1.15: "1.15× (Energetic)",
            1.2: "1.2× (Fast)",
            1.3: "1.3× (Turbo)",
        }
        sp_c1, sp_ck, sp_c2, sp_c3, sp_c4 = st.columns([1.55, 1.15, 0.95, 0.8, 0.65], gap="small")
        with sp_c1:
            speed = st.select_slider(
                "Voice Speed",
                options=list(_speed_labels.keys()),
                value=1.05,
                format_func=lambda s: _speed_labels[s],
            )
        with sp_ck:
            k_lead_mode = st.selectbox(
                "Karaoke Lead",
                options=["whisper", "auto", "manual"],
                format_func=lambda m: (
                    "🤖 AI Whisper (Exact)"
                    if m == "whisper"
                    else (
                        f"✨ Auto ({'+' + f'{(0.08 if float(speed) <= 0.90 else (0.12 if float(speed) <= 1.05 else (0.16 if float(speed) <= 1.15 else 0.20))):.2f}'}s)"
                        if m == "auto"
                        else "🎚 Manual"
                    )
                ),
                key="karaoke_lead_mode",
                help="AI Whisper listens to the generated voice (~2s FREE via Groq) for 0.00s exact word timestamps on ANY provider!",
            )
            if k_lead_mode == "manual":
                st.slider(
                    "Manual Offset (s)",
                    min_value=-0.30,
                    max_value=0.40,
                    value=float(st.session_state.get("karaoke_offset", 0.12)),
                    step=0.02,
                    key="karaoke_offset",
                )
        manual_dur = st.slider("Target Seconds (Manual)", 15, 120, 45, step=5) if dur_mode == "manual" else 45
        with sp_c2:
            st.markdown("<div style='height:26px;'></div>", unsafe_allow_html=True)
            gen_ai = st.button("✨ AI Blueprint", use_container_width=True, type="primary")
        with sp_c3:
            st.markdown("<div style='height:26px;'></div>", unsafe_allow_html=True)
            gen_local = st.button("Offline Draft", use_container_width=True)
        with sp_c4:
            st.markdown("<div style='height:26px;'></div>", unsafe_allow_html=True)
            if st.button("🔄 Reset", use_container_width=True):
                for _k in ("project", "last_export", "force_replan", "undo_stack"):
                    st.session_state.pop(_k, None)
                st.session_state["topic_input"] = ""
                st.session_state["active_tpl"] = ""
                st.session_state["stage_view_mode"] = "📱 Live Stage Scrub"
                st.rerun()

    # ── LIVE DYNAMIC 4-PROVIDER QUOTA STRIP (Horizontal!) ────────────────────
    from backend.tts_quota import get_quota_snapshot
    _force_q = bool(st.session_state.pop("force_quota_refresh", False))
    _qsnap = get_quota_snapshot(force_live=_force_q)
    _g, _s, _el = _qsnap["gemini"], _qsnap["sarvam"], _qsnap["elevenlabs"]
    _g_pct = int(round((_g["remaining"] / max(1, _g["capacity"])) * 100)) if _g["capacity"] else 0
    _el_pct = int(round((_el["remaining"] / max(1, _el["capacity"])) * 100)) if _el["capacity"] else 0
    _ar_txt = _qsnap.get("active_route") or "auto:hindi"
    _ar_st_raw = _qsnap.get("active_status") or ""
    _ar_st_html = f" • <span style='color:#7ef7b2;'>{_ar_st_raw}</span>" if _ar_st_raw else ""

    st.markdown(
        f"<div style='margin:4px 0 10px 0;padding:10px 16px;border-radius:16px;"
        f"background:linear-gradient(145deg,#10302C,#0C2220);border:1px solid rgba(52,211,153,0.42);"
        f"box-shadow:0 8px 22px rgba(0,0,0,0.34), inset 0 1px 0 rgba(167,243,208,0.22);"
        f"font-size:12.5px;color:#dfffe9;display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;'>"
        f"<span>🎯 <b>Active Voice Now:</b> <code>{_ar_txt}</code>{_ar_st_html}</span>"
        f"<span>Gemini <b>{_g['remaining']}/{_g['capacity']}</b> • Sarvam <b>{_s['healthy']}/{_s['total_keys']}</b> • ElevenLabs <b>{_el['healthy']}/{_el['total_keys']}</b> • Edge <b>∞</b></span>"
        f"</div>",
        unsafe_allow_html=True,
    )
    with st.expander(
        f"📊 Live Voice & HF Quota Dashboard • Gemini `{_g['remaining']}/{_g['capacity']}` • Sarvam `{_s['healthy']}/{_s['total_keys']}` • Edge `∞`",
        expanded=False,
    ):
        _qc1, _qc2, _qc3, _qc4 = st.columns(4)
        with _qc1:
            st.markdown("**✨ Gemini (Daily)**")
            st.progress(_g_pct / 100.0, text=f"{_g['remaining']}/{_g['capacity']} req • {_g['reset_str']}")
            for _ch in _g["chips"] or [{"label": "No keys", "status": "-", "tone": "warn"}]:
                _ico = "🟢" if _ch["tone"] == "ok" else ("🟡" if _ch["tone"] == "warn" else "🔴")
                st.caption(f"{_ico} `{_ch['label']}`: {_ch['status']}")
        with _qc2:
            st.markdown("**🇮🇳 Sarvam v3**")
            st.progress(1.0 if _s["healthy"] else 0.0, text=f"{_s['healthy']}/{_s['total_keys']} OK • {_s['chars_month']:,} chars")
            for _ch in _s["chips"] or [{"label": "No keys", "status": "-", "tone": "warn"}]:
                _ico = "🟢" if _ch["tone"] == "ok" else ("🟡" if _ch["tone"] == "warn" else "🔴")
                st.caption(f"{_ico} `{_ch['label']}`: {_ch['status']}")
        with _qc3:
            st.markdown("**🎙 ElevenLabs (Mo)**")
            if _el["capacity"] > 0:
                st.progress(_el_pct / 100.0, text=f"{_el['remaining']:,}/{_el['capacity']:,} • {_el['reset_str']}")
            else:
                st.caption(f"`{_el['healthy']}/{_el['total_keys']}` keys configured")
            for _ch in _el["chips"] or [{"label": "No keys", "status": "-", "tone": "warn"}]:
                _ico = "🟢" if _ch["tone"] == "ok" else ("🟡" if _ch["tone"] == "warn" else "🔴")
                st.caption(f"{_ico} `{_ch['label']}`: {_ch['status']}")
        with _qc4:
            st.markdown("**🤗 HF ZeroGPU (I2V)**")
            try:
                from backend.hf_i2v import get_live_hf_status as _get_hf_s
                _hfs = _get_hf_s(force_live=False)
                _hp = min(1.0, max(0.0, 1.0 - (_hfs["gpu_seconds_used"] / max(1.0, _hfs["est_daily_sec"]))))
                st.progress(0.0 if _hfs["is_exhausted"] else _hp, text=f"{_hfs['est_left_sec']:.0f}s/{_hfs['est_daily_sec']:.0f}s left")
                st.caption(f"Auth: `{_hfs['auth_mode']}` • Today: `{_hfs['clips_ok_today']}` clips")
            except Exception:
                st.caption("Open `🎞 AI Clips` tab for live HF status")
        if st.button("🔄 Refresh Live Quotas", key="btn_refresh_tts_quota", use_container_width=True):
            st.session_state["force_quota_refresh"] = True
            st.rerun()

    # ── BUILD / REFRESH PROJECT PLAN ─────────────────────────────────────────
    clean_topic = topic.replace("\r\n", "\n").strip() or "Modern Data Pipeline"
    cur_proj = st.session_state.get("project")
    cur_topic_norm = str(cur_proj.get("topic", "")).replace("\r\n", "\n").strip() if cur_proj else ""
    topic_changed = bool(cur_proj) and (cur_topic_norm != clean_topic)
    if topic_changed and not any(t_prompt == clean_topic for _, t_prompt in TEMPLATES):
        st.session_state["active_tpl"] = ""
    force_replan = st.session_state.pop("force_replan", False)

    if gen_local or gen_ai or force_replan or "project" not in st.session_state:
        is_first_open = ("project" not in st.session_state) and not (gen_local or gen_ai or force_replan)
        st.session_state.pop("last_export", None)
        st.session_state["stage_view_mode"] = "📱 Live Stage Scrub"
        prev_engines = []
        if gen_ai and cur_proj:
            prev_engines = [b.get("engine", "") for b in cur_proj.get("beats", []) if b.get("engine")]
            if cur_topic_norm == clean_topic:
                st.session_state["bp_variant"] = int(st.session_state.get("bp_variant", 0)) + 1
            else:
                st.session_state["bp_variant"] = 0
        else:
            st.session_state["bp_variant"] = 0
        _variant = int(st.session_state.get("bp_variant", 0))
        want_ai = False if (gen_local or is_first_open) else True
        _spin_lbl = f"✨ AI Director building fresh Take #{_variant + 1}..." if (want_ai and _variant > 0) else ("✨ AI Director building custom blueprint..." if want_ai else "Loading studio...")
        with st.spinner(_spin_lbl):
            st.session_state["project"] = create_project_plan(
                topic=clean_topic,
                prewritten_script=prewritten.strip(),
                duration_mode=dur_mode,
                manual_duration=manual_dur,
                voice=voice,
                speed=speed,
                karaoke_style=k_style,
                palette=None if chosen_pal.startswith("Auto") else chosen_pal,
                palette_mode=pal_mode,
                use_ai=want_ai,
                avoid_engines=prev_engines,
                fresh_variant=_variant,
            )

    proj = st.session_state["project"]
    _src = str(proj.get("source", "local_director"))
    _qa = proj.get("blueprint_qa") or {}
    _qa_score = _qa.get("score")
    _qa_badge = f" • QA `{_qa_score}/100`" if _qa_score is not None else ""
    _uniq_badge = f" • `{_qa.get('unique_engines', '')}` unique" if _qa.get("unique_engines") else ""
    if _src.startswith("llm:"):
        st.caption(f"🟢 AI Blueprint (`{_src}`){_qa_badge}{_uniq_badge} • **`{proj.get('title', '')}`** • ID: `{proj.get('id', '')[-6:]}`")
    elif _src == "prewritten_lock":
        st.caption(f"🟢 **Pre-written Script Lock (`0 LLM calls`)**{_qa_badge}{_uniq_badge} • **`{proj.get('title', '')}`** • Exact `[engine:]` tags locked!")
    else:
        _errs = proj.get("llm_errors") or []
        _err_hint = f" (AI note: `{', '.join(_errs[:2])}`)" if _errs else ""
        st.warning(f"🟡 Offline Semantic Director (`{_src}`){_qa_badge}{_uniq_badge}{_err_hint} — live AI blueprint साठी **`✨ AI Blueprint`** वर क्लिक करा!")
    if _qa.get("role_arc"):
        st.caption(f"🧭 **Arc:** `{_qa['role_arc']}` • Schema: `{_qa.get('schema_ready', '')}` • Highlight sync: `{_qa.get('highlight_sync', '')}`")
    if proj.get("critic_notes"):
        with st.expander(f"🧠 AI Critic auto-fixed {len(proj['critic_notes'])} beat(s)", expanded=False):
            for _cn in proj["critic_notes"]:
                st.caption(f"• {_cn}")

    prev_spd = float(proj.get("speed", 1.0))
    proj["karaoke_style"] = k_style
    proj["karaoke_lead_mode"] = str(st.session_state.get("karaoke_lead_mode", "whisper"))
    proj["karaoke_offset"] = float(st.session_state.get("karaoke_offset", 0.12))
    for _bb in proj.get("beats", []):
        _bb["karaoke_lead_mode"] = proj["karaoke_lead_mode"]
        _bb["karaoke_offset"] = proj["karaoke_offset"]
        _bb["voice_speed"] = float(speed)
    proj["sfx_mode"] = sfx_mode
    proj["backdrop_style"] = backdrop_style
    if chosen_pal and not chosen_pal.startswith("Auto"):
        proj["palette"] = chosen_pal
    elif pal_choices and proj.get("palette") not in pal_choices:
        proj["palette"] = pal_choices[0]
    proj["palette_mode"] = pal_mode
    proj["voice"] = voice
    proj["speed"] = float(speed)
    proj["duration_mode"] = dur_mode
    proj["manual_target_sec"] = int(manual_dur) if dur_mode == "manual" else 0
    if abs(prev_spd - float(speed)) > 1e-4 and proj.get("beats"):
        _cur = 0.0
        for _b in proj["beats"]:
            _wcb = len([w for w in (_b.get("spoken_text") or "").split() if w.strip()])
            _bd = round(max(3.0, _wcb / (2.55 * float(speed)) + 0.55), 2) if _wcb >= 4 else float(_b.get("duration", 4.0))
            _b["duration"] = _bd
            _b["start"] = round(_cur, 2)
            _b["end"] = round(_cur + _bd, 2)
            _cur += _bd
        proj["target_duration"] = round(_cur, 2)

    # ── SECTION 2: SIDE-BY-SIDE LIVE 9:16 PREVIEW + FAST EXPORT MONITOR ──────
    pv_col, ex_col = st.columns([1.05, 1.45], gap="medium")
    with pv_col:
        with st.container(border=True):
            st.markdown(
                f'<div class="clay-sec-mark clay-sec-cobalt"></div>'
                f'<div class="panel-head"><span class="panel-title">Live 9:16 Stage</span>'
                f'<span class="panel-badge-lav">{proj.get("palette")}</span></div>',
                unsafe_allow_html=True,
            )
            last_exp = st.session_state.get("last_export") or {}
            if last_exp.get("project_id") != proj["id"]:
                last_exp = {}
            mp4_preview = Path(last_exp["mp4"]) if last_exp.get("mp4") else None
            has_mp4 = bool(mp4_preview and mp4_preview.exists())
            view_mode = "Live Stage Scrub"
            if has_mp4:
                view_mode = st.radio(
                    "Stage Mode",
                    ["🎬 Rendered MP4", "📱 Live Stage Scrub"],
                    horizontal=True,
                    label_visibility="collapsed",
                    key="stage_view_mode",
                )
            if has_mp4 and view_mode == "🎬 Rendered MP4":
                st.video(str(mp4_preview))
                st.caption(f"✓ Playing rendered video: `{mp4_preview.name}` ({last_exp.get('res', 'MP4')})")
            else:
                total_dur = float(proj.get("target_duration", 24.0))
                _init_t = float(st.session_state.pop("stage_jump_t", min(1.0, total_dur)))
                _init_t = max(0.0, min(max(total_dur, 1.0), _init_t))
                t_val = st.slider(
                    "Scrub Frame",
                    0.0,
                    max(total_dur, 1.0),
                    _init_t,
                    0.2,
                    label_visibility="collapsed",
                    key=f"scrub_{proj['id']}_{int(round(_init_t * 10))}",
                )
                components.html(build_stage_html(proj, t_val), height=470)
                frame_no = int(round(t_val * 30))
                st.markdown(
                    f'<div class="scrubber-bar">'
                    f'<span class="play-dot">▶</span>'
                    f'<span>{fmt_mmss(t_val)} / {fmt_mmss(total_dur)}</span>'
                    f'<span class="seek-code">seekToFrame({frame_no})</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

    with ex_col:
        with st.container(border=True):
            st.markdown(
                '<div class="clay-sec-mark clay-sec-emerald"></div>'
                '<div class="panel-head"><span class="panel-title">2. Export & Render Monitor</span>'
                '<span class="panel-badge">2-Pass Low-RAM • 17× Fast</span></div>',
                unsafe_allow_html=True,
            )
            _wc_tot = len((proj.get("full_script") or "").split())
            _n_beats = len(proj.get("beats", []))
            _est_sec = round(max(4.0, _wc_tot / (2.55 * float(speed)) + _n_beats * 0.55), 1)
            if dur_mode == "manual":
                _rec_words = int(round(manual_dur * 2.55 * float(speed)))
                st.caption(f"⏱ Manual target: **`{manual_dur}s`** (ideal `~{_rec_words}` words) • Script: **`{_wc_tot}`** words (`~{_est_sec}s` @ `{speed}×`)")
            else:
                st.caption(f"✨ AI Natural: **`~{_est_sec}s`** • **`{_n_beats}` scenes** • **`{_wc_tot}` words** @ `{speed}×` (zero cutoffs!)")

            x1, x2 = st.columns(2)
            with x1:
                res_keys = list(EXPORT_RESOLUTIONS.keys())
                default_res = DEFAULT_RESOLUTION if is_local else "480p"
                res_key = st.selectbox(
                    "Export Resolution",
                    res_keys,
                    index=res_keys.index(default_res),
                    format_func=lambda k: EXPORT_RESOLUTIONS[k]["label"],
                )
            with x2:
                # Default to 30 FPS (17x faster on AI Clips & matches native 30 FPS source!)
                _def_fps = 30 if (is_local and 30 in EXPORT_FPS_OPTIONS) else (DEFAULT_FPS if is_local else EXPORT_FPS_OPTIONS[0])
                default_fps_idx = EXPORT_FPS_OPTIONS.index(_def_fps) if _def_fps in EXPORT_FPS_OPTIONS else 0
                fps = st.selectbox("Export FPS", EXPORT_FPS_OPTIONS, index=default_fps_idx, format_func=lambda f: f"{f} FPS")

            if not is_local and (res_key in ("4k", "1440p") or fps == 60):
                st.caption("⚠️ Cloud free tier (1 GB RAM) मध्ये `4K / 1440p / 60 FPS` हळू किंवा crash होऊ शकतो — `480p / 10–15 FPS` वापरा.")

            st.caption("Auto-applied on AI Clips: **`Top-Right @MangeshDataAI`** • **Synced Yellow Karaoke** • **`0.75×` Ping-Pong** • **Gemini Star Crop** • **`0.22s` Dissolve**")

            rb1, rb2 = st.columns([1.4, 1.0])
            render_clicked = rb1.button(
                f"🎬 Render & Export MP4 ({res_key.upper()} • {fps} FPS)",
                use_container_width=True,
                type="primary",
            )
            tts_clicked = rb2.button("🔊 Generate Voiceover", use_container_width=True)

            if tts_clicked:
                with st.spinner(f"Generating consistent voiceover ({voice})..."):
                    try:
                        pdir = PROJECTS_DIR / proj["id"]
                        pdir.mkdir(parents=True, exist_ok=True)
                        proj["full_script"] = " ".join(
                            (b.get("spoken_text") or "").strip() for b in proj.get("beats", []) if (b.get("spoken_text") or "").strip()
                        )
                        out_mp3 = pdir / "audio.mp3"
                        out_mp3.unlink(missing_ok=True)
                        res = generate_expressive_beats_tts(proj, out_mp3, voice=voice, speed=speed)
                        sig_file = pdir / "audio_sig.txt"
                        sig_file.write_text(f"{voice}|{speed}|{proj.get('full_script', '').strip()}", encoding="utf-8")
                        st.session_state["project"] = proj
                        st.audio(out_mp3.read_bytes(), format="audio/mp3")
                        if res.get("gemini_fallback_reason"):
                            st.warning(
                                f"⚠️ Gemini TTS unavailable ({res['gemini_fallback_reason']}) — "
                                f"सर्व beats साठी एकच consistent voice **`{res['voice']}`** वापरला (`{res['duration']:.1f}s`)."
                            )
                        else:
                            st.success(f"✅ Voiceover Ready ({res.get('mode', 'sync')}): `{res['voice']}` ({res['duration']:.1f}s)")
                    except Exception as e:
                        st.error(f"TTS error: {e}")

            if render_clicked:
                if shutil.which("ffmpeg") is None:
                    st.error("FFmpeg not found on this server. Streamlit Cloud is installing `packages.txt` — please reboot the app from Manage app → Reboot app.")
                else:
                    import time as _rt
                    mon_status = st.status("🎬 Starting Render Monitor...", expanded=True)
                    mon_bar = mon_status.progress(0.03, text="Preparing project & directories...")
                    mon_meta = mon_status.empty()
                    _start_ts = _rt.time()

                    def _on_progress(pct: float, msg: str) -> None:
                        mon_bar.progress(min(1.0, max(0.0, pct)), text=msg)
                        mon_meta.caption(f"⏱ Total Elapsed: `{int(_rt.time() - _start_ts)}s` • Res: `{res_key.upper()}` @ `{fps} FPS` • Bed: `{proj.get('bg_music', 'tech_lofi_bed.mp3')}`")

                    try:
                        from backend.config import OUTPUTS_DIR
                        from backend.renderer import render_project_mp4

                        pdir = PROJECTS_DIR / proj["id"]
                        pdir.mkdir(parents=True, exist_ok=True)
                        audio_mp3 = pdir / "audio.mp3"
                        sig_file = pdir / "audio_sig.txt"
                        cur_sig = f"{voice}|{speed}|{proj.get('full_script', '').strip()}"
                        stale_audio = (not sig_file.exists()) or (sig_file.read_text(encoding="utf-8", errors="ignore") != cur_sig)
                        if (not audio_mp3.exists() or stale_audio) and proj.get("full_script"):
                            _on_progress(0.08, f"🔊 Generating expressive per-beat voiceover ({voice})...")
                            tts_res = generate_expressive_beats_tts(proj, audio_mp3, voice=voice, speed=speed)
                            sig_file.write_text(cur_sig, encoding="utf-8")
                            _on_progress(0.20, f"✓ Exact 0.000s sync locked across {len(proj.get('beats', []))} scenes ({tts_res['duration']:.1f}s)")
                        else:
                            _on_progress(0.20, "✓ Reusing synced expressive voiceover & beat timings...")
                        save_json(pdir / "project.json", proj)

                        mp4 = render_project_mp4(proj, fps=fps, resolution=res_key, progress_cb=_on_progress)
                        st.session_state["last_export"] = {
                            "project_id": proj["id"],
                            "mp4": str(mp4),
                            "cover": str(OUTPUTS_DIR / f"{proj['id']}_cover.png"),
                            "srt": str(OUTPUTS_DIR / f"{proj['id']}.srt"),
                            "meta": str(OUTPUTS_DIR / f"{proj['id']}_meta.json"),
                            "res": res_key.upper(),
                        }
                        st.session_state["stage_view_mode"] = "🎬 Rendered MP4"
                        mon_status.update(label=f"✅ Ready: {mp4.name} ({int(_rt.time() - _start_ts)}s)", state="complete", expanded=False)
                        st.success(f"✓ Ready: {mp4.name}")
                    except Exception as e:
                        mon_status.update(label=f"✕ Render failed: {e}", state="error", expanded=True)
                        st.error(f"Render error: {e}")

            if "last_export" in st.session_state and st.session_state["last_export"].get("project_id") == proj["id"]:
                exp = st.session_state["last_export"]
                mp4_p = Path(exp["mp4"])
                if mp4_p.exists():
                    import inspect as _insp
                    _dl_extra = {"on_click": "ignore"} if "on_click" in _insp.signature(st.download_button).parameters else {}
                    _dl_mb = mp4_p.stat().st_size / (1024 * 1024)
                    with open(mp4_p, "rb") as _mp4_fh:
                        st.download_button(
                            f"⬇ Download MP4 ({exp['res']} • {_dl_mb:.1f} MB)",
                            data=_mp4_fh,
                            file_name=mp4_p.name,
                            mime="video/mp4",
                            key=f"dl_mp4_{proj['id']}_{mp4_p.name}",
                            use_container_width=True,
                            **_dl_extra,
                        )
                    st.caption(f"📁 Saved on disk: `{mp4_p}` (if browser blocks large download, open directly from `outputs/`)")
                    if is_local and os.name == "nt":
                        if st.button("📂 Show in File Explorer", key=f"open_exp_{proj['id']}", use_container_width=True):
                            import subprocess as _sp
                            _sp.Popen(["explorer", "/select,", str(mp4_p)])
                    d1, d2, d3 = st.columns(3)
                    cov_p, srt_p, meta_p = Path(exp["cover"]), Path(exp["srt"]), Path(exp["meta"])
                    if cov_p.exists():
                        with open(cov_p, "rb") as _fh:
                            d1.download_button("🖼 Cover", data=_fh, file_name=cov_p.name, mime="image/png", key=f"dl_cov_{proj['id']}", use_container_width=True, **_dl_extra)
                    if srt_p.exists():
                        with open(srt_p, "rb") as _fh:
                            d2.download_button("💬 SRT", data=_fh, file_name=srt_p.name, mime="text/plain", key=f"dl_srt_{proj['id']}", use_container_width=True, **_dl_extra)
                    if meta_p.exists():
                        with open(meta_p, "rb") as _fh:
                            d3.download_button("📋 Meta", data=_fh, file_name=meta_p.name, mime="application/json", key=f"dl_meta_{proj['id']}", use_container_width=True, **_dl_extra)

# ── TAB 2: FULL-WIDTH HORIZONTAL AI CLIPS WORKSPACE ──────────────────────────
with tab_ai_clips:
    from backend.ui_ai_clips_tab import render_ai_clips_tab
    render_ai_clips_tab()

# ── TAB 3: PERMANENT REUSABLE CLIP VAULT ─────────────────────────────────────
with tab_vault:
    from backend.ui_clip_vault_tab import render_clip_vault_tab
    render_clip_vault_tab()

# ── TAB 3: FULL-WIDTH AI DIRECTOR CHAT ───────────────────────────────────────
with tab_chat:
    with st.container(border=True):
        ch1, ch2 = st.columns([4.0, 1.0])
        ch1.markdown('<div class="clay-sec-mark clay-sec-cyan"></div><span class="panel-title">💬 AI Director (Full-Width Live Edit)</span>', unsafe_allow_html=True)
        if ch2.button("↩ Undo Edit", use_container_width=True, disabled=not bool(st.session_state["undo_stack"])):
            prev_proj = st.session_state["undo_stack"].pop()
            st.session_state["project"] = prev_proj
            if prev_proj.get("karaoke_style"):
                st.session_state["karaoke_style"] = prev_proj["karaoke_style"]
            st.session_state.pop("last_export", None)
            st.session_state["chat_history"].append({"role": "assistant", "content": "↩ आधीच्या storyboard version वर परत आलो."})
            st.rerun()

        chat_box = st.container(height=360)
        with chat_box:
            for m in st.session_state["chat_history"]:
                with st.chat_message(m["role"]):
                    st.markdown(m["content"])

        st.caption("✨ AI Suggestions (1-click apply):")
        sugs = st.session_state.get("chat_suggestions", [])[:4]
        pending_msg = None
        if sugs:
            scols = st.columns(len(sugs))
            for idx, s_txt in enumerate(sugs):
                if scols[idx].button(f"✨ {s_txt}", key=f"aisug_{idx}_{hash(s_txt) % 99999}", use_container_width=True):
                    pending_msg = s_txt

        with st.form("director_chat_form", clear_on_submit=True):
            fc1, fc2 = st.columns([4.5, 1.0])
            typed_msg = fc1.text_input("Message", placeholder="विचारा किंवा बदल सांगा (उदा. 'Beat 1 hook crisp kara')...", label_visibility="collapsed")
            sent = fc2.form_submit_button("Send", use_container_width=True)
            if sent and typed_msg.strip():
                pending_msg = typed_msg.strip()

        if pending_msg:
            st.session_state["chat_history"].append({"role": "user", "content": pending_msg})
            with st.spinner("AI Director thinking..."):
                res = run_director_chat(
                    st.session_state["project"],
                    pending_msg,
                    st.session_state["chat_history"][:-1],
                )
            reply_txt = res["reply"]
            if res.get("action") == "update" and res.get("project"):
                st.session_state["undo_stack"].append(json.loads(json.dumps(st.session_state["project"])))
                updated_p = res["project"]
                st.session_state["project"] = updated_p
                if updated_p.get("karaoke_style"):
                    st.session_state["karaoke_style"] = updated_p["karaoke_style"]
                st.session_state.pop("last_export", None)
                if res.get("audio_invalidated"):
                    (PROJECTS_DIR / updated_p["id"] / "audio.mp3").unlink(missing_ok=True)
                    reply_txt += f"\n\n*(Updated via `{res['provider']}` • Audio will refresh on next Render)*"
                else:
                    reply_txt += f"\n\n*(Updated via `{res['provider']}`)*"
            st.session_state["chat_history"].append({"role": "assistant", "content": reply_txt})
            if res.get("suggestions"):
                st.session_state["chat_suggestions"] = res["suggestions"][:4]
            st.rerun()

# ── TAB 4: FULL-WIDTH HORIZONTAL CLAY ASSET LIBRARY & TEMPLATES ──────────────
with tab_assets:
    with st.container(border=True):
        ac_h1, ac_h2 = st.columns([2.2, 1.5])
        with ac_h1:
            st.markdown(
                f'<div class="clay-sec-mark clay-sec-slate"></div>'
                f'<div class="panel-head"><span class="panel-title">Clay Asset Library</span>'
                f'<span class="panel-badge">{len(logos):,} live SVGs</span></div>',
                unsafe_allow_html=True,
            )
        with ac_h2:
            asset_q = st.text_input(
                "Search icons",
                placeholder="🔍 Search DE icons (snowflake, kafka, python, aws...)",
                label_visibility="collapsed",
            )
        components.html(build_asset_grid_html(logos, asset_q), height=250, scrolling=True)

        st.markdown('<div class="sub-label">Progressive Templates (1-Click Full-Width Row)</div>', unsafe_allow_html=True)
        tpl_cols = st.columns(max(1, len(TEMPLATES)))
        for idx, (tpl_label, tpl_topic) in enumerate(TEMPLATES):
            is_active = st.session_state["active_tpl"] == tpl_label
            if tpl_cols[idx].button(
                f"▸ {tpl_label}" if is_active else tpl_label,
                key=f"tpl_{tpl_label}",
                use_container_width=True,
                type="primary" if is_active else "secondary",
            ):
                st.session_state["active_tpl"] = tpl_label
                st.session_state["topic_input"] = tpl_topic
                st.session_state["force_replan"] = True
                st.rerun()

        with st.expander("🌐 Animated Portal Walkthrough", expanded=False):
            pwc1, pwc2, pwc3 = st.columns([1.4, 1.2, 1.2])
            pw_url = pwc1.text_input("Public URL", value="https://gemini.google/about/", key="pw_url")
            pw_callout = pwc2.text_input("Highlight Callout", value="↑ Yahan click karo!", key="pw_callout")
            pw_upload = pwc3.file_uploader("Or upload screenshot", type=["png", "jpg", "jpeg"], label_visibility="collapsed")
            if st.button("✨ Add Walkthrough Beat", use_container_width=True, key="pw_add"):
                from backend.config import CAPTURES_DIR
                img_file = None
                img_label = pw_url.replace("https://", "").replace("http://", "")[:34]
                if pw_upload is not None:
                    CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
                    dest = CAPTURES_DIR / pw_upload.name
                    dest.write_bytes(pw_upload.read())
                    img_file = dest.name
                elif pw_url.startswith("http"):
                    try:
                        with st.spinner("Capturing full-page screenshot..."):
                            from backend.renderer import capture_public_portal
                            cap = capture_public_portal(pw_url, full_page=True)
                            img_file = cap["file"]
                            img_label = cap.get("final_url", pw_url).replace("https://", "")[:34]
                    except Exception as e:
                        st.error(f"Capture error: {e}")
                if img_file and "project" in st.session_state:
                    b64 = base64.b64encode((CAPTURES_DIR / img_file).read_bytes()).decode("ascii")
                    ext = "jpeg" if img_file.lower().endswith(("jpg", "jpeg")) else "png"
                    proj_ref = st.session_state["project"]
                    if proj_ref.get("beats"):
                        idx = min(1, len(proj_ref["beats"]) - 1)
                        proj_ref["beats"][idx]["engine"] = "portal_walkthrough"
                        proj_ref["beats"][idx]["label"] = "02. Live Portal Walkthrough"
                        proj_ref["beats"][idx]["data"] = {
                            "url_label": img_label,
                            "image_file": img_file,
                            "image_data_url": f"data:image/{ext};base64,{b64}",
                            "scroll_pan": True,
                            "zoom": True,
                            "steps": [
                                {"x": 18, "y": 24, "w": 64, "h": 11, "callout": "1. Official portal kholo!", "scroll": 0},
                                {"x": 20, "y": 54, "w": 60, "h": 12, "callout": pw_callout, "scroll": 26},
                            ],
                        }
                        st.success("✓ Walkthrough beat added!")
                        st.rerun()

# --- Bottom Multi-Track Beat Timeline & Per-Beat Antigravity 3D Builder ---
from backend.antigravity_queue import enqueue_beat, get_beat_status, load_queue, pending_count
from backend.craft_materials import CRAFT_MATERIALS, DEFAULT_CRAFT_MATERIAL
from backend.blender_bridge import find_blender_exe

_beats = proj.get("beats", [])
_done_cnt = sum(1 for _b in _beats if _b.get("approved"))
_queued_cnt = pending_count()
_blender_ok = bool(find_blender_exe())

with st.container(border=True):
    st.markdown(
        f'<div class="clay-sec-mark clay-sec-plum"></div>'
        f'<div class="panel-head">'
        f'<span class="panel-title">🎬 Multi-Track Beat Timeline — {html.escape(proj.get("title", ""))}</span>'
        f'<span class="panel-badge">'
        f'{proj.get("source", "local_director")} • {len(_beats)} beats • '
        f'{_done_cnt}/{len(_beats)} Done ✓'
        f'{f" • {_queued_cnt} Queued 🚀" if _queued_cnt else ""}'
        f'{" • Blender 5.3 ✓" if _blender_ok else ""}'
        f'</span>'
        f'</div>',
        unsafe_allow_html=True,
    )
    _has_done_ag = any(it.get("project_id") == proj["id"] and it.get("status") == "done" and it.get("output_mp4") for it in load_queue())
    if _queued_cnt or _has_done_ag:
        _qc1, _qc2 = st.columns([3.2, 1.0])
        if _queued_cnt:
            _qc1.info(
                f"🚀 **{_queued_cnt} beat(s) Antigravity Queue मध्ये आहेत** (`data/antigravity_queue.json`). "
                "Antigravity chat मध्ये फक्त **`queue build kar`** म्हणा — fresh Blender 5.3 `.mp4` तयार झाल्यावर **`🔄 Sync 3D Clips`** दाबा!"
            )
        else:
            _qc1.success("✅ Antigravity 3D Clip तयार आहे! Beat उघडून **`st.video` preview** पाहण्यासाठी **`🔄 Sync 3D Clips`** दाबा.")
        if _qc2.button("🔄 Sync 3D Clips", key=f"sync_ag_{proj['id']}", use_container_width=True):
            _pj = PROJECTS_DIR / proj["id"] / "project.json"
            if _pj.exists():
                _disk = json.loads(_pj.read_text(encoding="utf-8"))
                st.session_state["project"] = _disk
                st.rerun()
    track_colors = [
        "linear-gradient(145deg,#FF8E72,#E25735)",
        "linear-gradient(145deg,#7A67EC,#5341C4)",
        "linear-gradient(145deg,#2ECFA1,#1B9E78)",
        "linear-gradient(145deg,#4AA3F0,#2B79C2)",
        "linear-gradient(145deg,#F2B84B,#C98A20)",
    ]
    chips_html = []
    for idx, b in enumerate(_beats):
        dur = max(1.0, float(b.get("end", 4)) - float(b.get("start", 0)))
        bg = track_colors[idx % len(track_colors)]
        bid = b.get("id", f"b{idx+1}")
        q_st = get_beat_status(proj["id"], bid)
        tag_ico = "✓ " if b.get("approved") else ("🚀 " if q_st == "queued" else ("▶ " if (b.get("data") or {}).get("video_uri") else ""))
        chips_html.append(
            f'<div class="tl-chip" style="flex:{dur:.1f};background:{bg};">'
            f'<div class="tl-top">{tag_ico}{html.escape(b.get("label", f"Beat {idx+1}"))}</div>'
            f'<div class="tl-sub">{html.escape(b.get("engine", ""))} • {b.get("start", 0)}s–{b.get("end", 0)}s</div>'
            f'</div>'
        )
    st.markdown(f'<div class="timeline-wrap">{"".join(chips_html)}</div>', unsafe_allow_html=True)

    _mat_keys = list(CRAFT_MATERIALS.keys())
    for i, b in enumerate(_beats):
        bid = b.get("id", f"b{i+1}")
        q_st = get_beat_status(proj["id"], bid)
        _has_mp4 = bool((b.get("data") or {}).get("video_uri"))
        _status_lbl = "✓ DONE" if b.get("approved") else ("● QUEUED" if q_st == "queued" else ("▶ .MP4" if _has_mp4 else "DRAFT"))
        with st.expander(f"{b['label']} — `{b['engine']}` ({b['start']}s–{b['end']}s) • {_status_lbl}", expanded=(st.session_state.get("inline_preview_beat") == bid)):
            if b.get("engine_reason"):
                st.caption(f"🎯 **Visual (`{b.get('role', 'beat')}`):** {b['engine_reason']}")
            ec1, ec2, ec3 = st.columns([1.65, 1.05, 0.72])
            b["spoken_text"] = ec1.text_input("🎤 Narration / Karaoke Line", value=b.get("spoken_text", ""), key=f"spk_{proj['id']}_{i}")
            eng_idx = ALL_ENGINES.index(b["engine"]) if b.get("engine") in ALL_ENGINES else 0
            b["engine"] = ec2.selectbox(f"Engine ({len(ALL_ENGINES):,})", ALL_ENGINES, index=eng_idx, key=f"eng_{proj['id']}_{i}")
            ec3.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
            if ec3.button("👁 Preview Beat", key=f"prv_{proj['id']}_{i}", use_container_width=True):
                _bstart = float(b.get("start", 0.0))
                _bend = float(b.get("end", _bstart + 4.0))
                _mid_t = round(_bstart + max(0.4, (_bend - _bstart) * 0.65), 1)
                save_json(PROJECTS_DIR / proj["id"] / "project.json", proj)
                st.session_state["stage_view_mode"] = "📱 Live Stage Scrub"
                st.session_state["stage_jump_t"] = _mid_t
                st.session_state["inline_preview_beat"] = bid
                st.rerun()

            if st.session_state.get("inline_preview_beat") == bid:
                _pstart = float(b.get("start", 0.0))
                _pend = float(b.get("end", _pstart + 4.0))
                _pcol1, _pcol2 = st.columns([1.0, 1.6])
                with _pcol1:
                    _pct = st.slider("Beat Scrub (%)", 0, 100, 65, 5, key=f"bpscrub_{proj['id']}_{i}")
                    _pt = round(_pstart + (_pend - _pstart) * (_pct / 100.0), 2)
                    components.html(build_stage_html(proj, _pt), height=440)
                with _pcol2:
                    st.markdown(f"**👁 Live Engine Preview: `{b['engine']}`**")
                    st.caption(f"Time: `{_pt}s` (`{_pstart}s–{_pend}s`) • Narration: *{b.get('spoken_text', '')}*")
                    st.info("वरच्या `Engine (2,243)` dropdown मधून कोणताही engine बदलला की हा preview **लगेच live update** होतो! आवडल्यावर **`✓ Mark Done`** दाबा आणि मग **`🎬 Render & Export MP4`**.")
                    if st.button("✖ Close Preview", key=f"clsprv_{proj['id']}_{i}"):
                        st.session_state.pop("inline_preview_beat", None)
                        st.rerun()

            # --- Per-Beat SELF-CONTAINED Blender 5.3 Live 3D Clip Chat & Progress ---
            from backend.blender_beat_chat import render_beat_clip_live

            _chat_log = b.get("clip_chat") or []
            if _chat_log:
                for _cm in _chat_log[-4:]:
                    if _cm.get("role") == "user":
                        st.markdown(f"<div style='font-size:12.5px;color:#C7D2FE;padding:4px 10px;background:rgba(99,102,241,0.14);border-radius:10px;margin-bottom:4px;'>🧑‍💻 <b>You:</b> {html.escape(str(_cm.get('text','')))}</div>", unsafe_allow_html=True)
                    else:
                        st.markdown(f"<div style='font-size:12.5px;color:#7CF5D0;padding:4px 10px;background:rgba(92,230,188,0.10);border-radius:10px;margin-bottom:6px;'>🤖 {html.escape(str(_cm.get('text','')))}</div>", unsafe_allow_html=True)

            ac1, ac2, ac3, ac4 = st.columns([1.15, 2.15, 1.15, 0.85])
            cur_mat = (b.get("data") or {}).get("material", DEFAULT_CRAFT_MATERIAL)
            if cur_mat not in _mat_keys:
                cur_mat = DEFAULT_CRAFT_MATERIAL
            sel_mat = ac1.selectbox(
                "3D Craft Material",
                _mat_keys,
                index=_mat_keys.index(cur_mat),
                format_func=lambda k: f"{CRAFT_MATERIALS[k]['emoji']} {k}",
                key=f"mat_{proj['id']}_{i}",
            )
            ag_prompt = ac2.text_input(
                "💬 3D Clip Chat (e.g. 'toy_vinyl, 12 parcels, fast' or 'felt_wool, slow')",
                value=b.get("antigravity_prompt", ""),
                placeholder=f"Change material, parcels, speed, HD — stays right inside this UI!",
                key=f"agp_{proj['id']}_{i}",
            )
            b["antigravity_prompt"] = ag_prompt
            b.setdefault("data", {})["material"] = sel_mat
            if ac3.button("🎬 Generate / Update 3D", key=f"gen3d_{proj['id']}_{i}", use_container_width=True, disabled=not _blender_ok):
                _prog = st.progress(0, text="Starting Blender 5.3...")
                _stat = st.empty()
                _instr = f"{sel_mat} {ag_prompt}".strip()

                def _upd(pct: int, msg: str) -> None:
                    _prog.progress(max(0, min(100, pct)), text=f"{pct}% — {msg}")
                    _stat.caption(msg)

                _res = render_beat_clip_live(proj["id"], b, _instr, progress_cb=_upd)
                if _res.get("ok"):
                    save_json(PROJECTS_DIR / proj["id"] / "project.json", proj)
                    st.success(f"✅ Done! `{Path(_res['mp4']).name}` ({_res['size_kb']} KB) — " + " • ".join(_res["changes"]))
                    st.rerun()
                else:
                    st.error(_res.get("error", "Blender render failed."))
            _done_btn_lbl = "↩ Unlock" if b.get("approved") else "✓ Mark Done"
            if ac4.button(_done_btn_lbl, key=f"done_{proj['id']}_{i}", use_container_width=True):
                b["approved"] = not bool(b.get("approved"))
                save_json(PROJECTS_DIR / proj["id"] / "project.json", proj)
                st.rerun()

            _vid_uri = (b.get("data") or {}).get("video_uri", "")
            if _vid_uri and _vid_uri.startswith("file:///"):
                from urllib.parse import unquote
                _vp = unquote(_vid_uri.replace("file:///", ""))
                if Path(_vp).exists():
                    st.caption(f"▶ Live 3D Clip Preview: `{Path(_vp).name}` ({Path(_vp).stat().st_size // 1024} KB)")
                    st.video(_vp)

    proj["full_script"] = " ".join(b.get("spoken_text", "") for b in _beats)
    import inspect as _insp2
    _dl_extra2 = {"on_click": "ignore"} if "on_click" in _insp2.signature(st.download_button).parameters else {}
    st.download_button(
        "📋 Download project.json",
        data=json.dumps(proj, indent=2, ensure_ascii=False),
        file_name=f"{proj['id']}.json",
        mime="application/json",
        key=f"dl_json_{proj['id']}",
        **_dl_extra2,
    )
