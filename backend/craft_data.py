"""100% Dynamic LLM-Powered Data Hydrator for Universal Blender 5.3 3D Craft Beats.

ZERO hardcoded topics! For ANY topic (SQL, Python, PySpark, Kafka, Snowflake, Airflow,
System Design, etc.), makes ONE compact JSON call to Groq (with Gemini fallback) to
generate exact, topic-specific structured JSON for all 4 3D craft templates:
  - dynamic_craft_prompt    (badge, question, subtitle, input_title, input_items, output_title, output_rows, rule_pill)
  - dynamic_craft_code      (badge, filename, complete properly indented lines[], callouts[3])
  - dynamic_craft_verify    (badge, left_title, right_title, rows[], result_badge)
  - dynamic_craft_followups (badge, cards[3] of {q, a}, footer_pill)
"""
from __future__ import annotations

import json
import os
import re
import urllib.request
from typing import Any


_SYSTEM_PROMPT = """You generate compact structured JSON for a 4-scene vertical 3D coding interview reel.
Return ONLY valid JSON (no markdown fences, no commentary) with EXACTLY these 4 keys:
{
  "prompt": {
    "badge": "INTERVIEWER",
    "question": "<short <=28 chars>",
    "subtitle": "<short <=32 chars>",
    "input_title": "INPUT: <tbl>",
    "input_items": ["<compact row>", ...],  // 3-6 short items, each <=16 chars
    "output_title": "EXPECTED (<N>)",
    "output_rows": ["<compact row>", ...],  // 2-6 short items, each <=18 chars
    "rule_pill": "<short key rule <=30 chars>"
  },
  "code": {
    "badge": "CANDIDATE • LIVE SQL",  // or LIVE PYTHON / PYSPARK matching topic
    "filename": "<short_name.sql|.py>",
    "lines": ["<indented line 1>", ...],  // 10-16 COMPLETE, runnable, properly indented lines (<=32 chars each)
    "callouts": ["1. <key>", "2. <key>", "3. <key>"]  // exactly 3 short labels <=14 chars each
  },
  "verify": {
    "badge": "RUN • VERIFY",
    "left_title": "EXPECTED",
    "right_title": "YOUR OUTPUT",
    "rows": ["<compact match row>", ...],  // 2-6 short items matching prompt.output_rows
    "result_badge": "<N> / <N> EXACT MATCH • PASS"
  },
  "followups": {
    "badge": "ROUND 2 • FOLLOW-UPS",
    "cards": [
      {"q": "Q1: <short <=24 chars>", "a": "<concise answer <=32 chars>"},
      {"q": "Q2: <short <=24 chars>", "a": "<concise answer <=32 chars>"},
      {"q": "Q3: <short <=24 chars>", "a": "<concise answer <=32 chars>"}
    ],
    "footer_pill": "SAVE FOR NEXT INTERVIEW"
  }
}
CRITICAL: Write the COMPLETE real solution code in `code.lines` (never truncate, never placeholder)."""


def _extract_json(raw: str) -> dict[str, Any] | None:
    txt = (raw or "").strip()
    if txt.startswith("```"):
        txt = re.sub(r"^```[a-zA-Z]*\s*", "", txt)
        txt = re.sub(r"\s*```$", "", txt)
    start = txt.find("{")
    end = txt.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        parsed = json.loads(txt[start : end + 1])
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None


def _call_groq_json(prompt_text: str) -> dict[str, Any] | None:
    api_key = (os.getenv("GROQ_API_KEY") or "").strip()
    if not api_key:
        return None
    for model in ("openai/gpt-oss-20b", "llama-3.1-8b-instant"):
        try:
            payload: dict[str, Any] = {
                "model": model,
                "temperature": 0.2,
                "max_tokens": 3500,
                "messages": [
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": prompt_text},
                ],
            }
            if "gpt-oss" in model:
                payload["reasoning_effort"] = "low"
            body = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                "https://api.groq.com/openai/v1/chat/completions",
                data=body,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                    "User-Agent": "MangeshDataAI/1.0",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            content = data["choices"][0]["message"]["content"]
            parsed = _extract_json(content)
            if parsed and isinstance(parsed.get("code"), dict) and parsed["code"].get("lines"):
                return parsed
        except Exception:
            continue
    return None


