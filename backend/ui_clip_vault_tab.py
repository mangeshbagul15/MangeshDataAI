"""Full-width Jewel-Toned Dark Clay '📦 Clip Vault' tab with:
1. ✨ Direct Prompt -> Free HF ZeroGPU 9:16 Clip Generator (Preview -> Refine/Change -> New Seed -> Save!)
2. Manual MP4/WebM/MOV Upload -> Reusable `[engine: clip_user_<name>]`
3. Cloudflare R2 (`nanopro-reels`) Permanent Sync (Desktop + Laptop + Cloud, Zero Duplicate, Zero Conflict)
"""
from __future__ import annotations

import random
from pathlib import Path

import streamlit as st

from .clip_vault import (
    CATEGORIES,
    PLAY_MODES,
    delete_user_clip,
    get_vault_storage_status,
    list_user_clips,
    make_engine_id,
    save_user_clip,
    sync_user_clips_into_engine_registry,
    sync_vault_with_r2,
    update_user_clip_play_mode,
)

_CLAY_STYLE_SUFFIX = (
    "glossy hand-sculpted 3D claymorphism diorama, soft studio global illumination, "
    "pure clean white studio background, smooth tactile motion, vertical 9:16, no text, no watermark"
)


def _render_prompt_to_clip_studio() -> None:
    """Interactive Prompt -> Preview -> Refine/New -> Save to Vault & R2 studio."""
    with st.container(border=True):
        st.markdown(
            '<div class="clay-sec-mark clay-sec-emerald"></div>'
            '<div class="panel-head">'
            '<span class="panel-title">✨ Prompt → Free AI Clip Studio (HF ZeroGPU • ₹0)</span>'
            '<span class="panel-badge">Preview → Refine → Save</span>'
            '</div>',
            unsafe_allow_html=True,
        )
        st.caption(
            "आधी Preview बघा — आवडलं तरच **`💾 Save to Vault & R2`** दाबा! "
            "आणि बदलायचं असल्यास खाली Refine prompt टाकून **`🔁 Regenerate with Changes`** किंवा **`🆕 New Seed`** दाबा."
        )

        pc1, pc2 = st.columns([1.8, 1.0], gap="medium")
        with pc1:
            base_prompt = st.text_area(
                "Describe your 2–3s 3D Clay Scene",
                height=96,
                placeholder="e.g. Translucent cyan clay bowl filled with swirling water and floating miniature film reel, camera, audio waveform icons...",
                key="vault_t2v_prompt",
            )
            add_clay = st.checkbox(
                "Auto-append Premium 3D Clay Studio Style (White clean background, no text)",
                value=True,
                key="vault_t2v_clay_preset",
            )
        with pc2:
            t2v_name = st.text_input(
                "Engine Name (save झाल्यावर)",
                placeholder="e.g. datalake_bowl",
                key="vault_t2v_name",
            )
            d1, d2 = st.columns(2, gap="small")
            with d1:
                t2v_dur = st.selectbox("Duration", [2.0, 2.5, 3.0], index=1, format_func=lambda s: f"{s:.1f}s", key="vault_t2v_dur")
            with d2:
                t2v_cat = st.selectbox("Category", options=CATEGORIES, index=2, key="vault_t2v_cat")
            if st.button("✨ Generate Free Preview", type="primary", use_container_width=True, key="vault_t2v_gen_btn"):
                if not base_prompt.strip():
                    st.warning("आधी एक छोटा scene prompt लिहा!")
                else:
                    full_p = f"{base_prompt.strip()}, {_CLAY_STYLE_SUFFIX}" if add_clay else base_prompt.strip()
                    st_box = st.empty()
                    try:
                        from .hf_i2v import generate_hf_text_to_video
                        res = generate_hf_text_to_video(
                            full_p,
                            duration=float(t2v_dur),
                            seed=random.randint(1, 2_000_000_000),
                            sharp_pop=True,
                            on_status=lambda m: st_box.info(m),
                        )
                        res["display_name"] = t2v_name.strip() or "ai_clay_clip"
                        res["category"] = t2v_cat
                        res["base_prompt"] = base_prompt.strip()
                        st.session_state["vault_t2v_draft"] = res
                        st_box.success(f"✓ Preview ready in {res['elapsed_s']}s via `{res['key_name']}`! खाली पहा आणि आवडलं तर Save करा.")
                        st.rerun()
                    except Exception as exc:
                        st_box.error(f"Generation failed: {exc}")

        # ── LIVE DRAFT PREVIEW → REFINE / NEW / SAVE / DISCARD ──────────────
        draft = st.session_state.get("vault_t2v_draft")
        if draft and Path(draft.get("abs_path", "")).exists():
            st.markdown("---")
            pv_l, pv_r = st.columns([0.95, 1.55], gap="medium")
            with pv_l:
                st.markdown("**👀 Draft Preview (अजून save केलेलं नाही)**")
                st.video(draft["abs_path"])
                st.caption(f"Seed: `{draft.get('seed')}` • `{draft.get('elapsed_s')}s` • via `{draft.get('key_name')}`")
            with pv_r:
                refine_txt = st.text_input(
                    "🛠 काय बदल हवा आहे? (Refine / Change Instruction)",
                    placeholder="e.g. make lighting warmer, add glowing ACID shield, slower smooth zoom...",
                    key="vault_t2v_refine",
                )
                save_name = st.text_input(
                    "Save as Engine Name",
                    value=draft.get("display_name") or (t2v_name.strip() or "ai_clay_clip"),
                    key="vault_t2v_save_name",
                )
                save_line = st.text_input(
                    "Optional Default Voice Line",
                    placeholder="e.g. Data Lake mein har format ka raw data sasta store hota hai!",
                    key="vault_t2v_save_line",
                )
                t2v_pmode = st.selectbox(
                    "Play Mode",
                    options=list(PLAY_MODES.keys()),
                    format_func=lambda k: PLAY_MODES[k],
                    key="vault_t2v_play_mode",
                )
                st.caption(f"Save केल्यावर Tag: **`[engine: {make_engine_id(save_name)}]`**")

                a1, a2, a3, a4 = st.columns(4, gap="small")
                with a1:
                    if st.button("🔁 Apply Changes", use_container_width=True, key="vault_t2v_apply_chg"):
                        new_p = draft.get("base_prompt", base_prompt.strip())
                        if refine_txt.strip():
                            new_p = f"{new_p}, {refine_txt.strip()}"
                        full_p = f"{new_p}, {_CLAY_STYLE_SUFFIX}" if add_clay else new_p
                        sb = st.empty()
                        try:
                            from .hf_i2v import generate_hf_text_to_video
                            res = generate_hf_text_to_video(
                                full_p,
                                duration=float(draft.get("duration", 2.5)),
                                seed=random.randint(1, 2_000_000_000),
                                sharp_pop=True,
                                on_status=lambda m: sb.info(m),
                            )
                            res["display_name"] = save_name.strip() or "ai_clay_clip"
                            res["category"] = draft.get("category", t2v_cat)
                            res["base_prompt"] = new_p
                            st.session_state["vault_t2v_draft"] = res
                            st.rerun()
                        except Exception as exc:
                            sb.error(f"Regen failed: {exc}")
                with a2:
                    if st.button("🆕 New Seed", use_container_width=True, key="vault_t2v_new_seed"):
                        full_p = draft.get("prompt") or base_prompt.strip()
                        sb = st.empty()
                        try:
                            from .hf_i2v import generate_hf_text_to_video
                            res = generate_hf_text_to_video(
                                full_p,
                                duration=float(draft.get("duration", 2.5)),
                                seed=random.randint(1, 2_000_000_000),
                                sharp_pop=True,
                                on_status=lambda m: sb.info(m),
                            )
                            res["display_name"] = save_name.strip() or "ai_clay_clip"
                            res["category"] = draft.get("category", t2v_cat)
                            res["base_prompt"] = draft.get("base_prompt", base_prompt.strip())
                            st.session_state["vault_t2v_draft"] = res
                            st.rerun()
                        except Exception as exc:
                            sb.error(f"New seed failed: {exc}")
                with a3:
                    if st.button("💾 Save to Vault", type="primary", use_container_width=True, key="vault_t2v_commit_save"):
                        dp = Path(draft["abs_path"])
                        meta = save_user_clip(
                            raw_bytes=dp.read_bytes(),
                            orig_filename=f"{make_engine_id(save_name)}.mp4",
                            engine_name=save_name.strip() or "ai_clay_clip",
                            category=draft.get("category", t2v_cat),
                            default_line=save_line,
                            play_mode=t2v_pmode,
                        )
                        try:
                            dp.unlink(missing_ok=True)
                        except Exception:
                            pass
                        st.session_state.pop("vault_t2v_draft", None)
                        st.success(f"✅ Saved to Vault & R2! Tag: **`[engine: {meta['engine_id']}]`**")
                        st.rerun()
                with a4:
                    if st.button("🗑 Discard", use_container_width=True, key="vault_t2v_discard"):
                        try:
                            Path(draft["abs_path"]).unlink(missing_ok=True)
                        except Exception:
                            pass
                        st.session_state.pop("vault_t2v_draft", None)
                        st.rerun()


