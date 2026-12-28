"""AI Director Chat — Understands current project.json, answers questions,
gives critique/suggestions, AND applies real deep edits to project.json.
Uses the same 5-provider LLM fallback chain as planner.py plus a smart offline fallback.
"""
from __future__ import annotations

import copy
import json
import os
import re
from typing import Any

import httpx

from .config import AVAILABLE_VOICES, MOOD_PALETTES
from .engine_registry import ALL_ENGINES, CORE_ENGINES

VALID_KARAOKE = {"pill", "bounce", "glow", "underline", "gradient", "neon", "mint", "sticker"}
VALID_VOICES = {v["id"] for v in AVAILABLE_VOICES}
CORE_ENGINES_SAMPLE = CORE_ENGINES


def _call_llm_json(prompt: str) -> tuple[dict[str, Any] | None, str]:
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    openrouter_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    mistral_key = os.getenv("MISTRAL_API_KEY", "").strip()
    claude_key = os.getenv("CLAUDE_API_KEY", "").strip()

    providers: list[tuple[str, str]] = []
    if groq_key:
        providers.append(("groq", groq_key))
        providers.append(("groq_20b", groq_key))
    if gemini_key:
        providers.append(("gemini", gemini_key))
    if openrouter_key:
        providers.append(("openrouter", openrouter_key))
    if mistral_key:
        providers.append(("mistral", mistral_key))
    if claude_key:
        providers.append(("claude", claude_key))

    with httpx.Client(timeout=35) as client:
        for name, key in providers:
            try:
                if name == "gemini":
                    r = client.post(
                        f"https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent?key={key}",
                        json={
                            "contents": [{"parts": [{"text": prompt}]}],
                            "generationConfig": {"responseMimeType": "application/json", "maxOutputTokens": 4000},
                        },
                    )
                    r.raise_for_status()
                    raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                elif name == "groq":
                    r = client.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        headers={"Authorization": f"Bearer {key}"},
                        json={
                            "model": "openai/gpt-oss-120b",
                            "max_tokens": 6000,
                            "temperature": 0.4,
                            "messages": [
                                {"role": "system", "content": "Return ONLY a single valid JSON object. No markdown fences."},
                                {"role": "user", "content": prompt},
                            ],
                        },
                    )
                    r.raise_for_status()
                    raw = r.json()["choices"][0]["message"]["content"]
                elif name == "groq_20b":
                    r = client.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        headers={"Authorization": f"Bearer {key}"},
                        json={
                            "model": "openai/gpt-oss-20b",
                            "max_tokens": 6000,
                            "temperature": 0.4,
                            "messages": [
                                {"role": "system", "content": "Return ONLY a single valid JSON object. No markdown fences."},
                                {"role": "user", "content": prompt},
                            ],
                        },
                    )
                    r.raise_for_status()
                    raw = r.json()["choices"][0]["message"]["content"]
                elif name == "openrouter":
                    r = client.post(
                        "https://openrouter.ai/api/v1/chat/completions",
                        headers={"Authorization": f"Bearer {key}"},
                        json={
                            "model": "google/gemini-helium",
                            "max_tokens": 2200,
                            "messages": [{"role": "user", "content": prompt}],
                        },
                    )
                    r.raise_for_status()
                    raw = r.json()["choices"][0]["message"]["content"]
                elif name == "mistral":
                    r = client.post(
                        "https://api.mistral.ai/v1/chat/completions",
                        headers={"Authorization": f"Bearer {key}"},
                        json={
                            "model": "mistral-small-latest",
                            "messages": [{"role": "user", "content": prompt}],
                            "response_format": {"type": "json_object"},
                        },
                    )
                    r.raise_for_status()
                    raw = r.json()["choices"][0]["message"]["content"]
                else:
                    r = client.post(
                        "https://api.anthropic.com/v1/messages",
                        headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
                        json={
                            "model": "claude-3-5-haiku-latest",
                            "max_tokens": 2200,
                            "messages": [{"role": "user", "content": prompt}],
                        },
                    )
                    r.raise_for_status()
                    raw = r.json()["content"][0]["text"]

                m = re.search(r"\{.*\}", raw, re.DOTALL)
                if m:
                    parsed = json.loads(m.group(0))
                    if isinstance(parsed, dict) and "reply" in parsed:
                        return parsed, name
            except Exception:
                continue
    return None, "offline"


