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
