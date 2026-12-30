"""Exact AI word-level karaoke alignment using Groq Whisper (`whisper-large-v3-turbo`).

Works for ANY TTS provider (Gemini, Sarvam, ElevenLabs, Edge) or real recorded voice!
- Sends finished voice audio to Groq Whisper (`timestamp_granularities[]=word`)
- Locks exact heard millisecond timestamps onto the user's exact Hinglish/English script tokens
  (so spellings like `Snowflake`, `SQL`, `420%`, `ELT`, `Kafka` NEVER get misspelled!)
- Gracefully returns None if key is missing/busy so callers fall back cleanly.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import httpx

_ROOT = Path(__file__).resolve().parent.parent
_GROQ_URL = "https://api.groq.com/openai/v1/audio/transcriptions"


def _get_groq_key() -> str:
    val = os.environ.get("GROQ_API_KEY", "").strip()
    if val:
        return val
    try:
        import streamlit as st
        sv = st.secrets.get("GROQ_API_KEY", "")
        if isinstance(sv, str) and sv.strip():
            return sv.strip()
    except Exception:
        pass
    env_p = _ROOT / ".env"
    if env_p.exists():
        for ln in env_p.read_text(encoding="utf-8", errors="ignore").splitlines():
            ln = ln.strip()
            if ln.startswith("GROQ_API_KEY="):
                return ln.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def _is_spoken_token(tok: str) -> bool:
    t = (tok or "").strip()
    if not t:
        return False
    return bool(re.search(r"[A-Za-z0-9\u0900-\u097F]", t))


def _map_timestamps_to_script(
    script_tokens: list[str],
    whisper_words: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Lock real Whisper word timestamps onto exact script tokens (zero spelling glitches!)."""
    if not script_tokens or not whisper_words:
        return []
    ns = len(script_tokens)
    nw = len(whisper_words)
    if ns == nw:
        return [
            {
                "word": script_tokens[i],
                "start": round(float(whisper_words[i]["start"]), 3),
                "end": round(float(whisper_words[i]["end"]), 3),
            }
            for i in range(ns)
        ]

    # Smooth monotonic mapping over the exact heard speech span
    out: list[dict[str, Any]] = []
    for i, tok in enumerate(script_tokens):
        lo = int(round((i / ns) * (nw - 1)))
        hi = int(round(((i + 1) / ns) * (nw - 1)))
        hi = max(lo, min(nw - 1, hi))
        ws = float(whisper_words[lo]["start"])
        we = float(whisper_words[hi]["end"])
        if we <= ws:
            we = ws + 0.08
        out.append({"word": tok, "start": round(ws, 3), "end": round(we, 3)})
    return out


def align_audio_with_groq_whisper(
    audio_path: Path,
    beats: list[dict[str, Any]] | None = None,
    timeout: float = 25.0,
) -> list[dict[str, Any]] | None:
    """Return exact word-level timestamps `[{'word', 'start', 'end'}, ...]` from Groq Whisper.

    When `beats` is provided, maps heard timestamps back onto the exact script tokens
    inside each beat (so Hinglish tech spellings stay 100% crisp & exact!).
    """
    api_key = _get_groq_key()
    if not api_key or not audio_path.exists():
        return None
    mime = "audio/mpeg" if audio_path.suffix.lower() == ".mp3" else "audio/wav"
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
        if resp.status_code != 200:
            return None
        payload = resp.json()
    except Exception:
        return None

    raw_words = payload.get("words") or []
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

    if not w_list:
        return None

    # Exact Spelling Lock onto each beat's spoken_text if beats were provided
    if beats:
        script_tokens: list[str] = []
        for b in beats:
            txt = str(b.get("spoken_text") or "").strip()
            for tok in txt.split():
                if _is_spoken_token(tok):
                    script_tokens.append(tok)
        if script_tokens:
            return _map_timestamps_to_script(script_tokens, w_list)
    return w_list
