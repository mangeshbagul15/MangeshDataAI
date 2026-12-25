"""Edge-TTS voiceover generator with word-level Karaoke timestamps & retries."""
from __future__ import annotations

import asyncio
import re
from pathlib import Path
from typing import Any

import edge_tts


_TECH_PHRASE_MAP: list[tuple[str, str]] = [
    (r"\bROW_NUMBER\s*\(\s*\)", "row number"),
    (r"\bROW_NUMBER\b", "row number"),
    (r"\bDENSE_RANK\s*\(\s*\)", "dense rank"),
    (r"\bDENSE_RANK\b", "dense rank"),
    (r"\bRANK\s*\(\s*\)", "rank"),
    (r"\bOVER\s*\(\s*\)", "over"),
    (r"\bO\s*\(\s*log\s*n\s*\)", "O log n"),
    (r"\bDESC\b", "descending"),
    (r"\bASC\b", "ascending"),
    (r"\bT\+0\b", "T plus zero"),
    (r"\bSLAs?\b", "S L A"),
    (r"\bRBAC\b", "R B A C"),
    (r"\bRLS\b", "row level security"),
    (r"\bCBS\b", "core banking"),
    (r"\bUTR\b", "U T R"),
    (r"\bCDC\b", "C D C"),
    (r"\bSCD\b", "S C D"),
    (r"\bELT\b", "E L T"),
    (r"\bETL\b", "E T L"),
    (r"\bCSV\b", "C S V"),
    (r"\bAPI\b", "A P I"),
    (r"\bAPIs\b", "A P I s"),
    (r"\bDB\b", "database"),
    (r"\bDWH\b", "data warehouse"),
    (r"\bPII\b", "P I I"),
    (r"\bIAM\b", "I A M"),
    (r"\bVPC\b", "V P C"),
    (r"\bNAT\b", "nat"),
    (r"\bJSON\b", "jason"),
    (r"\bJSONB\b", "jason B"),
    (r"\bOOM\b", "out of memory"),
    (r"\bSQL\b", "sequel"),
    (r"\bSMJ\b", "sort merge join"),
]


