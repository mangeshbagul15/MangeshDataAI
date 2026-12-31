"""Full-width Jewel-Toned Dark Clay '📦 Clip Vault' tab with:
1. ✨ Direct Prompt -> Free HF ZeroGPU 9:16 Clip Generator (Preview -> Refine/Change -> New Seed -> Save!)
2. Manual MP4/WebM/MOV Upload -> Reusable `[engine: clip_user_<name>]`
3. Cloudflare R2 (`nanopro-reels`) Permanent Sync (Desktop + Laptop + Cloud, Zero Duplicate, Zero Conflict)
"""
from __future__ import annotations

import html
import random
from pathlib import Path

import streamlit as st

from .clip_vault import (
    CATEGORIES,
    PLAY_MODES,
    ai_suggest_batch_metadata,
    delete_user_clip,
    get_vault_storage_status,
    list_user_clips,
    list_vault_categories,
    make_engine_id,
    save_user_clip,
    sync_user_clips_into_engine_registry,
    sync_vault_with_r2,
    update_user_clip_metadata,
    update_user_clip_play_mode,
)

_CLAY_STYLE_CORE = (
    "glossy hand-sculpted 3D claymorphism diorama, soft studio rim lighting, "
    "smooth tactile motion, vertical 9:16"
)
_BG_PRESETS = {
    "match": ("Match My Prompt (Auto)", ""),
    "dark_navy": ("Dark Navy Studio (#0B0F17)", "solid deep dark navy-black studio background"),
    "clean_white": ("Clean White Studio", "pure clean white studio background"),
}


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
                "Describe your 3D Clay Scene (Background, Objects, Motion)",
                height=110,
                placeholder="e.g. Isometric 3D clay server tower on solid dark navy background (#0B0F17) with glowing cyan cubes flowing...",
                key="vault_t2v_prompt",
            )
            bg_choice = st.selectbox(
                "Background",
                options=list(_BG_PRESETS.keys()),
                format_func=lambda k: _BG_PRESETS[k][0],
                key="vault_t2v_bg_choice",
            )
            add_clay = st.checkbox(
                "Append 3D Claymorphism Studio Polish (without overriding your background!)",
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
                t2v_dur = st.selectbox("Duration", [2.0, 2.5, 3.0, 4.0], index=3, format_func=lambda s: f"{s:.1f}s", key="vault_t2v_dur")
            with d2:
                t2v_cat = st.selectbox("Category", options=CATEGORIES, index=2, key="vault_t2v_cat")
            if st.button("✨ Generate Free Preview", type="primary", use_container_width=True, key="vault_t2v_gen_btn"):
                if not base_prompt.strip():
                    st.warning("आधी एक छोटा scene prompt लिहा!")
                else:
                    parts_p = [base_prompt.strip()]
                    bg_s = _BG_PRESETS.get(bg_choice, ("", ""))[1]
                    if bg_s:
                        parts_p.append(bg_s)
                    if add_clay:
                        parts_p.append(_CLAY_STYLE_CORE)
                    full_p = ", ".join(parts_p)
                    st_box = st.empty()
                    try:
                        from .hf_i2v import generate_hf_text_to_video, split_prompt_and_negatives
                        clean_p, clean_neg = split_prompt_and_negatives(
                            full_p,
                            extra_neg="worst quality, blurry, jittery, distorted, watermark, logo, text errors, ugly",
                        )
                        res = generate_hf_text_to_video(
                            clean_p,
                            negative_prompt=clean_neg,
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
                st.caption(f"Duration: `{draft.get('duration', 4.0):.1f}s` • Seed: `{draft.get('seed')}` • `{draft.get('elapsed_s')}s` • via `{draft.get('key_name')}`")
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
                        parts_p = [new_p]
                        bg_s = _BG_PRESETS.get(bg_choice, ("", ""))[1]
                        if bg_s:
                            parts_p.append(bg_s)
                        if add_clay:
                            parts_p.append(_CLAY_STYLE_CORE)
                        full_p = ", ".join(parts_p)
                        sb = st.empty()
                        try:
                            from .hf_i2v import generate_hf_text_to_video, split_prompt_and_negatives
                            clean_p, clean_neg = split_prompt_and_negatives(
                                full_p,
                                extra_neg="worst quality, blurry, jittery, distorted, watermark, logo, text errors, ugly",
                            )
                            res = generate_hf_text_to_video(
                                clean_p,
                                negative_prompt=clean_neg,
                                duration=float(draft.get("duration", t2v_dur)),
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
                            from .hf_i2v import generate_hf_text_to_video, split_prompt_and_negatives
                            clean_p, clean_neg = split_prompt_and_negatives(
                                full_p,
                                extra_neg="worst quality, blurry, jittery, distorted, watermark, logo, text errors, ugly",
                            )
                            res = generate_hf_text_to_video(
                                clean_p,
                                negative_prompt=clean_neg,
                                duration=float(draft.get("duration", t2v_dur)),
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
                            if draft.get("preview_image_path"):
                                Path(draft["preview_image_path"]).unlink(missing_ok=True)
                        except Exception:
                            pass
                        st.session_state.pop("vault_t2v_draft", None)
                        st.success(f"✅ Saved to Vault & R2! Tag: **`[engine: {meta['engine_id']}]`**")
                        st.rerun()
                with a4:
                    if st.button("🗑 Discard", use_container_width=True, key="vault_t2v_discard"):
                        try:
                            Path(draft["abs_path"]).unlink(missing_ok=True)
                            if draft.get("preview_image_path"):
                                Path(draft["preview_image_path"]).unlink(missing_ok=True)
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
        _r2_badge = f"<span class='pill-mint'>🟢 R2 Permanent Sync • {html.escape(str(vstat['bucket']), quote=True)}</span>"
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

    # ── 2. SMART BATCH UPLOAD & AUTO SCRIPT BUILDER ─────────────────────────
    with st.container(border=True):
        st.markdown(
            '<div class="clay-sec-mark clay-sec-indigo"></div>'
            '<div class="panel-head">'
            '<span class="panel-title">📤 Smart Batch Upload & Auto Script Builder (Gemini / Veo / Kling / Blender)</span>'
            f'<span class="panel-badge">Auto AI Naming • {len(clips)} Saved</span>'
            '</div>',
            unsafe_allow_html=True,
        )
        st.caption(
            "1) खाली सगळ्या **voice lines** एकाखाली एक paste करा (1 शब्दही बदलणार नाही!). "
            "2) Videos upload करून **योग्य क्रमाने tap करा** — नंबर (`#1`, `#2`, `#3`...) लगेच त्यावर दिसेल! "
            "3) **Engine Name** व **एकच Category** AI आपोआप ठरवेल (0 duplicates!) आणि **`Pre-written Script`** तयार मिळेल."
        )

        batch_lines_raw = st.text_area(
            "1. Paste All Voice Lines (1 Line = 1 Clip • Verbatim Locked)",
            height=135,
            placeholder=(
                "DELETE, TRUNCATE aur DROP mein kya difference hai?\n"
                "DELETE specific rows hatata hai, logs aur rollback ke saath.\n"
                "TRUNCATE poori table fast khali karta, WHERE nahi lagta."
            ),
            key="vault_batch_voice_lines",
        )
        batch_lines = [ln.strip() for ln in (batch_lines_raw or "").splitlines() if ln.strip()]

        meta_c1, meta_c2 = st.columns([1.9, 1.1], gap="medium")
        with meta_c1:
            st.markdown(
                f"<div style='padding:9px 14px;border-radius:12px;background:rgba(86,224,181,0.10);"
                f"border:1px solid rgba(86,224,181,0.35);font-size:12.5px;color:#DFFFE9;margin-top:6px;'>"
                f"🤖 <b>AI Auto-Category &amp; Unique Names:</b> Save करताना सर्व <b>{len(batch_lines)}</b> lines साठी "
                f"<b>1च Category</b> (नवीन असल्यास auto-create!) व <b>0-duplicate</b> <code>clip_user_*</code> नावं आपोआप बनतील."
                f"</div>",
                unsafe_allow_html=True,
            )
        with meta_c2:
            pmode = st.selectbox(
                "Play Mode",
                options=list(PLAY_MODES.keys()),
                format_func=lambda k: PLAY_MODES[k],
                key="vault_play_mode",
            )

        up_files = st.file_uploader(
            "2. Upload Clips (.mp4 / .webm / .mov) — Multiple Select Allowed",
            type=["mp4", "webm", "mov"],
            accept_multiple_files=True,
            key="vault_batch_upload_files",
        )

        # Maintain stable tap-to-order selection across reruns (unique key handles duplicate filenames!)
        file_entries = [(f"{getattr(f, 'file_id', idx)}_{f.name}_{getattr(f, 'size', 0)}", f) for idx, f in enumerate(up_files or [])]
        cur_fids = [fid for fid, _ in file_entries]
        file_map = {fid: f for fid, f in file_entries}
        order_key = "vault_batch_order"
        raw_order = [fid for fid in st.session_state.get(order_key, []) if fid in file_map]
        st.session_state[order_key] = raw_order

        if up_files:
            ob1, ob2, ob3 = st.columns([2.2, 1.0, 1.0], gap="small")
            with ob1:
                st.caption(
                    f"📌 **Selected Order:** `{len(raw_order)}/{len(cur_fids)}` clip(s) numbered "
                    f"(प्रत्येक clip वर tap करून `#1`, `#2`, `#3`... क्रम द्या!)"
                )
            with ob2:
                if st.button("⚡ Use Upload Order", use_container_width=True, key="vault_batch_auto_order"):
                    st.session_state[order_key] = list(cur_fids)
                    st.rerun()
            with ob3:
                if st.button("↺ Reset Order", use_container_width=True, key="vault_batch_reset_order"):
                    st.session_state[order_key] = []
                    st.rerun()

            COLS_B = 3
            for r_i in range(0, len(cur_fids), COLS_B):
                row_fids = cur_fids[r_i : r_i + COLS_B]
                bcols = st.columns(COLS_B, gap="small")
                for ci, fid in enumerate(row_fids):
                    uf_obj = file_map[fid]
                    fn = uf_obj.name
                    pos = raw_order.index(fid) + 1 if fid in raw_order else 0
                    matched_ln = batch_lines[pos - 1] if (pos > 0 and pos - 1 < len(batch_lines)) else ""
                    border_col = "#56E0B5" if pos > 0 else "rgba(184,172,255,0.22)"
                    badge_html = (
                        f"<span style='display:inline-block;min-width:26px;height:26px;line-height:26px;text-align:center;"
                        f"border-radius:50%;background:linear-gradient(135deg,#FFD84D,#F59E0B);color:#1E1605;"
                        f"font-weight:900;font-size:13px;margin-right:6px;'>#{pos}</span>"
                        if pos > 0
                        else "<span style='display:inline-block;padding:2px 8px;border-radius:10px;background:rgba(255,255,255,0.08);color:#CBD5E1;font-size:11px;margin-right:6px;'>Not selected</span>"
                    )
                    with bcols[ci]:
                        _fn_esc = html.escape(fn, quote=True)
                        _ln_esc = html.escape(matched_ln[:58] + ("..." if len(matched_ln) > 58 else ""), quote=True)
                        st.markdown(
                            f"<div style='border:1.5px solid {border_col};border-radius:12px;padding:7px 9px;background:rgba(17,19,36,0.85);margin-bottom:4px;'>"
                            f"{badge_html}<span style='font-size:12px;font-weight:700;color:#EEF2FF;word-break:break-all;'>{_fn_esc}</span>"
                            + (
                                f"<div style='font-size:11px;color:#A7F3D0;margin-top:4px;'>→ Line #{pos}: {_ln_esc}</div>"
                                if matched_ln
                                else (f"<div style='font-size:11px;color:#FDE68A;margin-top:4px;'>→ Line #{pos} (missing text)</div>" if pos > 0 else "")
                            )
                            + "</div>",
                            unsafe_allow_html=True,
                        )
                        st.video(uf_obj)
                        btn_lbl = f"✓ Selected #{pos} (Remove)" if pos > 0 else f"Tap to Select as #{len(raw_order) + 1}"
                        if st.button(btn_lbl, key=f"vault_pick_{r_i}_{ci}_{fid}", use_container_width=True):
                            cur_ord = list(st.session_state.get(order_key, []))
                            if fid in cur_ord:
                                cur_ord.remove(fid)
                            else:
                                cur_ord.append(fid)
                            st.session_state[order_key] = cur_ord
                            st.rerun()

        ordered_files = [file_map[fid] for fid in st.session_state.get(order_key, []) if fid in file_map]
        n_sel = len(ordered_files)
        save_label = (
            f"💾 Upload & Save All {n_sel} Clips to Vault & R2 + Build Script"
            if n_sel > 0
            else "💾 Upload & Save Clips to Vault & R2 + Build Script"
        )
        if st.button(save_label, type="primary", use_container_width=True, key="vault_save_btn"):
            if not batch_lines:
                st.warning("आधी वरच्या box मध्ये voice lines paste करा!")
            elif not ordered_files:
                st.warning("आधी clips upload करून त्यांच्यावर tap करून क्रम (`#1`, `#2`, ...) निवडा!")
            elif len(ordered_files) != len(batch_lines):
                st.warning(f"Voice lines **`{len(batch_lines)}`** आहेत, पण निवडलेले clips **`{len(ordered_files)}`** आहेत! कृपया दोन्ही समान संख्या करा.")
            else:
                with st.spinner("🤖 AI naming clips, deciding 1 category, & syncing to Local + Cloudflare R2..."):
                    existing_all = {c["engine_id"] for c in clips}
                    ai_meta = ai_suggest_batch_metadata(
                        voice_lines=batch_lines,
                        existing_ids=existing_all,
                        existing_categories=list_vault_categories(),
                    )
                    batch_cat = ai_meta["category"]
                    auto_ids = ai_meta["engine_ids"]
                    saved_rows: list[dict] = []
                    script_blocks: list[str] = []
                    for i, uf in enumerate(ordered_files):
                        chosen_eid = auto_ids[i]
                        short_name = chosen_eid.replace("clip_user_", "", 1)
                        v_line = batch_lines[i]
                        try:
                            uf.seek(0)
                        except Exception:
                            pass
                        meta = save_user_clip(
                            raw_bytes=bytes(uf.getvalue()),
                            orig_filename=uf.name,
                            engine_name=short_name,
                            category=batch_cat,
                            default_line=v_line,
                            play_mode=pmode,
                        )
                        final_eid = meta["engine_id"]
                        saved_rows.append({
                            "num": i + 1,
                            "file": uf.name,
                            "engine_id": final_eid,
                            "deduped": bool(meta.get("deduped")),
                            "r2_synced": bool(meta.get("r2_synced")),
                        })
                        script_blocks.append(f"[engine: {final_eid}]\n{v_line}")

                st.session_state["vault_batch_result"] = {
                    "category": batch_cat,
                    "is_new_category": ai_meta["is_new_category"],
                    "provider": ai_meta["provider"],
                    "rows": saved_rows,
                    "script": "\n\n".join(script_blocks),
                }
                st.session_state.pop("vault_batch_editable_script", None)
                st.session_state[order_key] = []
                st.rerun()

        b_res = st.session_state.get("vault_batch_result")
        if b_res and b_res.get("rows"):
            cat_tag = f"{b_res['category']} (New Auto-Created!)" if b_res.get("is_new_category") else b_res["category"]
            r2_ok_n = sum(1 for r in b_res["rows"] if r.get("r2_synced"))
            r2_txt = f"☁ {r2_ok_n}/{len(b_res['rows'])} R2 Synced" if r2_ok_n > 0 else "💾 Local Saved"
            st.success(
                f"✅ **{len(b_res['rows'])} Clips Saved ({r2_txt})** • "
                f"Category: **`{cat_tag}`** • Naming by **`{b_res.get('provider', 'ai')}`**"
            )
            for row in b_res["rows"]:
                dup_lbl = "ℹ️ Existing (0 dup)" if row["deduped"] else "Unique ✓"
                r2_lbl = "☁ R2" if row["r2_synced"] else "💾 Local"
                st.markdown(
                    f"`#{row['num']}` `{row['file']}` → **`[engine: {row['engine_id']}]`** "
                    f"• {r2_lbl} • **{dup_lbl}**"
                )
            st.markdown("**📋 Ready Pre-written Script (Manual edit करा किंवा थेट Copy करून `Controls & Export` मध्ये paste करा!)**")
            edited_script = st.text_area(
                "Edit Script (Optional Manual Override)",
                value=b_res["script"],
                height=160,
                key="vault_batch_editable_script",
                label_visibility="collapsed",
            )
            st.code(edited_script, language="text")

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
            cat_filter = st.selectbox("Filter", options=["All Categories"] + list_vault_categories(), key="vault_cat_filter", label_visibility="collapsed")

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
                            _disp_esc = html.escape(str(item.get("display_name", eid)), quote=True)
                            _cat_esc = html.escape(str(item.get("category", "General")), quote=True)
                            st.markdown(
                                f"<div style='display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:6px;'>"
                                f"<span style='font-weight:800;color:#FFD84D;font-size:13px;'>{sync_dot} {_disp_esc}</span>"
                                f"<span class='pill-lav' style='font-size:10px;padding:2px 8px;'>{_cat_esc}</span>"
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
                            with st.expander("✏️ Edit Details", expanded=False):
                                ed_name = st.text_input("Display Name", value=str(item.get("display_name", eid)), key=f"vault_ed_nm_{eid}")
                                ed_cat = st.text_input("Category", value=str(item.get("category", "General")), key=f"vault_ed_cat_{eid}")
                                ed_line = st.text_area("Default Voice Line", value=str(item.get("default_line", "")), height=68, key=f"vault_ed_ln_{eid}")
                                if st.button("💾 Save Changes", key=f"vault_ed_save_{eid}", use_container_width=True):
                                    if update_user_clip_metadata(eid, display_name=ed_name, category=ed_cat, default_line=ed_line):
                                        st.toast(f"✓ Updated & synced {eid}")
                                        st.rerun()
                                    else:
                                        st.info("कोणताही बदल नाही.")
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
