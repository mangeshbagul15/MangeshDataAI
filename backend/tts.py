"""Edge-TTS voiceover generator with word-level Karaoke timestamps."""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import edge_tts


def _speed_to_rate(speed: float) -> str:
    pct = round((float(speed) - 1.0) * 100)
    return f"+{pct}%" if pct >= 0 else f"{pct}%"


async def generate_tts_async(
    text: str,
    out_mp3: Path,
    voice: str = "hi-IN-MadhurNeural",
    speed: float = 1.0,
) -> dict[str, Any]:
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    rate = _speed_to_rate(speed)
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)

    word_timings: list[dict[str, Any]] = []
    audio_bytes = bytearray()

    async for chunk in communicate.stream():
        ctype = chunk.get("type")
        if ctype == "audio":
            audio_bytes.extend(chunk["data"])
        elif ctype == "WordBoundary":
            # offset & duration are in 100-nanosecond ticks
            start = chunk["offset"] / 10_000_000.0
            dur = chunk["duration"] / 10_000_000.0
            word_timings.append({
                "word": chunk["text"],
                "start": round(start, 3),
                "end": round(start + max(dur, 0.08), 3),
            })

    out_mp3.write_bytes(bytes(audio_bytes))

    # Fallback duration estimation if WordBoundary wasn't emitted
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
        "voice": voice,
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
