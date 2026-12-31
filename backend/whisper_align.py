"""Exact AI word-level karaoke alignment with 2-provider smart fallback:
1. Primary: Groq Whisper (`whisper-large-v3-turbo`) — millisecond exact, ~2-3s FREE
2. Backup:  Gemini Audio (`gemini-flash-latest` multi-key rotation) — listens natively to MP3/WAV
3. Caller fallback: `Auto (Speed + Voice Sync)` if both APIs are offline/busy

Locks exact heard millisecond timestamps onto the user's exact Hinglish/English script tokens
so spellings like `Snowflake`, `SQL`, `420%`, `ELT`, `Kafka` NEVER get misspelled!
"""
from __future__ import annotations

import base64
import difflib
import json
import os
import re
from pathlib import Path
from typing import Any, Callable

import httpx

_ROOT = Path(__file__).resolve().parent.parent
_GROQ_URL = "https://api.groq.com/openai/v1/audio/transcriptions"


def _collect_keys(prefix: str) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    names = [prefix] + [f"{prefix}_{i}" for i in range(1, 20)]

    def _add(v: str) -> None:
        vv = (v or "").strip().strip('"').strip("'")
        if vv and vv not in seen:
            seen.add(vv)
            found.append(vv)

    for nm in names:
        _add(os.environ.get(nm, ""))
    try:
        import streamlit as st
        for nm in names:
            sv = st.secrets.get(nm, "")
            if isinstance(sv, str):
                _add(sv)
    except Exception:
        pass
    env_p = _ROOT / ".env"
    if env_p.exists():
        for ln in env_p.read_text(encoding="utf-8", errors="ignore").splitlines():
            ln = ln.strip()
            if not ln or ln.startswith("#") or "=" not in ln:
                continue
            k, v = ln.split("=", 1)
            if k.strip() in names:
                _add(v)
    return found


def _get_groq_key() -> str:
    keys = _collect_keys("GROQ_API_KEY")
    return keys[0] if keys else ""


def _is_spoken_token(tok: str) -> bool:
    t = (tok or "").strip()
    if not t:
        return False
    return bool(re.search(r"[A-Za-z0-9\u0900-\u097F]", t))


def _norm_tok(tok: str) -> str:
    return re.sub(r"[^a-z0-9\u0900-\u097f]+", "", (tok or "").lower())


