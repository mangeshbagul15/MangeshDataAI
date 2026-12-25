"""Edge-TTS voiceover generator with word-level Karaoke timestamps & retries."""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import edge_tts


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

    candidates = [voice]
    for fallback in ("hi-IN-SwaraNeural", "en-IN-PrabhatNeural"):
        if fallback not in candidates:
            candidates.append(fallback)

    audio_bytes = b""
    word_timings: list[dict[str, Any]] = []
    used_voice = voice
    last_err: Exception | None = None

    for v in candidates:
        for attempt in range(2):
            try:
                audio_bytes, word_timings = await _try_stream(text, v, rate)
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
    if word_timings:
        total_duration = max(word_timings[-1]["end"] + 0.35, 1.0)
    else:
        total_duration = max(len(words) / (2.7 * max(speed, 0.5)), 2.5)
        step = total_duration / max(len(words), 1)
        for i, w in enumerate(words):
            word_timings.append({
                "word": w,
                "start": round(i * step, 3),
                "end": round((i + 1) * step, 3),
            })

    return {
        "audio_path": str(out_mp3),
        "voice": used_voice,
        "speed": speed,
        "duration": round(total_duration, 3),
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
