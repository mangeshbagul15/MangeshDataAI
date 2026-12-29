"""Dynamic Real-Time TTS Quota & Key Health Tracker for MangeshDataAI.

ZERO raw API keys are ever stored, logged, or returned — only masked env variable
names (e.g. GEMINI_API_KEY_2, SARVAM_API_KEY_1, ELEVENLABS_API_KEY_3).

Tracks:
- Gemini TTS   : Daily counter (10 req/day/key free tier) + exact retry-after parsed from HTTP 429
- Sarvam AI v3 : Live key health (200/401/429) + local chars/requests used today & this month
- ElevenLabs   : REAL LIVE REST API (`GET /v1/user/subscription`) -> exact character_count / limit + reset date
- Edge-TTS     : Always ∞ Unlimited Free
"""
from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import DATA_DIR

QUOTA_FILE = DATA_DIR / "tts_quota.json"
GEMINI_FREE_DAILY_PER_KEY = 10
LIVE_CACHE_TTL_SEC = 300.0  # Auto-refresh ElevenLabs live subscription every 5 min


def _today_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _month_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m")


def _next_midnight_utc() -> float:
    now = datetime.now(timezone.utc)
    nxt = datetime(now.year, now.month, now.day, tzinfo=timezone.utc).timestamp() + 86400.0
    return nxt