def _map_timestamps_to_script(
    script_tokens: list[str],
    whisper_words: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Lock real heard word timestamps onto exact script tokens (zero spelling glitches, zero global drift!).

    Uses SequenceMatcher anchor alignment when `len(script_tokens) != len(whisper_words)` so a single
    split token (e.g. `100GB` -> `100` `GB`) or missed filler word only adjusts locally instead of
    shifting every beat across the whole video.
    """
    if not script_tokens or not whisper_words:
        return []
    ns = len(script_tokens)
    nw = len(whisper_words)
    if ns == nw:
        return [
            {
                "word": script_tokens[i],
                "start": round(float(whisper_words[i]["start"]), 3),
                "end": round(max(float(whisper_words[i]["start"]) + 0.04, float(whisper_words[i]["end"])), 3),
            }
            for i in range(ns)
        ]

    s_norm = [_norm_tok(t) for t in script_tokens]
    w_norm = [_norm_tok(str(w.get("word") or "")) for w in whisper_words]
    matcher = difflib.SequenceMatcher(None, s_norm, w_norm, autojunk=False)
    anchors: list[tuple[float, float] | None] = [None] * ns

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                ww = whisper_words[j1 + k]
                ws = float(ww["start"])
                we = max(ws + 0.04, float(ww["end"]))
                anchors[i1 + k] = (ws, we)
        elif tag == "replace" and (i2 - i1) > 0 and (j2 - j1) > 0:
            # Map only this local mismatched span onto its exact local heard span
            span_s = float(whisper_words[j1]["start"])
            span_e = max(span_s + 0.06, float(whisper_words[j2 - 1]["end"]))
            cnt = i2 - i1
            step = (span_e - span_s) / cnt
            for k in range(cnt):
                ws = span_s + k * step
                we = max(ws + 0.04, span_s + (k + 1) * step)
                anchors[i1 + k] = (ws, we)

    # Fill any remaining unanchored (insert/delete) tokens smoothly between nearest real anchors
    t_first = float(whisper_words[0]["start"])
    t_last = max(t_first + 0.08, float(whisper_words[-1]["end"]))
    idx = 0
    while idx < ns:
        if anchors[idx] is not None:
            idx += 1
            continue
        gap_start = idx
        while idx < ns and anchors[idx] is None:
            idx += 1
        gap_end = idx
        left_t = anchors[gap_start - 1][1] if gap_start > 0 and anchors[gap_start - 1] is not None else t_first
        right_t = anchors[gap_end][0] if gap_end < ns and anchors[gap_end] is not None else t_last
        if right_t <= left_t:
            right_t = left_t + 0.08 * (gap_end - gap_start)
        step = (right_t - left_t) / (gap_end - gap_start)
        for k, pos in enumerate(range(gap_start, gap_end)):
            ws = left_t + k * step
            we = max(ws + 0.04, left_t + (k + 1) * step)
            anchors[pos] = (ws, we)

    out: list[dict[str, Any]] = []
    for i, tok in enumerate(script_tokens):
        ws, we = anchors[i] or (t_first, t_first + 0.08)
        out.append({"word": tok, "start": round(ws, 3), "end": round(max(ws + 0.04, we), 3)})
    return out


def _align_with_gemini_audio(
    audio_path: Path,
    script_tokens: list[str],
    timeout: float = 35.0,
    on_status: Callable[[str], None] | None = None,
) -> list[dict[str, Any]] | None:
    """Tier 2 backup: ask Gemini (multi-key rotation) to return word-level start/end timestamps."""
    keys = _collect_keys("GEMINI_API_KEY")
    if not keys or not audio_path.exists():
        return None
    mime = "audio/mpeg" if audio_path.suffix.lower() == ".mp3" else "audio/wav"
    audio_b64 = base64.b64encode(audio_path.read_bytes()).decode("ascii")
    script_hint = " ".join(script_tokens) if script_tokens else ""
    prompt = (
        "Listen carefully to this audio and output ONLY a valid JSON array of objects "
        'with exact spoken timestamps: [{"word":"...","start":0.00,"end":0.32}, ...]. '
        "Times must be in seconds (floats), strictly monotonic. No markdown, no extra text."
        + (f"\nExact script words to align against: {script_hint}" if script_hint else "")
    )
    body = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": mime, "data": audio_b64}},
                ]
            }
        ],
        "generationConfig": {"temperature": 0.0, "maxOutputTokens": 4096},
    }
    for key in keys:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent?key={key}"
        try:
            with httpx.Client(timeout=timeout) as client:
                resp = client.post(url, json=body)
            if resp.status_code != 200:
                continue
            data = resp.json()
            cands = data.get("candidates") or []
            if not cands:
                continue
            parts = ((cands[0].get("content") or {}).get("parts")) or []
            txt = "".join(str(p.get("text") or "") for p in parts).strip()
            txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt, flags=re.I).strip()
            arr = json.loads(txt)
            if not isinstance(arr, list) or not arr:
                continue
            parsed: list[dict[str, Any]] = []
            for item in arr:
                if not isinstance(item, dict):
                    continue
                w = str(item.get("word") or "").strip()
                if not w:
                    continue
                ws = float(item.get("start", 0.0))
                we = float(item.get("end", ws + 0.08))
                parsed.append({"word": w, "start": max(0.0, ws), "end": max(ws + 0.04, we)})
            if parsed:
                if on_status:
                    on_status(f"🛟 Backup Gemini Audio aligned {len(parsed)} words")
                return _map_timestamps_to_script(script_tokens, parsed) if script_tokens else parsed
        except Exception:
            continue
    if on_status:
        on_status("⚠ Groq & Gemini Audio unavailable — using Auto (Speed + Voice Sync) fallback")
    return None


def align_audio_with_groq_whisper(
    audio_path: Path,
    beats: list[dict[str, Any]] | None = None,
    timeout: float = 25.0,
    on_status: Callable[[str], None] | None = None,
) -> list[dict[str, Any]] | None:
    """Return exact word-level timestamps `[{'word', 'start', 'end'}, ...]`.

    Chain: Groq Whisper (`whisper-large-v3-turbo`, multi-key rotation)
           -> Gemini Audio multi-key backup -> None (caller uses local Auto fallback).
    When `beats` is provided, locks timestamps onto the exact Hinglish/English script tokens.
    """
    if not audio_path.exists():
        return None

    script_tokens: list[str] = []
    if beats:
        for b in beats:
            txt = str(b.get("spoken_text") or "").strip()
            for tok in txt.split():
                if _is_spoken_token(tok):
                    script_tokens.append(tok)

    # Tier 1: Groq Whisper (fastest & millisecond exact, rotates across all GROQ_API_KEY* keys)
    groq_keys = _collect_keys("GROQ_API_KEY")
    mime = "audio/mpeg" if audio_path.suffix.lower() == ".mp3" else "audio/wav"
    for idx, api_key in enumerate(groq_keys):
        try:
            with open(audio_path, "rb") as fh, httpx.Client(timeout=timeout) as client:
                resp = client.post(
                    _GROQ_URL,
                    headers={"Authorization": f"Bearer {api_key}"},
                    files={"file": (audio_path.name, fh, mime)},
                    data={
                        "model": "whisper-large-v3-turbo",
                        "response_format": "verbose_json",
                        "timestamp_granularities[]": "word",
                        "temperature": "0",
                    },
                )
            if resp.status_code == 200:
                raw_words = (resp.json() or {}).get("words") or []
                w_list: list[dict[str, Any]] = []
                for rw in raw_words:
                    txt = str(rw.get("word") or "").strip()
                    if not txt:
                        continue
                    try:
                        ws = float(rw.get("start", 0.0))
                        we = float(rw.get("end", ws + 0.06))
                    except Exception:
                        continue
                    w_list.append({"word": txt, "start": ws, "end": max(ws + 0.04, we)})
                if w_list:
                    if on_status:
                        tag = f"key #{idx + 1}" if len(groq_keys) > 1 else "primary"
                        on_status(f"⚡ Groq Whisper ({tag}) aligned {len(w_list)} words")
                    return _map_timestamps_to_script(script_tokens, w_list) if script_tokens else w_list
        except Exception:
            continue

    # Tier 2: Gemini Audio backup (multi-key rotation!)
    if on_status:
        on_status("🔄 Groq Whisper busy/unavailable — switching to Gemini Audio backup...")
    return _align_with_gemini_audio(audio_path, script_tokens, on_status=on_status)
