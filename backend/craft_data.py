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
from pathlib import Path
from typing import Any


def _get_secret(name: str) -> str:
    """Read API key reliably from os.environ, local .env, or Streamlit st.secrets."""
    val = (os.getenv(name) or "").strip()
    if val:
        return val
    try:
        from dotenv import load_dotenv
        env_path = Path(__file__).resolve().parent.parent / ".env"
        if env_path.exists():
            load_dotenv(env_path)
            val = (os.getenv(name) or "").strip()
            if val:
                return val
    except Exception:
        pass
    try:
        import streamlit as st
        val = str(st.secrets.get(name, "")).strip()
        if val:
            return val
    except Exception:
        pass
    return ""


_SYSTEM_PROMPT = """You generate compact structured JSON for a 4-scene vertical 9:16 3D coding interview reel.
Return ONLY valid JSON (no markdown fences, no commentary) with EXACTLY these 4 keys:
{
  "prompt": {
    "badge": "INTERVIEWER",
    "question": "Short question (<=24 chars)",
    "subtitle": "Short rule (<=28 chars)",
    "input_title": "INPUT: table_name",
    "input_items": ["row 1 (<=15 chars)", "row 2", "row 3"],
    "output_title": "EXPECTED (3)",
    "output_rows": ["val 1 (<=18 chars)", "val 2", "val 3"],
    "rule_pill": "Key rule (<=26 chars)"
  },
  "code": {
    "badge": "CANDIDATE • LIVE SQL",
    "filename": "solution.sql",
    "lines": [
      "SELECT col_a,",
      "  FUNC() OVER (",
      "    PARTITION BY key",
      "    ORDER BY dt",
      "  ) AS result",
      "FROM table_name;"
    ],
    "callouts": ["1. Key", "2. Logic", "3. Output"]
  },
  "verify": {
    "badge": "RUN • VERIFY",
    "left_title": "EXPECTED",
    "right_title": "YOUR OUTPUT",
    "rows": ["val 1 (<=18 chars)", "val 2", "val 3"],
    "result_badge": "3 / 3 EXACT MATCH • PASS"
  },
  "followups": {
    "badge": "ROUND 2 • FOLLOW-UPS",
    "cards": [
      {"q": "Q1: Short (<=22 chars)", "a": "Concise answer (<=32 chars)"},
      {"q": "Q2: Short (<=22 chars)", "a": "Concise answer (<=32 chars)"},
      {"q": "Q3: Short (<=22 chars)", "a": "Concise answer (<=32 chars)"}
    ],
    "footer_pill": "SAVE FOR NEXT INTERVIEW"
  }
}
STRICT RULES:
- `prompt.input_items` and `prompt.output_rows` MUST be ultra-short concrete SAMPLE VALUES (max 18 chars, NO full YYYY-MM-DD dates), NEVER column names only.
- DATA CONSISTENCY: `prompt.input_items` MUST contain realistic rows that logically produce `prompt.output_rows` (e.g. include consecutive/matching rows!).
- OUTPUT CLARITY: Every `output_rows` and `verify.rows` item MUST include BOTH the entity/key AND the result (e.g. "101 | Jan 10-12", "IT | 75k"), NEVER vague labels like "3 days" or "OK".
- `prompt.output_title` count MUST match len(prompt.output_rows).
- `prompt.rule_pill` MUST be <=24 chars (short punchy rule, e.g. "PARTITION + ORDER BY").
- VALID RUNNABLE CODE: `code.lines` MUST be syntactically valid code (never put `;` before `WHERE`, never filter a window alias in the same SELECT — use a CTE/subquery!). NO dummy UNION ALL sample data, 8-16 lines, EVERY line <=32 characters.
- `followups.cards[i].a` MUST be <=28 chars (short crisp phrase, NEVER full SQL query).
- Replace table placeholders with real names (never write "<tbl>")."""