def _normalize_for_speech(text: str, voice: str = "hi-IN-MadhurNeural") -> str:
    """Convert raw technical symbols/SQL tokens into natural spoken words for TTS.

    Original text stays untouched for Karaoke & SRT display.
    """
    is_hi = voice.lower().startswith("hi-")
    s = text

    # Currency formatting (natural Hindi/Indian phrasing)
    def _rupee_k(m: re.Match) -> str:
        num = m.group(1)
        return f"{num} hazaar rupaye" if is_hi else f"{num} thousand rupees"

    def _rupee_plain(m: re.Match) -> str:
        num = m.group(1).replace(",", "")
        return f"{num} rupaye" if is_hi else f"{num} rupees"

    s = re.sub(r"₹\s*(\d+(?:\.\d+)?)\s*[Kk]\b", _rupee_k, s)
    s = re.sub(r"₹\s*([\d,]+)", _rupee_plain, s)

    # Known tech terms
    for pat, repl in _TECH_PHRASE_MAP:
        s = re.sub(pat, repl, s)

    # Operators & punctuation
    s = s.replace("—", ", ").replace("–", ", ").replace("•", ", ")
    s = s.replace("→", " se " if is_hi else " to ")
    s = s.replace("==", " equals ").replace("!=", " not equal ")
    s = s.replace("<=", " less than ").replace(">=", " greater than ")
    s = re.sub(r"[✓✔✕✖✗🚨⚡🔒🛡️🔑⚖️🏦📱🧊🔺📄]+", " ", s)
    s = re.sub(r"\(\s*\)", "", s)
    s = re.sub(r"(?<=\w)_(?=\w)", " ", s)
    s = re.sub(r"\s+,\s+", ", ", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s


def _remap_timings_to_display_words(
    display_text: str,
    spoken_timings: list[dict[str, Any]],
    total_duration: float,
) -> list[dict[str, Any]]:
    """Keep crisp original display tokens on Karaoke while anchored to exact TTS timings."""
    disp_words = [w for w in display_text.split() if w.strip()]
    if not disp_words:
        return spoken_timings
    if not spoken_timings:
        step = total_duration / len(disp_words)
        return [
            {"word": w, "start": round(i * step, 3), "end": round((i + 1) * step, 3)}
            for i, w in enumerate(disp_words)
        ]

    n_disp = len(disp_words)
    n_spk = len(spoken_timings)
    remapped: list[dict[str, Any]] = []
    for i, dw in enumerate(disp_words):
        s_idx = min(n_spk - 1, int(round(i * (n_spk - 1) / max(1, n_disp - 1)))) if n_disp > 1 else 0
        e_idx = min(n_spk - 1, int(round((i + 1) * n_spk / n_disp)) - 1)
        e_idx = max(s_idx, e_idx)
        st = float(spoken_timings[s_idx]["start"])
        en = float(spoken_timings[e_idx]["end"])
        if remapped and st < remapped[-1]["start"]:
            st = remapped[-1]["end"]
        en = max(en, st + 0.08)
        remapped.append({"word": dw, "start": round(st, 3), "end": round(en, 3)})
    return remapped


def _speed_to_rate(speed: float) -> str:
    pct = round((float(speed) - 1.0) * 100)
    return f"+{pct}%" if pct >= 0 else f"{pct}%"


async def _try_stream(text: str, voice: str, rate: str) -> tuple[bytes, list[dict[str, Any]]]:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    word_timings: list[dict[str, Any]] = []
    audio_bytes = bytearray()

    async for chunk in communicate.stream():
        ctype = chunk.get("type")
        if ctype == "audio":
            audio_bytes.extend(chunk["data"])
        elif ctype == "WordBoundary":
            start = chunk["offset"] / 10_000_000.0
            dur = chunk["duration"] / 10_000_000.0
            word_timings.append({
                "word": chunk["text"],
                "start": round(start, 3),
                "end": round(start + max(dur, 0.08), 3),
            })

    return bytes(audio_bytes), word_timings


async def generate_tts_async(
    text: str,
    out_mp3: Path,
    voice: str = "hi-IN-MadhurNeural",
    speed: float = 1.0,
) -> dict[str, Any]:
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    rate = _speed_to_rate(speed)
    spoken_text = _normalize_for_speech(text, voice=voice)

    candidates = [voice]
    for fallback in ("hi-IN-SwaraNeural", "en-IN-PrabhatNeural"):
        if fallback not in candidates:
            candidates.append(fallback)

    audio_bytes = b""
    raw_timings: list[dict[str, Any]] = []
    used_voice = voice
    last_err: Exception | None = None

    for v in candidates:
        for attempt in range(2):
            try:
                audio_bytes, raw_timings = await _try_stream(spoken_text, v, rate)
                if audio_bytes:
                    used_voice = v
                    break
            except Exception as e:
                last_err = e
                await asyncio.sleep(0.4)
        if audio_bytes:
            break

    if not audio_bytes:
        raise RuntimeError(f"Edge-TTS failed across {candidates}: {last_err}")

    out_mp3.write_bytes(audio_bytes)

    words = [w for w in text.split() if w.strip()]
    if raw_timings:
        total_duration = max(raw_timings[-1]["end"] + 0.35, 1.0)
    else:
        total_duration = max(len(words) / (2.7 * max(speed, 0.5)), 2.5)
    word_timings = _remap_timings_to_display_words(text, raw_timings, total_duration)

    return {
        "audio_path": str(out_mp3),
        "voice": used_voice,
        "speed": speed,
        "duration": round(total_duration, 3),
        "spoken_text": spoken_text,
        "words": word_timings,
    }


def generate_tts(
    text: str,
    out_mp3: Path,
    voice: str = "hi-IN-MadhurNeural",
    speed: float = 1.0,
) -> dict[str, Any]:
    return asyncio.run(generate_tts_async(text, out_mp3, voice, speed))


def align_beats_to_words(project: dict[str, Any]) -> dict[str, Any]:
    """Align every beat's start/end/duration to the EXACT Edge-TTS WordBoundary timestamps.

    Fixes audio-visual drift caused by proportional duration scaling.
    Contiguous beats guarantee zero gaps and beat-accurate transition whoosh SFX.
    """
    beats = project.get("beats") or []
    words = project.get("words") or []
    if not beats or not words:
        return project

    counts = [max(1, len([w for w in (b.get("spoken_text") or "").split() if w.strip()])) for b in beats]
    total_text_words = sum(counts)
    total_tts_words = len(words)
    total_dur = max(float(project.get("target_duration") or 0), float(words[-1].get("end", 0)) + 0.25)

    # Map cumulative beat word counts proportionally onto Edge-TTS word indices
    # (exact 1:1 when counts match, smooth fallback if TTS splits/merges tokens)
    cum = 0
    boundaries: list[float] = [0.0]
    for i, c in enumerate(counts[:-1]):
        cum += c
        if total_text_words == total_tts_words:
            idx = min(cum, total_tts_words - 1)
        else:
            idx = min(max(1, int(round(cum * total_tts_words / max(1, total_text_words)))), total_tts_words - 1)
        # Switch visual right at the start of the NEXT beat's first spoken word
        next_start = float(words[idx].get("start", boundaries[-1] + 0.5))
        prev_end = float(words[max(0, idx - 1)].get("end", next_start))
        # Midpoint inside the natural pause between sentences (ultra-crisp on beat!)
        cut = round((prev_end + next_start) / 2.0, 3) if next_start >= prev_end else round(next_start, 3)
        boundaries.append(max(boundaries[-1] + 0.4, min(cut, total_dur - 0.4)))
    boundaries.append(round(total_dur, 3))

    for i, b in enumerate(beats):
        b["start"] = round(boundaries[i], 2)
        b["end"] = round(boundaries[i + 1], 2)
        b["duration"] = round(max(0.4, b["end"] - b["start"]), 2)

    project["target_duration"] = round(total_dur, 2)
    return project