def _call_gemini_json(prompt_text: str) -> dict[str, Any] | None:
    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not api_key:
        return None
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
        body = json.dumps({
            "contents": [{"parts": [{"text": f"{_SYSTEM_PROMPT}\n\n{prompt_text}"}]}],
            "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
        }).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        content = data["candidates"][0]["content"]["parts"][0]["text"]
        parsed = _extract_json(content)
        if parsed and isinstance(parsed.get("code"), dict) and parsed["code"].get("lines"):
            return parsed
    except Exception:
        return None
    return None


def _llm_generate_craft_pack(topic: str, prewritten: str) -> dict[str, Any] | None:
    user_msg = f"TOPIC / SCENARIO:\n{topic.strip()}\n\nSCRIPT CONTEXT:\n{(prewritten or '').strip()[:1200]}"
    return _call_groq_json(user_msg) or _call_gemini_json(user_msg)


def hydrate_dynamic_craft_beats(topic: str, prewritten: str, beats: list[dict[str, Any]]) -> None:
    """Populate `beat['data']` dynamically via LLM for all `dynamic_craft_*` beats (zero hardcoded topics)."""
    needed = [
        b for b in beats
        if str(b.get("engine") or "").startswith("dynamic_craft_")
    ]
    if not needed:
        return

    # Skip LLM call only if EVERY dynamic beat already has its required custom data
    def _has_real_data(b: dict[str, Any]) -> bool:
        k = str(b.get("engine") or "").replace("dynamic_craft_", "", 1)
        d = b.get("data") or {}
        if k == "prompt":
            return bool(d.get("question"))
        if k == "code":
            return bool(d.get("lines"))
        if k == "verify":
            return bool(d.get("rows"))
        if k == "followups":
            return bool(d.get("cards"))
        return False

    if all(_has_real_data(b) for b in needed):
        return

    pack = _llm_generate_craft_pack(topic, prewritten)
    topic_short = (topic.splitlines()[0] if topic else "Interview Q").replace("SQL Interview Question:", "").strip()[:28]

    label_map = {
        "prompt": "01. Problem & Tables",
        "code": "02. Complete Code",
        "verify": "03. Output Verify",
        "followups": "04. Round 2 Follow-Ups",
    }
    role_map = {"prompt": "hook", "code": "code", "verify": "proof", "followups": "outro"}

    for b in needed:
        if _has_real_data(b):
            continue
        kind = str(b.get("engine") or "").replace("dynamic_craft_", "", 1)
        cur = dict(b.get("data") or {})

        if pack and isinstance(pack.get(kind), dict):
            merged = dict(pack[kind])
            if kind == "code" and isinstance(merged.get("lines"), list):
                merged["lines"] = [str(ln) for ln in merged["lines"] if str(ln).strip()][:17]
            if cur.get("material"):
                merged["material"] = cur["material"]
            b["data"] = merged
        else:
            # Minimal offline fallback (only when BOTH Groq & Gemini keys are unavailable)
            if kind == "prompt":
                b["data"] = {
                    "badge": "INTERVIEWER",
                    "question": topic_short or "Interview Question",
                    "subtitle": "Add API key for full auto-code",
                    "input_title": "INPUT",
                    "input_items": ["sample_1", "sample_2"],
                    "output_title": "EXPECTED",
                    "output_rows": ["output_1", "output_2"],
                    "rule_pill": "Handle Edge Cases",
                }
            elif kind == "code":
                b["data"] = {
                    "badge": "CANDIDATE • LIVE CODE",
                    "filename": "solution.sql",
                    "lines": ["-- Configure GROQ/GEMINI key", "-- for auto-generated solution", "SELECT * FROM input_table;"],
                    "callouts": ["1. Parse", "2. Logic", "3. Verify"],
                }
            elif kind == "verify":
                b["data"] = {
                    "badge": "RUN • VERIFY",
                    "left_title": "EXPECTED",
                    "right_title": "OUTPUT",
                    "rows": ["Case 1: OK", "Case 2: OK"],
                    "result_badge": "2 / 2 MATCH • PASS",
                }
            elif kind == "followups":
                b["data"] = {
                    "badge": "ROUND 2 • FOLLOW-UPS",
                    "cards": [
                        {"q": "Q1: Edge Cases?", "a": "Handle NULL & duplicates"},
                        {"q": "Q2: Scale?", "a": "Optimize index & partition"},
                        {"q": "Q3: Alternative?", "a": "Compare time vs space"},
                    ],
                    "footer_pill": "SAVE FOR NEXT INTERVIEW",
                }

        b["label"] = label_map.get(kind, b.get("label", kind.title()))
        b["role"] = role_map.get(kind, b.get("role", "concept"))
