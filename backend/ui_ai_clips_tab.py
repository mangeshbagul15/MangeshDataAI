"""Full-Width Horizontal Dark Clay 'AI Image-to-Reel' tab for MangeshDataAI Studio.

Matches the exact MangeshDataAI Studio Clay palette:
- Surface: #2E2A3C -> #24212F | Well: #1B1824
- Mint Primary: #56E0B5 -> #28B488 (#092B20 text)
- Lavender Accent: #7662EC / #B8ACFF
- Gold Badge: #3A3350 / #FFD84D
"""
from __future__ import annotations

import hashlib
import html
import re
from pathlib import Path

import streamlit as st

from backend.hf_i2v import (
    AI_CLIPS_DIR,
    ASSETS_DIR,
    MOTION_MODE_LABELS,
    generate_ai_clip,
    get_ai_clips_storage_status,
    get_live_hf_status,
    list_ai_clips,
    load_ai_clip_registry,
    make_script_from_beats,
    slugify,
    sync_ai_clips_into_engine_registry,
    sync_ai_clips_with_r2,
    unregister_ai_clip,
)


def _inject_clay_tab_css() -> None:
    st.markdown(
        """
        <style>
          .ai-clay-banner {
            background: linear-gradient(155deg, #272049 0%, #181430 100%);
            border: 1px solid rgba(158,134,255,0.28);
            border-radius: 20px;
            padding: 12px 18px;
            margin-bottom: 10px;
            box-shadow: 0 12px 28px rgba(8,6,18,0.42), inset 0 1px 0 rgba(214,200,255,0.20);
          }
          .ai-clay-card {
            background: linear-gradient(155deg, #1E243D 0%, #14192C 100%);
            border: 1px solid rgba(129,140,248,0.24);
            border-radius: 14px;
            padding: 7px 10px;
            margin-bottom: 6px;
            box-shadow: inset 0 1px 0 rgba(199,210,254,0.14);
          }
          .ai-clay-card-skip {
            background: linear-gradient(155deg, #321E26 0%, #211419 100%);
            border: 1.5px solid #B65466;
            border-radius: 14px;
            padding: 7px 10px;
            margin-bottom: 6px;
          }
          /* Uniform rounded clay image frames inside AI Clips grid */
          div[data-testid="stImage"] img {
            border-radius: 12px;
            aspect-ratio: 4 / 5;
            object-fit: cover;
          }
          .ai-pill-mint {
            display: inline-block;
            background: rgba(40,180,136,0.16);
            color: #56E0B5;
            border: 1px solid rgba(86,224,181,0.40);
            border-radius: 999px;
            padding: 2px 9px;
            font-size: 11px;
            font-weight: 700;
          }
          .ai-pill-lav {
            display: inline-block;
            background: rgba(118,98,236,0.20);
            color: #B8ACFF;
            border: 1px solid rgba(164,148,255,0.40);
            border-radius: 999px;
            padding: 2px 9px;
            font-size: 11px;
            font-weight: 700;
          }
          .ai-pill-gold {
            display: inline-block;
            background: #3A3350;
            color: #FFD84D;
            border-radius: 999px;
            padding: 2px 9px;
            font-size: 11px;
            font-weight: 700;
          }
          .ai-pill-skip {
            display: inline-block;
            background: rgba(255,142,142,0.14);
            color: #FF8E8E;
            border: 1px solid rgba(255,142,142,0.45);
            border-radius: 999px;
            padding: 2px 9px;
            font-size: 11px;
            font-weight: 700;
          }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _find_existing_clip_for(pack: str, clip_name: str) -> tuple[str, str]:
    reg = load_ai_clip_registry()
    eid = f"clip_ai_{slugify(pack)}_{slugify(clip_name)}"
    meta = reg.get(eid)
    if meta:
        abs_p = ASSETS_DIR / meta.get("rel_path", "")
        if abs_p.exists():
            return eid, str(abs_p)
    return "", ""


def _ensure_state() -> None:
    st.session_state.setdefault("ai_i2v_pack", "my_reel")
    st.session_state.setdefault("ai_i2v_beats", [])
    st.session_state.setdefault("ai_i2v_preview_idx", None)


def render_ai_clips_tab() -> None:
    """Render the full-width horizontal Clay-styled AI Image-to-Reel workspace."""
    _inject_clay_tab_css()
    _ensure_state()
    sync_ai_clips_into_engine_registry()

    # ── 0. CLOUDFLARE R2 PERMANENT SYNC BAR FOR AI CLIPS ────────────────────
    _ai_stat = get_ai_clips_storage_status()
    _rb1, _rb2 = st.columns([4.0, 1.0], gap="small")
    with _rb1:
        if _ai_stat["r2_enabled"]:
            _ai_badge = f"<span class='ai-pill-mint'>🟢 R2 Sync • {html.escape(str(_ai_stat['bucket']), quote=True)}</span>"
            _ai_note = "AI Clips (`clip_ai_*`) Desktop + Laptop + Mobile + Cloud वर permanent synced राहतात!"
        else:
            _ai_badge = "<span class='ai-pill-skip'>🟡 Local Disk Only</span>"
            _ai_note = "Permanent Cloud sync साठी `.env` / Streamlit Secrets मध्ये Cloudflare R2 keys टाका."
        st.markdown(
            f"<div style='padding:9px 15px;border-radius:14px;background:linear-gradient(145deg,#17203A,#10172A);"
            f"border:1px solid rgba(129,140,248,0.34);display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:8px;'>"
            f"<span style='font-size:12px;color:#E0E7FF;'><b>☁ AI Clips Auto-Sync:</b> {_ai_note}</span>{_ai_badge}</div>",
            unsafe_allow_html=True,
        )
    with _rb2:
        if st.button("🔄 Sync R2 Now", use_container_width=True, key="ai_clips_sync_r2_btn", disabled=not _ai_stat["r2_enabled"]):
            with st.spinner("Syncing AI Clips ↔ Cloudflare R2..."):
                _rs = sync_ai_clips_with_r2(download_missing=True, upload_missing=True)
            st.success(f"✓ ↓{_rs['downloaded']} ↑{_rs['uploaded']} • Total {_rs['total']}")
            st.rerun()

    # ── 1. LIVE DYNAMIC HF ZEROGPU QUOTA & SPACE HEALTH (Full-Width Bar!) ──
    _force_hf = bool(st.session_state.pop("ai_i2v_force_hf_refresh", False))
    _hf = get_live_hf_status(force_live=_force_hf)
    _ov = _hf["overall"]
    if _ov == "exhausted":
        _pill_cls = "ai-pill-skip"
        _pill_txt = f"🔴 LIMIT EXHAUSTED • {_hf['reset_in']}"
    elif _ov == "ok":
        _pill_cls = "ai-pill-mint"
        _pill_txt = "🟢 LIVE • READY"
    else:
        _pill_cls = "ai-pill-gold"
        _pill_txt = "🟡 SPACE BUSY"

    _hc1, _hc2 = st.columns([4.2, 0.9])
    with _hc1:
        st.markdown(
            '<div class="ai-clay-banner" style="margin-bottom:6px;">'
            '<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">'
            '<span style="font-weight:800;font-size:15px;color:#FFFFFF;">🎞 AI Image-to-Reel Studio (Horizontal Workspace)</span>'
            f'<span class="{_pill_cls}">{_pill_txt}</span>'
            '</div>'
            '<div style="font-size:12px;color:#B6B0C9;margin-top:4px;">'
            f'Auth: <b style="color:#F2EFF9;">{_hf["auth_mode"]}</b> &nbsp;•&nbsp; '
            f'Today: <b style="color:#56E0B5;">{_hf["clips_ok_today"]} clips</b> '
            f'(<b style="color:#B8ACFF;">{_hf["gpu_seconds_used"]:.0f}s</b> used / '
            f'est. <b style="color:#FFD84D;">{_hf["est_left_sec"]:.0f}s</b> left)'
            '</div>'
            '</div>',
            unsafe_allow_html=True,
        )
    with _hc2:
        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        if st.button("🔄 Refresh Live", key="ai_i2v_refresh_hf", use_container_width=True):
            st.session_state["ai_i2v_force_hf_refresh"] = True
            st.rerun()

    if _ov == "exhausted":
        st.error(
            f"🔴 **HF ZeroGPU Limit Sampla!** Resets in **`{_hf['reset_in']}`**.\n\n"
            f"Last response: `{_hf.get('last_error', '')[:180]}`"
        )

    _pct_used = min(1.0, max(0.0, float(_hf["gpu_seconds_used"]) / max(1.0, float(_hf["est_daily_sec"]))))
    _pct_left = int(round((1.0 - _pct_used) * 100)) if not _hf["is_exhausted"] else 0
    _bar_txt = (
        f"Limit Exhausted • Resets in {_hf['reset_in']}"
        if _hf["is_exhausted"]
        else f"Est. ZeroGPU Left: ~{_hf['est_left_sec']:.0f}s / {_hf['est_daily_sec']:.0f}s ({_pct_left}%) • Used {_hf['gpu_seconds_used']:.0f}s"
    )
    st.progress(0.0 if _hf["is_exhausted"] else (1.0 - _pct_used), text=_bar_txt)

    if _hf.get("chips"):
        _chip_html = " ".join(
            f"<span class='{'ai-pill-mint' if c['tone']=='ok' else 'ai-pill-skip'}'>"
            f"{'🟢' if c['tone']=='ok' else '🔴'} {c['label']}: {c['status']}</span>"
            for c in _hf["chips"]
        )
        _sp_summary = " • ".join(
            f"{sp.split('/')[-1]}: {'🟢' if info.get('ok') else '🔴'} {info.get('stage', '?')}"
            for sp, info in (_hf.get("spaces") or {}).items()
        )
        st.markdown(
            f"<div style='margin:2px 0 8px 0;display:flex;flex-wrap:wrap;align-items:center;gap:6px;'>"
            f"{_chip_html} <span style='font-size:11.5px;color:#9E98B3;margin-left:8px;'>{_sp_summary}</span></div>",
            unsafe_allow_html=True,
        )

    # ── 2. HORIZONTAL UPLOAD & ENGINE CONTROLS ROW ───────────────────────────
    uc1, uc2, uc3, uc4 = st.columns([1.25, 0.7, 1.25, 2.0])
    with uc1:
        pack_name = st.text_input(
            "Clip Pack Name",
            value=st.session_state["ai_i2v_pack"],
            placeholder="e.g. my_reel, sql_tips",
            key="ai_i2v_pack_input",
            help="Individual .mp4 clips save under assets/ai_clips/<pack>/",
        )
        st.session_state["ai_i2v_pack"] = slugify(pack_name)
    with uc2:
        clip_dur = st.selectbox("Clip Sec", options=[2.5, 3.0, 3.5, 4.0], index=1, key="ai_i2v_duration")
    with uc3:
        st.markdown("<div style='height:26px;'></div>", unsafe_allow_html=True)
        sharp_pop = st.toggle("Sharp 3D Pop (HD + CAS + Vivid)", value=True, key="ai_i2v_sharp_pop")
    with uc4:
        uploaded = st.file_uploader(
            "Drag & Drop Images (.jpg / .png / .webp)",
            type=["jpg", "jpeg", "png", "webp"],
            accept_multiple_files=True,
            key="ai_i2v_uploader",
        )

    if uploaded:
        if st.button(f"➕ Load Uploaded Images ({len(uploaded)})", use_container_width=True, key="ai_i2v_load_up"):
            pack_slug = st.session_state["ai_i2v_pack"]
            src_dir = AI_CLIPS_DIR / pack_slug
            src_dir.mkdir(parents=True, exist_ok=True)
            beats_cur = list(st.session_state["ai_i2v_beats"])
            existing_hashes = {b.get("img_hash") for b in beats_cur if b.get("img_hash")}
            existing_names = {b.get("name") for b in beats_cur if b.get("name")}
            added_n = 0
            dup_n = 0
            for f in uploaded:
                raw = f.getvalue()
                h8 = hashlib.sha256(raw).hexdigest()[:8]
                if h8 in existing_hashes:
                    dup_n += 1
                    continue
                n_idx = len(beats_cur) + 1
                while f"b{n_idx}" in existing_names:
                    n_idx += 1
                clean_name = f"b{n_idx}"
                suffix = Path(f.name).suffix.lower() or ".jpg"
                dest = src_dir / f"_src_{clean_name}_{h8}{suffix}"
                dest.write_bytes(raw)
                eid, mp4_p = _find_existing_clip_for(pack_slug, clean_name)
                beats_cur.append({
                    "uid": f"{clean_name}_{h8}",
                    "img_hash": h8,
                    "orig_name": Path(f.name).name,
                    "num": n_idx,
                    "name": clean_name,
                    "image_path": str(dest),
                    "include": True,
                    "motion_mode": "auto",
                    "text": "",
                    "engine_id": eid,
                    "mp4_path": mp4_p,
                })
                existing_hashes.add(h8)
                existing_names.add(clean_name)
                added_n += 1
            st.session_state["ai_i2v_beats"] = beats_cur
            msg = f"✓ Loaded {added_n} unique image(s) as clean beats (b1, b2, ...)!"
            if dup_n:
                msg += f" Skipped {dup_n} exact duplicate(s)."
            st.success(msg)
            st.rerun()

    beats = st.session_state["ai_i2v_beats"]

    if beats:
        total_n = len(beats)
        sel_n = sum(1 for b in beats if b.get("include", True))
        skip_n = total_n - sel_n
        ready_n = sum(1 for b in beats if b.get("mp4_path") and Path(b["mp4_path"]).exists())
        pend_n = sum(1 for b in beats if b.get("include", True) and not (b.get("mp4_path") and Path(b["mp4_path"]).exists()))

        # ── 3. HORIZONTAL SUMMARY & QUICK ACTIONS STRIP ──────────────────────
        sb1, sb2, sb3, sb4 = st.columns([3.0, 0.75, 0.75, 0.8])
        with sb1:
            st.markdown(
                f'<div class="ai-clay-banner" style="padding:8px 14px;margin-bottom:4px;">'
                f'<span class="ai-pill-gold">YOUR CONTROL</span> '
                f'<span style="font-size:12.5px;color:#F2EFF9;margin-left:8px;">'
                f'<b>{sel_n}/{total_n}</b> Selected &nbsp;•&nbsp; '
                f'<b style="color:#FF8E8E;">{skip_n}</b> Skipped &nbsp;•&nbsp; '
                f'<b style="color:#56E0B5;">{ready_n}</b> AI Ready &nbsp;•&nbsp; '
                f'<b>₹0</b>'
                f'</span></div>',
                unsafe_allow_html=True,
            )
        with sb2:
            if st.button("☑ All", use_container_width=True, key="ai_i2v_sel_all"):
                for b in beats:
                    b["include"] = True
                st.rerun()
        with sb3:
            if st.button("☐ Skip All", use_container_width=True, key="ai_i2v_skip_all"):
                for b in beats:
                    b["include"] = False
                st.rerun()
        with sb4:
            if st.button("🧹 Clear", use_container_width=True, key="ai_i2v_clear"):
                st.session_state["ai_i2v_beats"] = []
                st.session_state["ai_i2v_preview_idx"] = None
                st.rerun()

        # ── 4. FINAL ORDER PREVIEW STRIP (#1 -> #N, zero nested scroll) ──────
        _active_beats = [b for b in beats if b.get("include", True)]
        if _active_beats:
            with st.expander(f"👀 Final Order Preview Strip ({len(_active_beats)} Beats • Exact Render Order)", expanded=False):
                _strip_n = min(len(_active_beats), 10)
                for _row_start in range(0, len(_active_beats), _strip_n):
                    _chunk = _active_beats[_row_start:_row_start + _strip_n]
                    _scols = st.columns(len(_chunk), gap="small")
                    for _ci, _cb in enumerate(_chunk):
                        _ord_num = _row_start + _ci + 1
                        with _scols[_ci]:
                            _ip = Path(_cb["image_path"])
                            if _ip.exists():
                                st.image(str(_ip), use_container_width=True)
                            _tag = "✓" if (_cb.get("mp4_path") and Path(_cb["mp4_path"]).exists()) else "⏳"
                            st.caption(f"**#{_ord_num}** `{_cb['name']}` {_tag}")

        # ── 5. FULL-WIDTH 5-COLUMN HORIZONTAL BEAT CARDS GRID (NO NESTED SCROLL!) ──
        _txt_ver = int(st.session_state.get("ai_i2v_txt_ver", 0))
        COLS_PER_ROW = 5
        for row_start in range(0, len(beats), COLS_PER_ROW):
                row_items = beats[row_start:row_start + COLS_PER_ROW]
                cols = st.columns(COLS_PER_ROW, gap="small")
                for c_off, b in enumerate(row_items):
                    i = row_start + c_off
                    uid = b.get("uid") or f"{i}_{b.get('name', 'b')}"
                    is_inc = bool(b.get("include", True))
                    has_mp4 = bool(b.get("mp4_path") and Path(b["mp4_path"]).exists())
                    if not is_inc:
                        badge_html = '<span class="ai-pill-skip">SKIP</span>'
                        card_cls = "ai-clay-card-skip"
                    elif has_mp4:
                        badge_html = '<span class="ai-pill-mint">READY</span>'
                        card_cls = "ai-clay-card"
                    else:
                        badge_html = '<span class="ai-pill-lav">PENDING</span>'
                        card_cls = "ai-clay-card"

                    with cols[c_off]:
                        with st.container(border=True):
                            st.markdown(
                                f'<div class="{card_cls}" style="padding:6px 10px;margin-bottom:6px;">'
                                f'<div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">'
                                f'<span style="font-weight:800;font-size:12px;color:#FFD84D;white-space:nowrap;">#{i + 1} {html.escape(str(b["name"]), quote=True)}</span>'
                                f'{badge_html}</div></div>',
                                unsafe_allow_html=True,
                            )
                            img_p = Path(b["image_path"])
                            if img_p.exists():
                                st.image(str(img_p), use_container_width=True)

                            mc1, mc2 = st.columns([0.85, 1.35])
                            with mc1:
                                new_inc = st.checkbox("Use", value=is_inc, key=f"ai_inc_{uid}")
                                if new_inc != is_inc:
                                    beats[i]["include"] = new_inc
                                    st.rerun()
                            with mc2:
                                mode_keys = list(MOTION_MODE_LABELS.keys())
                                cur_mode = b.get("motion_mode", "auto")
                                if cur_mode not in mode_keys:
                                    cur_mode = "auto"
                                beats[i]["motion_mode"] = st.selectbox(
                                    "Motion",
                                    options=mode_keys,
                                    index=mode_keys.index(cur_mode),
                                    format_func=lambda k: MOTION_MODE_LABELS[k],
                                    key=f"ai_mode_{uid}",
                                    label_visibility="collapsed",
                                )

                            beats[i]["text"] = st.text_input(
                                "Line",
                                value=b.get("text", ""),
                                placeholder="Optional voice line...",
                                key=f"ai_txt_{uid}_v{_txt_ver}",
                                label_visibility="collapsed",
                            )

                            if len(beats) > 1:
                                jm1, jm2 = st.columns([1.0, 1.1])
                                with jm1:
                                    target_pos = st.number_input(
                                        "#",
                                        min_value=1,
                                        max_value=len(beats),
                                        value=i + 1,
                                        step=1,
                                        key=f"ai_pos_{uid}_{i}",
                                        label_visibility="collapsed",
                                    )
                                with jm2:
                                    if st.button(f"Set #{int(target_pos)}", key=f"ai_go_{uid}_{i}", use_container_width=True):
                                        dest_idx = max(0, min(len(beats) - 1, int(target_pos) - 1))
                                        if dest_idx != i:
                                            moved = beats.pop(i)
                                            beats.insert(dest_idx, moved)
                                            st.session_state["ai_i2v_beats"] = beats
                                            st.rerun()

                            bc1, bc2 = st.columns(2)
                            with bc1:
                                if st.button("🔄 Regen" if has_mp4 else "✨ Gen", key=f"ai_gen_{uid}", use_container_width=True):
                                    status_box = st.empty()
                                    try:
                                        res = generate_ai_clip(
                                            b["image_path"],
                                            pack=st.session_state["ai_i2v_pack"],
                                            clip_name=b["name"],
                                            motion_mode=beats[i]["motion_mode"],
                                            sharp_pop=sharp_pop,
                                            duration=clip_dur,
                                            on_status=lambda m: status_box.info(m),
                                        )
                                        beats[i]["engine_id"] = res["engine_id"]
                                        beats[i]["mp4_path"] = res["abs_path"]
                                        status_box.success(f"✓ {res['elapsed_s']}s")
                                        st.rerun()
                                    except Exception as exc:
                                        status_box.error(f"Failed: {exc}")
                            with bc2:
                                if has_mp4 and st.button("▶ View", key=f"ai_prev_{uid}", use_container_width=True):
                                    cur_prev = st.session_state.get("ai_i2v_preview_idx")
                                    st.session_state["ai_i2v_preview_idx"] = None if cur_prev == i else i
                                    st.rerun()
                                elif i > 0 and not has_mp4:
                                    if st.button("← Move", key=f"ai_up_{uid}", use_container_width=True):
                                        beats[i - 1], beats[i] = beats[i], beats[i - 1]
                                        st.rerun()

                            if has_mp4 and st.session_state.get("ai_i2v_preview_idx") == i:
                                st.video(b["mp4_path"])

        # ── 6. ONE-PASTE BULK VOICE LINES FILLER ─────────────────────────────
        with st.expander("📋 Paste All Voice Lines at Once (1 Line = 1 Beat)", expanded=False):
            _bulk_txt = st.text_area(
                "Bulk Lines",
                height=110,
                label_visibility="collapsed",
                placeholder="Paste all lines here (one per beat, blank lines skipped)...",
                key="ai_i2v_bulk_lines",
            )
            if st.button("✨ Fill Selected Beats in Order", use_container_width=True, key="ai_i2v_apply_bulk"):
                raw_lines = [ln.strip() for ln in (_bulk_txt or "").splitlines() if ln.strip()]
                clean_lines = []
                for ln in raw_lines:
                    if ln.lower().startswith("[engine:"):
                        continue
                    ln = re.sub(r"^(?:b\d+\s*[:\-\.]|\d+\s*[\.\):\-])\s*", "", ln, flags=re.I).strip()
                    if ln:
                        clean_lines.append(ln)
                sel_indices = [idx for idx, b in enumerate(beats) if b.get("include", True)]
                filled = 0
                for idx, line_txt in zip(sel_indices, clean_lines):
                    beats[idx]["text"] = line_txt
                    filled += 1
                st.session_state["ai_i2v_beats"] = beats
                st.session_state["ai_i2v_txt_ver"] = int(st.session_state.get("ai_i2v_txt_ver", 0)) + 1
                st.success(f"✓ Filled {filled} beat(s) in exact #1 → #{filled} order!")
                st.rerun()

        # ── 7. WIDE BOTTOM ACTION BAR ────────────────────────────────────────
        st.markdown("---")
        a1, a2 = st.columns(2)
        with a1:
            _sel_indices = [idx for idx, b in enumerate(beats) if b.get("include", True)]
            _btn_lbl = (
                f"✨ Generate Pending ({pend_n} • ₹0)"
                if pend_n > 0
                else f"🔄 Regen All Selected ({len(_sel_indices)} • ₹0)"
            )
            if st.button(
                _btn_lbl,
                use_container_width=True,
                disabled=(len(_sel_indices) == 0),
                key="ai_i2v_gen_batch",
                help="Generates missing clips, or overwrites all selected clips with stronger dynamic motion!",
            ):
                pbar = st.progress(0.0)
                st_msg = st.empty()
                targets = (
                    [idx for idx in _sel_indices if not (beats[idx].get("mp4_path") and Path(beats[idx]["mp4_path"]).exists())]
                    if pend_n > 0
                    else _sel_indices
                )
                for step_i, idx in enumerate(targets):
                    b = beats[idx]
                    st_msg.info(f"[{step_i + 1}/{len(targets)}] Generating Beat {idx + 1} ({b['name']})...")
                    try:
                        res = generate_ai_clip(
                            b["image_path"],
                            pack=st.session_state["ai_i2v_pack"],
                            clip_name=b["name"],
                            motion_mode=b.get("motion_mode", "auto"),
                            sharp_pop=sharp_pop,
                            duration=clip_dur,
                        )
                        beats[idx]["engine_id"] = res["engine_id"]
                        beats[idx]["mp4_path"] = res["abs_path"]
                    except Exception as exc:
                        err_s = str(exc)
                        st.error(f"Beat {idx + 1} failed: {err_s}")
                        if "zerogpu quota" in err_s.lower() or "exceeded your" in err_s.lower():
                            st.warning("⏹ Stopping batch early — HF ZeroGPU quota exhausted on active accounts. Wait for reset or add another HF account token!")
                            break
                    pbar.progress((step_i + 1) / float(max(1, len(targets))))
                st_msg.success("✓ Batch generation complete!")
                st.rerun()

        with a2:
            ready_selected = [b for b in beats if b.get("include", True) and b.get("engine_id")]
            if st.button(
                f"🎬 Send to Script ({len(ready_selected)})",
                type="primary",
                use_container_width=True,
                disabled=(len(ready_selected) == 0),
                key="ai_i2v_send_script",
            ):
                script_txt = make_script_from_beats(ready_selected)
                st.session_state["ai_i2v_generated_script"] = script_txt
                _order_str = " → ".join(f"#{idx+1}:{b['name']}" for idx, b in enumerate(ready_selected))
                st.success(f"✓ Exact Order Locked ({_order_str})! Copy block below into `⚙ Controls & Export → Pre-written Script`.")

        if st.session_state.get("ai_i2v_generated_script"):
            st.code(st.session_state["ai_i2v_generated_script"], language="markdown")

    # ── 8. SAVED INDIVIDUAL AI CLIPS LIBRARY (3-Column Horizontal Grid!) ─────
    saved_clips = list_ai_clips()
    with st.expander(f"📚 Saved Individual AI Clips Library ({len(saved_clips)})", expanded=False):
        if not saved_clips:
            st.caption("No AI clips saved yet. Drop any images above and click Generate.")
        else:
            for rs in range(0, len(saved_clips), 3):
                chunk = saved_clips[rs:rs + 3]
                scols = st.columns(3)
                for ci, sc in enumerate(chunk):
                    with scols[ci]:
                        st.markdown(f"**{sc['label']}**")
                        st.caption(f"`[engine: {sc['engine_id']}]`")
                        st.video(sc["abs_path"])
                        if st.button("🗑 Remove", key=f"ai_del_{sc['engine_id']}", use_container_width=True):
                            unregister_ai_clip(sc["engine_id"])
                            st.rerun()