def _load_state() -> dict[str, Any]:
    if QUOTA_FILE.exists():
        try:
            data = json.loads(QUOTA_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {
        "day": _today_utc(),
        "month": _month_utc(),
        "keys": {},
        "active_route": "",
        "active_status": "",
        "active_at": 0.0,
        "last_eleven_sync": 0.0,
    }


def _save_state(state: dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    QUOTA_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def _roll_periods(state: dict[str, Any]) -> bool:
    changed = False
    today = _today_utc()
    month = _month_utc()
    if state.get("day") != today:
        state["day"] = today
        for k in (state.get("keys") or {}).values():
            k["used_today"] = 0
            k["chars_today"] = 0
            if k.get("last_status") == 429:
                k["last_status"] = 0
                k["reset_at"] = 0.0
        changed = True
    if state.get("month") != month:
        state["month"] = month
        for k in (state.get("keys") or {}).values():
            k["used_month"] = 0
            k["chars_month"] = 0
        changed = True
    return changed


def parse_gemini_retry_seconds(text: str) -> float:
    """Parse Google's 'Please retry in 2h58m57s' into seconds."""
    m = re.search(r"retry\s+in\s+(?:(\d+)h)?(?:(\d+)m)?(?:(\d+(?:\.\d+)?)s)?", text or "", flags=re.I)
    if not m:
        return 0.0
    h = float(m.group(1) or 0)
    mi = float(m.group(2) or 0)
    s = float(m.group(3) or 0)
    total = h * 3600 + mi * 60 + s
    return total if total > 0 else 0.0


def list_configured_key_names(prefix: str) -> list[str]:
    """Return sorted unique configured env variable NAMES (never values!)."""
    if not os.getenv(prefix):
        try:
            from . import config as _cfg  # noqa: F401
        except Exception:
            pass
    names = [prefix]
    for i in range(1, 13):
        names.append(f"{prefix}_{i}")
        names.append(f"{prefix}{i}")
    for k in sorted(os.environ.keys()):
        if k.startswith(prefix) and k not in names and "VOICE_ID" not in k:
            names.append(k)
    seen_vals: set[str] = set()
    out: list[str] = []
    for n in names:
        val = (os.getenv(n) or "").strip()
        if val and val not in seen_vals:
            seen_vals.add(val)
            out.append(n)
    return out


def record_tts_call(
    provider: str,
    key_name: str,
    status_code: int,
    chars: int = 0,
    retry_after_sec: float = 0.0,
    error_msg: str = "",
    voice_label: str = "",
) -> None:
    """Record a live TTS call result to data/tts_quota.json (no secrets ever written)."""
    state = _load_state()
    _roll_periods(state)
    now = time.time()
    keys = state.setdefault("keys", {})
    rec = keys.setdefault(
        key_name,
        {
            "provider": provider,
            "used_today": 0,
            "chars_today": 0,
            "used_month": 0,
            "chars_month": 0,
            "last_status": 0,
            "reset_at": 0.0,
            "last_error": "",
            "last_checked": 0.0,
        },
    )
    rec["provider"] = provider
    rec["last_status"] = int(status_code)
    rec["last_checked"] = now
    rec["last_error"] = (error_msg or "")[:120]

    if status_code == 200:
        rec["used_today"] = int(rec.get("used_today", 0)) + 1
        rec["chars_today"] = int(rec.get("chars_today", 0)) + int(chars)
        rec["used_month"] = int(rec.get("used_month", 0)) + 1
        rec["chars_month"] = int(rec.get("chars_month", 0)) + int(chars)
        rec["reset_at"] = 0.0
        state["active_route"] = voice_label or f"{provider} ({key_name})"
        state["active_status"] = "200 OK"
        state["active_at"] = now
    elif status_code == 429:
        if provider == "gemini":
            rec["used_today"] = max(int(rec.get("used_today", 0)), GEMINI_FREE_DAILY_PER_KEY)
            rec["reset_at"] = now + retry_after_sec if retry_after_sec > 0 else _next_midnight_utc()
        else:
            rec["reset_at"] = now + (retry_after_sec if retry_after_sec > 0 else 600.0)
    elif status_code in (401, 403):
        rec["reset_at"] = 0.0

    _save_state(state)


def fetch_elevenlabs_live_quotas() -> int:
    """Query REAL live ElevenLabs character_count / character_limit for every configured key."""
    import httpx

    state = _load_state()
    _roll_periods(state)
    keys = state.setdefault("keys", {})
    names = list_configured_key_names("ELEVENLABS_API_KEY")
    now = time.time()
    ok_count = 0

    with httpx.Client(timeout=10.0) as client:
        for name in names:
            val = (os.getenv(name) or "").strip()
            if not val:
                continue
            rec = keys.setdefault(
                name,
                {"provider": "elevenlabs", "used_today": 0, "chars_today": 0, "used_month": 0, "chars_month": 0},
            )
            rec["provider"] = "elevenlabs"
            rec["last_checked"] = now
            try:
                r = client.get(
                    "https://api.elevenlabs.io/v1/user/subscription",
                    headers={"xi-api-key": val},
                )
                rec["last_status"] = r.status_code
                if r.status_code == 200:
                    j = r.json() or {}
                    rec["char_used"] = int(j.get("character_count") or 0)
                    rec["char_limit"] = int(j.get("character_limit") or 0)
                    rec["char_remaining"] = max(0, rec["char_limit"] - rec["char_used"])
                    rec["reset_at"] = float(j.get("next_character_count_reset_unix") or 0.0)
                    rec["tier"] = str(j.get("tier") or "free")
                    rec["last_error"] = ""
                    ok_count += 1
                else:
                    rec["last_error"] = f"HTTP {r.status_code}"
            except Exception as e:
                rec["last_error"] = type(e).__name__

    state["last_eleven_sync"] = now
    _save_state(state)
    return ok_count


def format_countdown(ts: float) -> str:
    """Format a future unix timestamp as crisp countdown like '2h 54m' or 'Jan 12'."""
    if not ts or ts <= 0:
        return ""
    rem = ts - time.time()
    if rem <= 0:
        return "Resetting now"
    if rem < 3600:
        return f"in {max(1, int(rem // 60))}m"
    if rem < 86400:
        h = int(rem // 3600)
        m = int((rem % 3600) // 60)
        return f"in {h}h {m}m"
    dt = datetime.fromtimestamp(ts, tz=timezone.utc)
    return f"on {dt.strftime('%d %b')}"


def get_quota_snapshot(force_live: bool = False) -> dict[str, Any]:
    """Return full dynamic snapshot for Design A (summary bars) + Design B (per-key matrix)."""
    state = _load_state()
    if _roll_periods(state):
        _save_state(state)

    now = time.time()
    el_names = list_configured_key_names("ELEVENLABS_API_KEY")
    if el_names and (force_live or (now - float(state.get("last_eleven_sync") or 0.0)) > LIVE_CACHE_TTL_SEC):
        fetch_elevenlabs_live_quotas()
        state = _load_state()

    keys_store = state.get("keys") or {}

    # ── Gemini TTS (Daily: 10 req/day/key) ──
    gem_names = list_configured_key_names("GEMINI_API_KEY")
    gem_chips = []
    gem_total_cap = 0
    gem_total_rem = 0
    gem_earliest_reset = 0.0
    for idx, n in enumerate(gem_names):
        r = keys_store.get(n) or {}
        st = int(r.get("last_status") or 0)
        used = int(r.get("used_today") or 0)
        rst = float(r.get("reset_at") or 0.0)
        if st in (401, 403):
            chip = {"label": f"K{idx+1} ({n.replace('GEMINI_API_KEY', 'G') or 'G0'})", "name": n, "status": f"{st} BLOCK", "tone": "bad", "rem": 0, "limit": GEMINI_FREE_DAILY_PER_KEY}
        elif st == 429 and rst > now:
            gem_total_cap += GEMINI_FREE_DAILY_PER_KEY
            if gem_earliest_reset == 0.0 or rst < gem_earliest_reset:
                gem_earliest_reset = rst
            chip = {"label": n.replace("GEMINI_API_KEY", "KEY"), "name": n, "status": f"429 ({format_countdown(rst)})", "tone": "warn", "rem": 0, "limit": GEMINI_FREE_DAILY_PER_KEY}
        else:
            rem = max(0, GEMINI_FREE_DAILY_PER_KEY - used)
            gem_total_cap += GEMINI_FREE_DAILY_PER_KEY
            gem_total_rem += rem
            chip = {"label": n.replace("GEMINI_API_KEY", "KEY"), "name": n, "status": f"{rem}/{GEMINI_FREE_DAILY_PER_KEY} left", "tone": "ok" if rem > 0 else "warn", "rem": rem, "limit": GEMINI_FREE_DAILY_PER_KEY}
        gem_chips.append(chip)

    # ── Sarvam AI bulbul:v3 (Live health + local usage) ──
    sar_names = list_configured_key_names("SARVAM_API_KEY")
    sar_chips = []
    sar_ok = 0
    sar_chars_month = 0
    for n in sar_names:
        r = keys_store.get(n) or {}
        st = int(r.get("last_status") or 0)
        cm = int(r.get("chars_month") or 0)
        sar_chars_month += cm
        if st in (401, 403):
            sar_chips.append({"label": n.replace("SARVAM_API_KEY", "KEY"), "name": n, "status": f"{st} ERR", "tone": "bad"})
        elif st == 429 and float(r.get("reset_at") or 0.0) > now:
            sar_chips.append({"label": n.replace("SARVAM_API_KEY", "KEY"), "name": n, "status": "429 WAIT", "tone": "warn"})
        else:
            sar_ok += 1
            lbl = f"{cm:,} chars" if cm else ("200 OK" if st == 200 else "READY")
            sar_chips.append({"label": n.replace("SARVAM_API_KEY", "KEY"), "name": n, "status": lbl, "tone": "ok"})

    # ── ElevenLabs (LIVE Monthly chars from /v1/user/subscription!) ──
    el_chips = []
    el_ok = 0
    el_rem = 0
    el_lim = 0
    el_reset = 0.0
    for n in el_names:
        r = keys_store.get(n) or {}
        st = int(r.get("last_status") or 0)
        lim = int(r.get("char_limit") or 0)
        rem = int(r.get("char_remaining") or 0)
        rst = float(r.get("reset_at") or 0.0)
        if st in (401, 403):
            el_chips.append({"label": n.replace("ELEVENLABS_API_KEY", "KEY"), "name": n, "status": f"{st} NO PERM", "tone": "bad", "rem": 0, "limit": 0})
        elif lim > 0:
            el_ok += 1
            el_rem += rem
            el_lim += lim
            if el_reset == 0.0 or (rst > 0 and rst < el_reset):
                el_reset = rst
            el_chips.append({"label": n.replace("ELEVENLABS_API_KEY", "KEY"), "name": n, "status": f"{rem:,}/{lim:,}", "tone": "ok" if rem > 500 else "warn", "rem": rem, "limit": lim})
        else:
            el_ok += 1
            el_chips.append({"label": n.replace("ELEVENLABS_API_KEY", "KEY"), "name": n, "status": "LIVE CHECK PENDING", "tone": "ok", "rem": 0, "limit": 0})

    return {
        "gemini": {
            "total_keys": len(gem_names),
            "remaining": gem_total_rem,
            "capacity": gem_total_cap,
            "reset_str": format_countdown(gem_earliest_reset or _next_midnight_utc()),
            "period": "Daily",
            "chips": gem_chips,
        },
        "sarvam": {
            "total_keys": len(sar_names),
            "healthy": sar_ok,
            "chars_month": sar_chars_month,
            "period": "Local + Live Health",
            "chips": sar_chips,
        },
        "elevenlabs": {
            "total_keys": len(el_names),
            "healthy": el_ok,
            "remaining": el_rem,
            "capacity": el_lim,
            "reset_str": format_countdown(el_reset),
            "period": "Monthly (Live API)",
            "chips": el_chips,
        },
        "active_route": state.get("active_route") or "Ready (auto:hindi)",
        "active_status": state.get("active_status") or "",
        "last_eleven_sync": float(state.get("last_eleven_sync") or 0.0),
    }
