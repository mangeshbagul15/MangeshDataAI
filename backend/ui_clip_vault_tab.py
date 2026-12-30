"""Full-width Jewel-Toned Dark Clay '📦 Clip Vault' tab for MangeshDataAI Studio."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from .clip_vault import (
    CATEGORIES,
    PLAY_MODES,
    delete_user_clip,
    list_user_clips,
    make_engine_id,
    save_user_clip,
    sync_user_clips_into_engine_registry,
)


def render_clip_vault_tab() -> None:
    """Render the permanent custom video clip vault tab."""
    sync_user_clips_into_engine_registry()
    clips = list_user_clips()

    # ── TOP UPLOAD & SAVE PANEL ─────────────────────────────────────────────
    with st.container(border=True):
        st.markdown(
            '<div class="clay-sec-mark clay-sec-indigo"></div>'
            '<div class="panel-head">'
            '<span class="panel-title">📦 Clip Vault — Save Any Video Clip as a Reusable Engine</span>'
            f'<span class="panel-badge">{len(clips)} Saved Clip(s)</span>'
            '</div>',
            unsafe_allow_html=True,
        )
        st.caption(
            "Gemini, Veo, Blender, Kling, Runway किंवा screen recording मधली कोणतीही clip इथे save करा. "
            "नंतर `⚙ Controls & Export` → `Pre-written Script` मध्ये `[engine: clip_user_<name>]` टाकून कोणत्याही व्हिडिओमध्ये वापरा!"
        )

        u1, u2 = st.columns([1.2, 1.4], gap="medium")
        with u1:
            up_file = st.file_uploader(
                "Upload Video Clip (.mp4 / .webm / .mov)",
                type=["mp4", "webm", "mov"],
                key="vault_upload_file",
            )
            eng_name = st.text_input(
                "Engine Name (short & memorable)",
                placeholder="e.g. snowflake_autopause_hook",
                key="vault_eng_name",
            )
            if eng_name.strip():
                st.caption(f"Ready Tag: **`[engine: {make_engine_id(eng_name)}]`**")

        with u2:
            c1, c2 = st.columns(2, gap="small")
            with c1:
                cat = st.selectbox("Category / Topic", options=CATEGORIES, key="vault_cat")
            with c2:
                pmode = st.selectbox(
                    "Play Mode",
                    options=list(PLAY_MODES.keys()),
                    format_func=lambda k: PLAY_MODES[k],
                    key="vault_play_mode",
                )
            def_line = st.text_area(
                "Optional Default Voice Line (template साठी)",
                height=78,
                placeholder="e.g. Yeh dekho kaise Auto-Suspend raat ka bill zero karta hai!",
                key="vault_def_line",
            )
            if st.button("💾 Save Clip to Vault", type="primary", use_container_width=True, key="vault_save_btn"):
                if not up_file:
                    st.warning("आधी एक `.mp4` / `.webm` / `.mov` clip upload करा!")
                elif not eng_name.strip():
                    st.warning("कृपया clip साठी एक छोटा Engine Name टाका!")
                else:
                    meta = save_user_clip(
                        raw_bytes=up_file.getvalue(),
                        orig_filename=up_file.name,
                        engine_name=eng_name.strip(),
                        category=cat,
                        default_line=def_line,
                        play_mode=pmode,
                    )
                    st.success(f"✅ Saved! आता तुम्ही **`[engine: {meta['engine_id']}]`** कोणत्याही व्हिडिओमध्ये वापरू शकता!")
                    st.rerun()

    # ── SEARCHABLE SAVED CLIPS GALLERY ──────────────────────────────────────
    with st.container(border=True):
        st.markdown(
            '<div class="clay-sec-mark clay-sec-slate"></div>'
            '<div class="panel-head">'
            '<span class="panel-title">🎞 Saved Reusable Clip Engines</span>'
            '<span class="panel-badge-lav">Copy Tag → Paste in Script</span>'
            '</div>',
            unsafe_allow_html=True,
        )
        f1, f2 = st.columns([2.2, 1.0], gap="small")
        with f1:
            q = st.text_input("Search Vault", placeholder="Search by name, engine ID, or voice line...", key="vault_search", label_visibility="collapsed")
        with f2:
            cat_filter = st.selectbox("Filter", options=["All Categories"] + CATEGORIES, key="vault_cat_filter", label_visibility="collapsed")

        ql = (q or "").strip().lower()
        filtered = [
            c for c in clips
            if (cat_filter == "All Categories" or c.get("category") == cat_filter)
            and (
                not ql
                or ql in c.get("engine_id", "").lower()
                or ql in c.get("display_name", "").lower()
                or ql in c.get("default_line", "").lower()
                or ql in c.get("category", "").lower()
            )
        ]

        if not filtered:
            st.info("अजून या filter मध्ये कोणतीही clip save केलेली नाही. वरून तुमची पहिली reusable clip upload करा!")
            return

        COLS = 3
        for r_start in range(0, len(filtered), COLS):
            row = filtered[r_start : r_start + COLS]
            cols = st.columns(COLS, gap="medium")
            for ci, item in enumerate(row):
                eid = item["engine_id"]
                with cols[ci]:
                    with st.container(border=True):
                        st.markdown(
                            f"<div style='display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:6px;'>"
                            f"<span style='font-weight:800;color:#FFD84D;font-size:13px;'>{item.get('display_name', eid)}</span>"
                            f"<span class='pill-lav' style='font-size:10px;padding:2px 8px;'>{item.get('category', 'General')}</span>"
                            f"</div>",
                            unsafe_allow_html=True,
                        )
                        vp = Path(item.get("abs_path", ""))
                        if vp.exists():
                            st.video(str(vp))
                        else:
                            st.warning("File missing on disk")
                        tag_snippet = f"[engine: {eid}]\n{item.get('default_line') or 'Your voice line here...'}"
                        st.code(tag_snippet, language="text")
                        st.caption(f"Mode: `{item.get('play_mode', 'pingpong')}` • `{item.get('size_kb', 0)} KB`")
                        if st.button("🗑 Delete", key=f"vault_del_{eid}", use_container_width=True):
                            delete_user_clip(eid)
                            st.rerun()