def render_clip_vault_tab() -> None:
    """Render the permanent custom video clip vault tab with R2 auto-sync."""
    sync_user_clips_into_engine_registry()
    vstat = get_vault_storage_status()
    clips = list_user_clips()

    # ── STORAGE AUTO-ROUTING STATUS BAR ─────────────────────────────────────
    if vstat["r2_enabled"]:
        _r2_badge = f"<span class='pill-mint'>🟢 R2 Permanent Sync • {vstat['bucket']}</span>"
        _r2_note = "Desktop + Laptop + Cloud सगळीकडे clips auto-sync व zero-duplicate राहतात!"
    else:
        _r2_badge = "<span class='pill-dark'>🟡 Local Disk Only</span>"
        _r2_note = "Permanent Cloud sync साठी `.env` / Streamlit Secrets मध्ये Cloudflare R2 keys टाका."

    sb1, sb2 = st.columns([4.0, 1.0], gap="small")
    with sb1:
        st.markdown(
            f"<div style='padding:10px 16px;border-radius:14px;background:linear-gradient(145deg,#10302C,#0C2220);"
            f"border:1px solid rgba(52,211,153,0.38);display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;align-items:center;'>"
            f"<span style='font-size:12.5px;color:#DFFFE9;'><b>☁ Smart Auto-Routing:</b> {_r2_note}</span>"
            f"{_r2_badge}</div>",
            unsafe_allow_html=True,
        )
    with sb2:
        if st.button("🔄 Sync R2 Now", use_container_width=True, key="vault_sync_r2_btn", disabled=not vstat["r2_enabled"]):
            with st.spinner("Syncing Local ↔ Cloudflare R2..."):
                res = sync_vault_with_r2(download_missing=True, upload_missing=True)
            st.success(f"✓ Synced • ↓{res['downloaded']} ↑{res['uploaded']} • Total {res['total']}")
            st.rerun()

    # ── 1. PROMPT -> FREE AI CLIP STUDIO (PREVIEW -> REFINE -> SAVE!) ───────
    _render_prompt_to_clip_studio()

    # ── 2. MANUAL UPLOAD & SAVE PANEL ───────────────────────────────────────
    with st.container(border=True):
        st.markdown(
            '<div class="clay-sec-mark clay-sec-indigo"></div>'
            '<div class="panel-head">'
            '<span class="panel-title">📤 Upload Any Ready Clip (Gemini / Veo / Kling / Blender)</span>'
            f'<span class="panel-badge">{len(clips)} Saved Clip(s)</span>'
            '</div>',
            unsafe_allow_html=True,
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
            if st.button("💾 Upload & Save to Vault", use_container_width=True, key="vault_save_btn"):
                if not up_file:
                    st.warning("आधी एक `.mp4` / `.webm` / `.mov` clip upload करा!")
                elif not eng_name.strip():
                    st.warning("कृपया clip साठी एक छोटा Engine Name टाका!")
                else:
                    with st.spinner("Saving to Local + Cloudflare R2..."):
                        meta = save_user_clip(
                            raw_bytes=up_file.getvalue(),
                            orig_filename=up_file.name,
                            engine_name=eng_name.strip(),
                            category=cat,
                            default_line=def_line,
                            play_mode=pmode,
                        )
                    if meta.get("deduped"):
                        st.info(f"ℹ️ ही exact clip आधीपासून save आहे (0 duplicate!): **`[engine: {meta['engine_id']}]`**")
                    else:
                        sync_txt = "☁ R2 Synced!" if meta.get("r2_synced") else "Local saved"
                        st.success(f"✅ Saved ({sync_txt})! आता **`[engine: {meta['engine_id']}]`** कोणत्याही व्हिडिओमध्ये वापरा!")
                    st.rerun()

    # ── 3. SEARCHABLE SAVED CLIPS GALLERY ───────────────────────────────────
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
            st.info("अजून या filter मध्ये कोणतीही clip save केलेली नाही. वरून Prompt ने किंवा Upload करून तुमची पहिली reusable clip तयार करा!")
        else:
            COLS = 3
            for r_start in range(0, len(filtered), COLS):
                row = filtered[r_start : r_start + COLS]
                cols = st.columns(COLS, gap="medium")
                for ci, item in enumerate(row):
                    eid = item["engine_id"]
                    with cols[ci]:
                        with st.container(border=True):
                            sync_dot = "☁" if item.get("r2_synced") else "💾"
                            st.markdown(
                                f"<div style='display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:6px;'>"
                                f"<span style='font-weight:800;color:#FFD84D;font-size:13px;'>{sync_dot} {item.get('display_name', eid)}</span>"
                                f"<span class='pill-lav' style='font-size:10px;padding:2px 8px;'>{item.get('category', 'General')}</span>"
                                f"</div>",
                                unsafe_allow_html=True,
                            )
                            vp = Path(item.get("abs_path", ""))
                            if vp.exists():
                                st.video(str(vp))
                            else:
                                st.warning("Sync R2 click करून पुन्हा download करा!")
                            tag_snippet = f"[engine: {eid}]\n{item.get('default_line') or 'Your voice line here...'}"
                            st.code(tag_snippet, language="text")
                            pm_keys = list(PLAY_MODES.keys())
                            cur_pm = item.get("play_mode", "smart")
                            if cur_pm not in pm_keys:
                                cur_pm = "smart"
                            new_pm = st.selectbox(
                                "Play Mode",
                                options=pm_keys,
                                index=pm_keys.index(cur_pm),
                                format_func=lambda k: PLAY_MODES[k],
                                key=f"vault_pm_{eid}",
                            )
                            if new_pm != cur_pm:
                                if update_user_clip_play_mode(eid, new_pm):
                                    st.toast(f"✓ {eid} → {PLAY_MODES[new_pm]}")
                                    st.rerun()
                            st.caption(f"Size: `{item.get('size_kb', 0)} KB`")
                            if st.button("🗑 Delete", key=f"vault_del_{eid}", use_container_width=True):
                                delete_user_clip(eid)
                                st.rerun()

    # ── 4. 📋 PASTE ALL VOICE LINES AT ONCE -> READY PRE-WRITTEN SCRIPT ─────
    if clips:
        with st.expander("📋 Paste All Voice Lines at Once (Build Ready Pre-written Script)", expanded=False):
            import re as _re
            id_list = [c["engine_id"] for c in clips]
            label_map = {c["engine_id"]: f"{c.get('display_name', c['engine_id'])} ({c['engine_id']})" for c in clips}
            picked = st.multiselect(
                "Select Clips in Render Order (#1 → #N)",
                options=id_list,
                default=id_list[: min(6, len(id_list))],
                format_func=lambda x: label_map.get(x, x),
                key="vault_bulk_picked",
            )
            bulk_txt = st.text_area(
                "Paste All Voice Lines (1 Line = 1 Selected Clip)",
                height=130,
                placeholder="Paste your voice lines here (one per line, blank lines ignored)...",
                key="vault_bulk_voice_lines",
            )
            if st.button("✨ Build Pre-written Script", type="primary", use_container_width=True, key="vault_bulk_build_btn"):
                raw_lines = [ln.strip() for ln in (bulk_txt or "").splitlines() if ln.strip()]
                clean_lines = [
                    _re.sub(r"^(?:b\d+\s*[:\-\.]|\d+\s*[\.\):\-])\s*", "", ln, flags=_re.I).strip()
                    for ln in raw_lines
                    if not ln.lower().startswith("[engine:")
                ]
                clean_lines = [ln for ln in clean_lines if ln]
                clip_map = {c["engine_id"]: c for c in clips}
                blocks: list[str] = []
                timing_badges: list[str] = []
                for idx, eid in enumerate(picked):
                    if idx < len(clean_lines):
                        ln = clean_lines[idx]
                    else:
                        ln = (clip_map.get(eid) or {}).get("default_line") or f"Step {idx + 1}."
                    blocks.append(f"[engine: {eid}]\n{ln}")
                    _wc = len([w for w in ln.split() if w.strip()])
                    _est_s = round(max(1.8, _wc / (2.55 * 1.05) + 0.35), 1)
                    _ico = "✓" if _est_s <= 4.6 else "⚠"
                    timing_badges.append(f"`#{idx + 1}` ~{_est_s}s {_ico}")
                st.session_state["vault_built_script"] = "\n\n".join(blocks)
                st.session_state["vault_built_timings"] = " • ".join(timing_badges)

            built = st.session_state.get("vault_built_script", "")
            if built:
                if st.session_state.get("vault_built_timings"):
                    st.caption(f"⏱ **Est. Line Timings @ 1.05×:** {st.session_state['vault_built_timings']} *(✓ ≤ 4.6s crisp • ⚠ > 4.6s uses Smart Auto hold)*")
                st.caption("Copy करून **`⚙ Controls & Export` → `Pre-written Script (Optional — 0 LLM calls)`** मध्ये paste करा:")
                st.code(built, language="text")