def _wrap_code_lines(lines: list[str], max_chars: int = 34, max_lines: int = 17) -> list[str]:
    """Smartly wrap long code lines at spaces/commas preserving indentation for crisp 9:16 readability."""
    out: list[str] = []
    for raw in lines:
        s = str(raw).rstrip()
        if not s.strip():
            continue
        indent = s[: len(s) - len(s.lstrip())]
        if len(s) <= max_chars:
            out.append(s)
            continue
        cur = indent
        tokens = s.strip().split(" ")
        for tok in tokens:
            cand = f"{cur}{tok}" if cur == indent else f"{cur} {tok}"
            if len(cand) <= max_chars or cur == indent:
                cur = cand
            else:
                out.append(cur)
                cur = indent + "  " + tok
        if cur.strip():
            out.append(cur)
    return out[:max_lines]


def _clamp_str(val: Any, max_len: int) -> str:
    s = str(val or "").replace("\u2011", "-").replace("\u2013", "-").replace("\u2014", "-").strip()
    if "<tbl>" in s:
        s = s.replace("<tbl>", "data")
    if len(s) <= max_len:
        return s
    return s[: max_len - 3].rstrip() + "..."


def _sanitize_pack(pack: dict[str, Any]) -> dict[str, Any]:
    """Normalize lengths, counts, and wrapping so NOTHING ever clips or shrinks unreadably in 3D."""
    p = pack.get("prompt")
    if isinstance(p, dict):
        p["badge"] = _clamp_str(p.get("badge", "INTERVIEWER"), 20)
        p["question"] = _clamp_str(p.get("question", "Interview Question"), 32)
        p["subtitle"] = _clamp_str(p.get("subtitle", ""), 38)
        p["input_title"] = _clamp_str(p.get("input_title", "INPUT: data"), 20)
        p["input_items"] = [_clamp_str(x, 28) for x in (p.get("input_items") or []) if str(x).strip()][:6]
        out_rows = [_clamp_str(x, 30) for x in (p.get("output_rows") or []) if str(x).strip()][:6]
        p["output_rows"] = out_rows
        p["output_title"] = f"EXPECTED ({len(out_rows)})" if out_rows else "EXPECTED"
        p["rule_pill"] = _clamp_str(p.get("rule_pill", "Handle Edge Cases"), 26)

    c = pack.get("code")
    if isinstance(c, dict):
        c["badge"] = _clamp_str(c.get("badge", "CANDIDATE • LIVE SQL"), 26)
        c["filename"] = _clamp_str(c.get("filename", "solution.sql"), 24)
        c["lines"] = _wrap_code_lines([str(x) for x in (c.get("lines") or [])], max_chars=34, max_lines=19)
        c["callouts"] = [_clamp_str(x, 18) for x in (c.get("callouts") or [])][:3]

    v = pack.get("verify")
    if isinstance(v, dict):
        v["badge"] = _clamp_str(v.get("badge", "RUN • VERIFY"), 22)
        v["left_title"] = _clamp_str(v.get("left_title", "EXPECTED"), 16)
        v["right_title"] = _clamp_str(v.get("right_title", "YOUR OUTPUT"), 16)
        rows = [_clamp_str(x, 30) for x in (v.get("rows") or []) if str(x).strip()][:6]
        v["rows"] = rows
        n = len(rows)
        v["result_badge"] = _clamp_str(v.get("result_badge") or f"{n} / {n} EXACT MATCH • PASS", 32)

    f = pack.get("followups")
    if isinstance(f, dict):
        f["badge"] = _clamp_str(f.get("badge", "ROUND 2 • FOLLOW-UPS"), 26)
        cards = []
        for item in (f.get("cards") or [])[:3]:
            if isinstance(item, dict):
                cards.append({
                    "q": _clamp_str(item.get("q", "Follow-Up"), 26),
                    "a": _clamp_str(item.get("a", ""), 30),
                })
        f["cards"] = cards
        f["footer_pill"] = _clamp_str(f.get("footer_pill", "SAVE FOR NEXT INTERVIEW"), 28)
    return pack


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
    api_key = _get_secret("GROQ_API_KEY")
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
    api_key = _get_secret("GEMINI_API_KEY")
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
    if pack:
        pack = _sanitize_pack(pack)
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