def _normalize_project(old_proj: dict[str, Any], new_proj: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    merged = copy.deepcopy(old_proj)
    # Copy safe top-level editable fields
    for k in ("title", "subtitle", "topic", "palette", "karaoke_style", "voice", "speed", "target_duration", "beats"):
        if k in new_proj and new_proj[k] is not None:
            merged[k] = new_proj[k]

    merged["id"] = old_proj.get("id", "reel_chat")
    if merged.get("palette") not in MOOD_PALETTES:
        merged["palette"] = old_proj.get("palette", "oled_obsidian")
    if merged.get("karaoke_style") not in VALID_KARAOKE:
        merged["karaoke_style"] = old_proj.get("karaoke_style", "pill")
    if merged.get("voice") not in VALID_VOICES:
        merged["voice"] = old_proj.get("voice", "hi-IN-MadhurNeural")
    try:
        merged["speed"] = max(0.8, min(1.3, float(merged.get("speed", 1.0))))
    except Exception:
        merged["speed"] = 1.0

    # Validate & re-sync beats
    old_beats = old_proj.get("beats", [])
    beats = merged.get("beats")
    if isinstance(beats, list) and beats:
        valid_engine_set = set(ALL_ENGINES)
        clean_beats: list[dict[str, Any]] = []
        cursor = 0.0
        for i, b in enumerate(beats):
            if not isinstance(b, dict):
                continue
            fallback_eng = old_beats[i]["engine"] if i < len(old_beats) else "vertical_stack"
            eng = b.get("engine") if b.get("engine") in valid_engine_set else fallback_eng
            dur = float(b.get("duration") or (float(b.get("end", 0)) - float(b.get("start", 0))) or 6.0)
            dur = max(2.0, min(30.0, dur))
            clean_b = {
                "id": b.get("id") or f"b{i+1}",
                "label": str(b.get("label") or f"0{i+1}. Beat"),
                "engine": eng,
                "duration": round(dur, 2),
                "start": round(cursor, 2),
                "end": round(cursor + dur, 2),
                "spoken_text": str(b.get("spoken_text") or "").strip(),
                "highlight_word": str(b.get("highlight_word") or "").strip(),
                "visual_goal": str(b.get("visual_goal") or "").strip(),
                "data": b.get("data") if isinstance(b.get("data"), dict) else {},
            }
            cursor += dur
            clean_beats.append(clean_b)
        if clean_beats:
            merged["beats"] = clean_beats
            merged["target_duration"] = round(cursor, 2)
    else:
        merged["beats"] = old_beats

    merged["full_script"] = " ".join(b.get("spoken_text", "") for b in merged.get("beats", [])).strip()

    audio_invalidated = (
        merged["full_script"] != (old_proj.get("full_script") or "").strip()
        or merged.get("voice") != old_proj.get("voice")
        or float(merged.get("speed", 1.0)) != float(old_proj.get("speed", 1.0))
    )
    if audio_invalidated:
        merged["words"] = []
        merged["audio_url"] = None

    return merged, audio_invalidated


def _smart_suggestions(project: dict[str, Any], message: str = "") -> list[str]:
    """Generate context-aware clickable follow-up suggestions from current project.json."""
    out: list[str] = []
    pal = str(project.get("palette", ""))
    ks = str(project.get("karaoke_style", "pill"))
    beats = project.get("beats", [])
    dur = float(project.get("target_duration", 30))
    is_dark = MOOD_PALETTES.get(pal, {}).get("mode") == "dark"

    if not is_dark:
        out.append("Palette OLED Dark कर")
    else:
        out.append("Bright color palette try कर")
    if ks == "pill":
        out.append("Karaoke neon कर")
    else:
        out.append("Karaoke glow कर")
    if len(beats) >= 2:
        out.append(f"Beat 2 ({beats[1].get('engine', '')}) बद्दल माहिती दे")
    if dur > 28:
        out.append("Duration 25s कर (Shorts fast)")
    else:
        out.append("Beat 1 hook अजून punchy कर")
    out.append("अजून काय सुधारणा करता येईल?")
    # Return top 4 unique concise chips
    seen: list[str] = []
    for s in out:
        if s not in seen:
            seen.append(s)
        if len(seen) == 4:
            break
    return seen


def _offline_fallback(project: dict[str, Any], message: str) -> dict[str, Any]:
    """Deterministic instant helper when no LLM key is reachable."""
    low = message.lower()
    updated = copy.deepcopy(project)
    changes: list[str] = []

    if any(k in low for k in ["summary", "sumary", "explain", "kay kelay", "काय केलं", "mahiti", "माहिती"]):
        beats = project.get("beats", [])
        bm = re.search(r"beat\s*(\d)", low)
        if bm and beats:
            idx = max(0, min(len(beats) - 1, int(bm.group(1)) - 1))
            b = beats[idx]
            return {
                "reply": (
                    f"🎬 **Beat {idx+1}: {b.get('label')}**\n"
                    f"• **Engine**: `{b.get('engine')}`\n"
                    f"• **Time**: `{b.get('start', 0)}s – {b.get('end', 0)}s` (`{b.get('duration', 0)}s`)\n"
                    f"• **Voice**: {b.get('spoken_text', '')}\n"
                    f"• **Visual Goal**: {b.get('visual_goal') or 'Dynamic animated stage'}"
                ),
                "action": "none",
                "changes": [],
                "suggestions": _smart_suggestions(project, message),
                "project": project,
                "audio_invalidated": False,
                "provider": "local_director",
            }
        lines = [
            f"📌 **{project.get('title', 'Reel')}** ({project.get('target_duration', 0):.0f}s • `{project.get('palette')}` • `{project.get('karaoke_style')}` karaoke)",
            f"• एकूण **{len(beats)} beats** आहेत:",
        ]
        for b in beats:
            lines.append(f"  - **{b.get('label')}** (`{b.get('engine')}`): {b.get('spoken_text', '')[:70]}")
        return {
            "reply": "\n".join(lines),
            "action": "none",
            "changes": [],
            "suggestions": _smart_suggestions(project, message),
            "project": project,
            "audio_invalidated": False,
            "provider": "local_director",
        }

    # Critique / Suggestions (actual analysis of current storyboard!)
    if any(k in low for k in ["sudharna", "सुधारणा", "suggest", "improve", "review", "critique", "kay kami"]):
        beats = project.get("beats", [])
        slide_engines = {"checklist_rules", "comparison_matrix", "json_tree", "quote_myth"}
        tips: list[str] = []
        for i, b in enumerate(beats):
            if b.get("engine") in slide_engines:
                tips.append(f"• **Beat {i+1}** मध्ये `{b.get('engine')}` (static slide) आहे — याऐवजी animated visual simulator वापरा.")
        if float(project.get("target_duration", 30)) > 40:
            tips.append("• व्हिडिओ 40s पेक्षा मोठा आहे — Reels/Shorts retention साठी `30s` करा.")
        if project.get("karaoke_style") == "pill":
            tips.append("• जास्त energy साठी `karaoke neon` किंवा `karaoke glow` try करा.")
        if not tips:
            tips.append("• Storyboard छान balanced आहे! Visual punch वाढवण्यासाठी Beat 1 hook अजून crisp किंवा `OLED dark` palette try करू शकता.")
        return {
            "reply": "🔍 **AI Director Review:**\n" + "\n".join(tips),
            "action": "none",
            "changes": [],
            "suggestions": _smart_suggestions(project, message),
            "project": project,
            "audio_invalidated": False,
            "provider": "local_director",
        }

    # Exact palette match by key/name first, then dark/color shortcuts
    pal_changed = False
    for pk, pv in MOOD_PALETTES.items():
        if pk in low or pv.get("name", "").lower() in low:
            updated["palette"] = pk
            changes.append(f"Palette → `{pk}`")
            pal_changed = True
            break
    if not pal_changed:
        if "dark" in low or "oled" in low or "black" in low:
            dark_keys = [k for k, v in MOOD_PALETTES.items() if v.get("mode") == "dark"]
            new_pal = "oled_obsidian" if project.get("palette") != "oled_obsidian" else (dark_keys[1] if len(dark_keys) > 1 else "midnight_carbon")
            updated["palette"] = new_pal
            changes.append(f"Palette → `{new_pal}` (OLED Dark)")
        elif "color" in low or "colour" in low or "bright" in low:
            updated["palette"] = "ocean_teal" if project.get("palette") != "ocean_teal" else "cyber_lavender"
            changes.append(f"Palette → `{updated['palette']}`")

    for ks in VALID_KARAOKE:
        if ks in low:
            updated["karaoke_style"] = ks
            changes.append(f"Karaoke style → `{ks}`")
            break

    # Voice & speed controls
    for v_kw, v_id in [("madhur", "hi-IN-MadhurNeural"), ("swara", "hi-IN-SwaraNeural"), ("prabhat", "en-IN-PrabhatNeural"), ("neerja", "en-IN-NeerjaNeural")]:
        if v_kw in low:
            updated["voice"] = v_id
            changes.append(f"Voice → `{v_id}`")
            break
    spd_m = re.search(r"(0\.9|1\.0|1\.1|1\.2|1\.3)", low)
    if spd_m:
        updated["speed"] = float(spd_m.group(1))
        changes.append(f"Voice speed → `{updated['speed']}×`")
    elif "fast" in low and "duration" not in low:
        updated["speed"] = min(1.2, round(float(updated.get("speed", 1.0)) + 0.1, 1))
        changes.append(f"Voice speed → `{updated['speed']}×` (faster)")
    elif "slow" in low:
        updated["speed"] = max(0.9, round(float(updated.get("speed", 1.0)) - 0.1, 1))
        changes.append(f"Voice speed → `{updated['speed']}×` (slower)")

    # Title / subtitle edits
    t_m = re.search(r"title\s*[:=\-]?\s*[\"']([^\"']+)[\"']", message, re.IGNORECASE)
    if t_m:
        updated["title"] = t_m.group(1).strip()
        changes.append(f"Title → `{updated['title']}`")

    # Punchier Beat 1 hook (handles built-in suggestion chip!)
    if "hook" in low and any(k in low for k in ["punchy", "catchy", "strong", "better", "improve", "viral", "kar"]):
        beats = updated.get("beats", [])
        if beats:
            topic_name = updated.get("title") or updated.get("topic") or "this concept"
            beats[0]["spoken_text"] = f"Ruko! 90 percent engineers {topic_name} mein yeh ek galti karte hain — dekho live!"
            beats[0]["highlight_word"] = "90 percent"
            changes.append(f"Beat 1 hook rewritten punchier for `{topic_name}`")

    # Delete a beat
    del_m = re.search(r"(?:delete|remove|hatao|काढ)\s*beat\s*(\d)|beat\s*(\d)\s*(?:delete|remove|hatao|काढ)", low)
    if del_m and len(updated.get("beats", [])) > 1:
        b_num = int(del_m.group(1) or del_m.group(2))
        if 1 <= b_num <= len(updated["beats"]):
            removed = updated["beats"].pop(b_num - 1)
            changes.append(f"Deleted Beat {b_num} (`{removed.get('label')}`)")

    # Add a beat
    if any(k in low for k in ["add beat", "new beat", "naya beat", "ajun ek beat", "नवीन beat"]):
        beats = updated.setdefault("beats", [])
        n = len(beats) + 1
        beats.append({
            "id": f"b{n}", "label": f"0{n}. Key Takeaway", "engine": "bank_safety_shield",
            "duration": 6.0,
            "spoken_text": f"Yeh 3 golden rules yaad rakho aur {updated.get('title', 'is concept')} ko production mein safe use karo!",
            "highlight_word": "3 golden rules",
            "visual_goal": "3-layer visual recap cards",
            "data": {"tag": "KEY TAKEAWAY", "start_label": updated.get("title", "Quick Recap")},
        })
        changes.append(f"Added Beat {n} (`Key Takeaway`)")

    dur_m = re.search(r"(\d{2})\s*(s|sec|second)", low)
    if dur_m:
        target = max(15, min(90, int(dur_m.group(1))))
        beats = updated.get("beats", [])
        old_total = sum(float(b.get("duration", 1)) for b in beats) or 1.0
        for b in beats:
            b["duration"] = round(float(b.get("duration", 1)) * (target / old_total), 2)
        changes.append(f"Total duration → `{target}s` (all beats re-synced)")

    # Direct engine swap if user mentions ANY of our 90 core engines
    for eng in CORE_ENGINES:
        if eng in low:
            beat_m = re.search(r"beat\s*(\d)", low)
            idx = max(0, min(len(updated.get("beats", [])) - 1, int(beat_m.group(1)) - 1)) if beat_m else 0
            if updated.get("beats"):
                updated["beats"][idx]["engine"] = eng
                changes.append(f"Beat {idx+1} engine → `{eng}`")
            break

    if changes:
        norm, inv = _normalize_project(project, updated)
        return {
            "reply": "✓ खालील बदल थेट तुमच्या व्हिडिओ storyboard मध्ये केले आहेत (Live 9:16 Stage updated!):\n" + "\n".join(f"• {c}" for c in changes),
            "action": "update",
            "changes": changes,
            "suggestions": _smart_suggestions(norm, message),
            "project": norm,
            "audio_invalidated": inv,
            "provider": "local_director",
        }

    return {
        "reply": (
            "सध्या offline Local Director चालू आहे. तुम्ही हे commands थेट वापरू शकता:\n"
            "• `summary de`\n"
            "• `OLED dark kar` / `color palette kar`\n"
            "• `duration 25s kar`\n"
            "• `karaoke glow / bounce / neon / mint / sticker`\n"
            "• `Beat 2 madhe kafka_partitions lav`\n"
            "(Deep script rewrite व custom data edits साठी `.env` / Streamlit Secrets मध्ये API key set करा.)"
        ),
        "action": "none",
        "changes": [],
        "suggestions": _smart_suggestions(project, message),
        "project": project,
        "audio_invalidated": False,
        "provider": "local_director",
    }


def run_director_chat(
    project: dict[str, Any],
    message: str,
    chat_history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Handle one conversational turn with the AI Director."""
    msg = (message or "").strip()
    if not msg:
        return {
            "reply": "कृपया तुमचा प्रश्न किंवा बदल सांगा.",
            "action": "none",
            "changes": [],
            "project": project,
            "audio_invalidated": False,
            "provider": "local_director",
        }

    recent_turns = (chat_history or [])[-6:]
    hist_txt = "\n".join(f"{t.get('role', 'user').upper()}: {t.get('content', '')[:260]}" for t in recent_turns)

    dark_palettes = [k for k, v in MOOD_PALETTES.items() if v.get("mode") == "dark"]
    color_palettes = [k for k, v in MOOD_PALETTES.items() if v.get("mode", "color") != "dark"]

    prompt = f"""You are the AI Video Director inside MangeshDataAI ClayReel Studio (vertical 9:16 tech reels).
Speak concisely in friendly Marathi/Hinglish (matching the user's language).
NEVER output raw Python/HTML/JS code to the user.

Current project.json:
{json.dumps(project, ensure_ascii=False)}

Recent chat:
{hist_txt or "(none)"}

User message:
{msg}

Available dark palettes: {", ".join(dark_palettes)}
Available color palettes: {", ".join(color_palettes[:12])}
Available karaoke styles: {", ".join(sorted(VALID_KARAOKE))}
Available voices: {", ".join(sorted(VALID_VOICES))}
Core visual engines: {", ".join(CORE_ENGINES_SAMPLE)}

INSTRUCTIONS:
- If the user asks for a SUMMARY, EXPLANATION, REVIEW, CRITIQUE, or SUGGESTION without asking to edit the reel:
  set "action": "none", leave "project": null, and give a crisp, insightful answer in "reply".
- If the user asks to CHANGE, IMPROVE, REWRITE, ADD, DELETE, REORDER, SWAP ENGINE, CHANGE PALETTE/DURATION/KARAOKE/VOICE, or APPLY a suggestion:
  set "action": "update", list every real change in "changes", and return the COMPLETE updated project JSON in "project".
  Preserve beat "data" schemas so the stage renders richly (never leave "data": {{}}).

Return ONLY valid JSON:
{{
  "reply": "Short Marathi/Hinglish response",
  "action": "none" or "update",
  "changes": ["exact change 1", "..."],
  "suggestions": ["3 to 4 short clickable Marathi/Hinglish next-step chips the user can click, e.g. 'Beat 2 ला kafka_partitions लाव', 'या reel बद्दल माहिती दे', 'Hook अजून catchy कर'"],
  "project": null or {{ ...full updated project object... }}
}}
"""

    parsed, provider = _call_llm_json(prompt)
    if not parsed:
        return _offline_fallback(project, msg)

    action = parsed.get("action", "none")
    reply = str(parsed.get("reply") or "Done!").strip()
    changes = [str(c) for c in (parsed.get("changes") or []) if c]
    raw_sug = [str(s).strip() for s in (parsed.get("suggestions") or []) if str(s).strip()]
    new_proj_raw = parsed.get("project")

    if action == "update" and isinstance(new_proj_raw, dict):
        norm_proj, audio_inv = _normalize_project(project, new_proj_raw)
        return {
            "reply": reply,
            "action": "update",
            "changes": changes,
            "suggestions": raw_sug[:4] if raw_sug else _smart_suggestions(norm_proj, msg),
            "project": norm_proj,
            "audio_invalidated": audio_inv,
            "provider": provider,
        }

    return {
        "reply": reply,
        "action": "none",
        "changes": [],
        "suggestions": raw_sug[:4] if raw_sug else _smart_suggestions(project, msg),
        "project": project,
        "audio_invalidated": False,
        "provider": provider,
    }
