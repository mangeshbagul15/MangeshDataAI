"""Storyboard-First beat_plan.json generator with anti-repetition history."""
from __future__ import annotations

import json
import os
import re
import time
import uuid
from pathlib import Path
from typing import Any

import httpx

from .config import (
    DEFAULT_VOICE,
    FLOW_LAYOUTS,
    HISTORY_FILE,
    LOGOS_DIR,
    MOOD_PALETTES,
)


def load_json(path: Path, default: Any) -> Any:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return default
    return default


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def load_logo_catalog() -> dict[str, Any]:
    return load_json(LOGOS_DIR / "catalog.json", {})


def match_brands(text: str, max_count: int = 5) -> list[str]:
    catalog = load_logo_catalog()
    low = text.lower()
    found: list[str] = []
    for key, meta in catalog.items():
        if key in low or any(re.search(rf"\b{re.escape(a)}\b", low) for a in meta.get("aliases", [])):
            found.append(key)
        if len(found) >= max_count:
            break
    return found


def pick_non_repeating_palette(requested: str | None = None) -> str:
    if requested and requested in MOOD_PALETTES:
        return requested
    history = load_json(HISTORY_FILE, {"recent_palettes": [], "recent_flow_layouts": []})
    recent = history.get("recent_palettes", [])[-3:]
    candidates = [k for k in MOOD_PALETTES.keys() if k not in recent]
    return candidates[0] if candidates else next(iter(MOOD_PALETTES.keys()))


def pick_non_repeating_flow_layout() -> str:
    history = load_json(HISTORY_FILE, {"recent_palettes": [], "recent_flow_layouts": []})
    recent = history.get("recent_flow_layouts", [])[-2:]
    candidates = [k for k in FLOW_LAYOUTS if k not in recent]
    return candidates[0] if candidates else FLOW_LAYOUTS[0]


def record_history(project_id: str, topic: str, palette: str, layout: str) -> None:
    history = load_json(HISTORY_FILE, {"recent_palettes": [], "recent_flow_layouts": [], "projects": []})
    history.setdefault("recent_palettes", []).append(palette)
    history["recent_palettes"] = history["recent_palettes"][-10:]
    history.setdefault("recent_flow_layouts", []).append(layout)
    history["recent_flow_layouts"] = history["recent_flow_layouts"][-10:]
    history.setdefault("projects", []).insert(0, {
        "id": project_id,
        "topic": topic,
        "palette": palette,
        "layout": layout,
        "created_at": int(time.time()),
    })
    history["projects"] = history["projects"][:30]
    save_json(HISTORY_FILE, history)


def _try_llm_plan(topic: str, target_duration: int, prewritten: str) -> dict[str, Any] | None:
    gemini_key = os.getenv("GEMINI_API_KEY")
    groq_key = os.getenv("GROQ_API_KEY")
    openrouter_key = os.getenv("OPENROUTER_API_KEY")
    if not (gemini_key or groq_key or openrouter_key):
        return None

    brands_avail = list(load_logo_catalog().keys())
    prompt = f"""You are a Visual Director for 9:16 vertical Claymorphism tech reels in Hinglish.
Topic: {topic}
Pre-written script (if provided, keep narration faithful): {prewritten or "None"}
Target duration: {target_duration} seconds.
Available brand keys: {brands_avail}
Available engines: vertical_stack, fork_join, s_curve, sql_table_sim, code_sql, code_python, data_table, metric_duel

Return ONLY valid JSON with this exact shape:
{{
  "title": "short catchy title",
  "subtitle": "short subtitle",
  "beats": [
    {{
      "id": "b1",
      "label": "01. Hook",
      "engine": "metric_duel",
      "duration": 6,
      "spoken_text": "Hinglish narration sentence",
      "highlight_word": "key word",
      "visual_goal": "what viewer sees",
      "data": {{}}
    }}
  ]
}}
Create 4 beats whose durations sum to ~{target_duration} seconds.
"""
    try:
        with httpx.Client(timeout=25) as client:
            if gemini_key:
                r = client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_key}",
                    json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json"}},
                )
                r.raise_for_status()
                raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            elif groq_key:
                r = client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {groq_key}"},
                    json={"model": "llama-3.3-70b-versatile", "messages": [{"role": "user", "content": prompt}], "response_format": {"type": "json_object"}},
                )
                r.raise_for_status()
                raw = r.json()["choices"][0]["message"]["content"]
            else:
                r = client.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={"Authorization": f"Bearer {openrouter_key}"},
                    json={"model": "google/gemini-2.5-flash", "messages": [{"role": "user", "content": prompt}]},
                )
                r.raise_for_status()
                raw = r.json()["choices"][0]["message"]["content"]

        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not match:
            return None
        parsed = json.loads(match.group(0))
        if isinstance(parsed.get("beats"), list) and parsed["beats"]:
            return parsed
    except Exception:
        return None
    return None


def _build_local_plan(
    topic: str,
    target_duration: int,
    flow_layout: str,
    prewritten: str = "",
) -> dict[str, Any]:
    low = topic.lower()
    matched = match_brands(topic + " " + prewritten)
    d = max(target_duration, 24)
    b1, b2, b3, b4 = round(d * 0.18), round(d * 0.30), round(d * 0.30), max(4, d - round(d * 0.18) - round(d * 0.30) - round(d * 0.30))

    # Scenario 1: SQL Partition Pruning / Full Scan
    if any(k in low for k in ["partition", "full scan", "full table", "index", "sql bill", "100gb"]):
        return {
            "title": "SQL Partition Pruning",
            "subtitle": "100GB Full Scan → 2GB Query",
            "beats": [
                {
                    "id": "b1", "label": "01. Cost Trap Hook", "engine": "metric_duel", "duration": b1,
                    "spoken_text": "Aapki ek chhoti SQL query 500 rupaye ka bill kyun bana rahi hai?",
                    "highlight_word": "500 rupaye",
                    "visual_goal": "Show high query bill alert",
                    "data": {
                        "tag": "SQL COST TRAP", "badge": "ALERT", "headline": "₹500 BILL?",
                        "left_label": "No Partition", "left_val": "₹500", "left_sub": "14.2 sec", "left_pct": 95,
                        "right_label": "Partitioned", "right_val": "₹10", "right_sub": "0.3 sec", "right_pct": 18,
                    },
                },
                {
                    "id": "b2", "label": "02. Full Table Scan", "engine": "sql_table_sim", "duration": b2,
                    "spoken_text": "Bina partition ke database poora 100GB table ek-ek row scan karta hai!",
                    "highlight_word": "poora 100GB",
                    "visual_goal": "All 12 month blocks glowing red with sweeping scan beam",
                    "data": {"mode": "full_scan", "tag": "NO PARTITION", "size": "100 GB", "stat_left": "12 / 12 Blocks", "stat_right": "14.2 sec"},
                },
                {
                    "id": "b3", "label": "03. Partition Pruning", "engine": "sql_table_sim", "duration": b3,
                    "spoken_text": "Lekin date partition lagate hi sirf December ka 2GB block read hota hai!",
                    "highlight_word": "sirf December",
                    "visual_goal": "11 blocks dimmed, only Dec pops bright mint green",
                    "data": {"mode": "pruned", "tag": "PARTITION BY DATE", "size": "2 GB", "active_block": "Dec", "stat_left": "1 / 12 Block", "stat_right": "0.3 sec ⚡"},
                },
                {
                    "id": "b4", "label": "04. Proof & CTA", "engine": "code_sql", "duration": b4,
                    "spoken_text": "Query 47 times fast aur bill 98 percent kam! Follow karo aise DE tips ke liye.",
                    "highlight_word": "47 times fast",
                    "visual_goal": "Show clean SQL partition query + result pill",
                    "data": {
                        "tag": "SQL FIX", "file": "orders.sql",
                        "lines": [
                            "SELECT * FROM orders",
                            "WHERE order_date >= '2026-12-01'",
                            "  AND order_date < '2027-01-01';",
                        ],
                        "active_line": 1,
                        "input_title": "INPUT: orders (100 GB)",
                        "input_rows": [["Jan–Nov", "98 GB", "skipped"], ["Dec", "2 GB", "read ✓"]],
                        "output_title": "RESULT: 47× Faster • 98% Saved",
                        "output_rows": [["Query Time", "14.2s → 0.3s", "✓"]],
                    },
                },
            ],
        }

    # Scenario 2: Mixed Code + Sample Data + Output
    if any(k in low for k in ["duplicate", "dedup", "group by", "pyspark", "pandas", "code", "clean"]):
        is_py = any(k in low for k in ["pyspark", "spark", "python", "pandas"])
        return {
            "title": "PySpark Data Dedup" if is_py else "SQL Remove Duplicates",
            "subtitle": "Sample Data → Code → Output",
            "beats": [
                {
                    "id": "b1", "label": "01. Dirty Input Data", "engine": "data_table", "duration": b1,
                    "spoken_text": "Raw orders table mein duplicate rows aane se revenue galat dikhta hai!",
                    "highlight_word": "duplicate rows",
                    "visual_goal": "Sample input table with red duplicate row highlighted",
                    "data": {
                        "tag": "SAMPLE DATA", "title": "orders_raw (Input)", "status": "2 dups found",
                        "headers": ["id", "user", "amount"],
                        "rows": [
                            {"cells": ["101", "Amit", "₹500"], "state": "ok"},
                            {"cells": ["101", "Amit", "₹500"], "state": "bad"},
                            {"cells": ["102", "Neha", "₹900"], "state": "ok"},
                        ],
                    },
                },
                {
                    "id": "b2", "label": "02. Code Transform", "engine": "code_python" if is_py else "code_sql", "duration": b2,
                    "spoken_text": "Ab clean karne ke liye dropDuplicates ya GROUP BY use karte hain!" if is_py else "Ab duplicates hatane ke liye GROUP BY query chalate hain!",
                    "highlight_word": "dropDuplicates" if is_py else "GROUP BY",
                    "visual_goal": "Progressive spotlighted code line",
                    "data": {
                        "tag": "PYSPARK ETL" if is_py else "SQL DEDUP",
                        "file": "dedup.py" if is_py else "dedup.sql",
                        "lines": (
                            ['df = spark.read.csv("raw/")', 'clean = df.dropna(["email"])', '.dropDuplicates(["id"])', '.filter("amount > 0")', 'clean.write.parquet("gold/")']
                            if is_py
                            else ["SELECT id, user, amount", "FROM orders_raw", "GROUP BY id, user, amount", "HAVING COUNT(*) >= 1;"]
                        ),
                        "active_line": 2,
                        "input_title": "INPUT: orders_raw",
                        "input_rows": [["101", "Amit", "500 (dup)"], ["102", "Neha", "900"]],
                        "output_title": "OUTPUT: orders_clean ✓",
                        "output_rows": [["101", "Amit", "500 ✓"], ["102", "Neha", "900 ✓"]],
                    },
                },
                {
                    "id": "b3", "label": "03. Clean Output", "engine": "data_table", "duration": b3,
                    "spoken_text": "Dekho ab duplicate zero aur total revenue ekdam accurate hai!",
                    "highlight_word": "accurate",
                    "visual_goal": "Clean mint output table",
                    "data": {
                        "tag": "CLEAN OUTPUT", "title": "orders_clean (Gold)", "status": "0 dups ✓",
                        "headers": ["id", "user", "amount"],
                        "rows": [
                            {"cells": ["101", "Amit", "₹500 ✓"], "state": "good"},
                            {"cells": ["102", "Neha", "₹900 ✓"], "state": "good"},
                        ],
                    },
                },
                {
                    "id": "b4", "label": "04. Impact & CTA", "engine": "metric_duel", "duration": b4,
                    "spoken_text": "Pipeline clean aur BI dashboard trusted! Follow karo aise reels ke liye.",
                    "highlight_word": "trusted",
                    "visual_goal": "Rows deduplication comparison",
                    "data": {
                        "tag": "DATA QUALITY", "badge": "CLEAN ✓", "headline": "100% ACCURATE",
                        "left_label": "Raw Rows", "left_val": "1.2M", "left_sub": "with dups", "left_pct": 92,
                        "right_label": "Clean Rows", "right_val": "840K", "right_sub": "verified ✓", "right_pct": 64,
                    },
                },
            ],
        }

    # Scenario 3: Default Dynamic Data Engineering Pipeline (using anti-repeating flow_layout + official brand logos!)
    brands = matched if len(matched) >= 3 else ["postgresql", "kafka", "spark", "snowflake", "redis"]
    return {
        "title": topic[:36].strip() or "Modern Data Pipeline",
        "subtitle": "Step-by-step live clay architecture",
        "beats": [
            {
                "id": "b1", "label": "01. Source Capture", "engine": flow_layout, "duration": b1,
                "spoken_text": f"Aaj dekhte hain {topic} real world mein kaise kaam karta hai!",
                "highlight_word": topic.split()[0] if topic.split() else "pipeline",
                "visual_goal": "Source node active with official brand logo",
                "data": {
                    "active_step": 0,
                    "brands": brands,
                    "nodes": [
                        {"brand": brands[0], "title": brands[0].title(), "desc": "Source events / CDC", "badge": "LIVE"},
                        {"brand": brands[1], "title": brands[1].title(), "desc": "Real-time stream", "badge": "STREAM"},
                        {"brand": brands[2], "title": brands[2].title(), "desc": "Clean & transform", "badge": "ACTIVE"},
                        {"brand": brands[3] if len(brands) > 3 else "snowflake", "title": (brands[3] if len(brands) > 3 else "snowflake").title(), "desc": "Gold analytics DWH", "badge": "NEXT"},
                    ],
                    "packet": "12,400 rows/s",
                },
            },
            {
                "id": "b2", "label": "02. Streaming Layer", "engine": flow_layout, "duration": b2,
                "spoken_text": prewritten.strip() if prewritten.strip() else "Pehle raw data source se stream hokar queue mein safe store hota hai.",
                "highlight_word": "stream",
                "visual_goal": "Second node active with glowing clay pipe",
                "data": {
                    "active_step": 1,
                    "brands": brands,
                    "nodes": [
                        {"brand": brands[0], "title": brands[0].title(), "desc": "Source events / CDC", "badge": "DONE"},
                        {"brand": brands[1], "title": brands[1].title(), "desc": "Real-time stream", "badge": "ACTIVE"},
                        {"brand": brands[2], "title": brands[2].title(), "desc": "Clean & transform", "badge": "QUEUE"},
                        {"brand": brands[3] if len(brands) > 3 else "snowflake", "title": (brands[3] if len(brands) > 3 else "snowflake").title(), "desc": "Gold analytics DWH", "badge": "NEXT"},
                    ],
                    "packet": '{"id":101,"amt":500}',
                },
            },
            {
                "id": "b3", "label": "03. Transform Engine", "engine": flow_layout, "duration": b3,
                "spoken_text": "Phir processing engine data ko clean, deduplicate aur join karta hai!",
                "highlight_word": "clean",
                "visual_goal": "Third node glowing golden yellow",
                "data": {
                    "active_step": 2,
                    "brands": brands,
                    "nodes": [
                        {"brand": brands[0], "title": brands[0].title(), "desc": "Source events / CDC", "badge": "DONE"},
                        {"brand": brands[1], "title": brands[1].title(), "desc": "Real-time stream", "badge": "STREAM"},
                        {"brand": brands[2], "title": brands[2].title(), "desc": "Clean & transform", "badge": "ACTIVE"},
                        {"brand": brands[3] if len(brands) > 3 else "snowflake", "title": (brands[3] if len(brands) > 3 else "snowflake").title(), "desc": "Gold analytics DWH", "badge": "NEXT"},
                    ],
                    "packet": "2 dups → 1 clean ✓",
                },
            },
            {
                "id": "b4", "label": "04. Gold Output & CTA", "engine": "metric_duel", "duration": b4,
                "spoken_text": "Final gold table seconds mein ready! Follow karo aise DE architectures ke liye.",
                "highlight_word": "seconds mein",
                "visual_goal": "Before vs After performance duel",
                "data": {
                    "tag": "PIPELINE IMPACT", "badge": "LIVE ✓", "headline": "10× FASTER",
                    "left_label": "Batch Job", "left_val": "4 hrs", "left_sub": "old way", "left_pct": 92,
                    "right_label": "New Flow", "right_val": "2 min", "right_sub": "real-time ✓", "right_pct": 22,
                },
            },
        ],
    }


def create_project_plan(
    topic: str,
    prewritten_script: str = "",
    duration_mode: str = "ai_decide",
    manual_duration: int = 42,
    voice: str = DEFAULT_VOICE,
    speed: float = 1.0,
    karaoke_style: str = "pill",
    palette: str | None = None,
    use_ai: bool = False,
) -> dict[str, Any]:
    if duration_mode == "manual":
        target_dur = max(15, min(90, int(manual_duration)))
    else:
        # AI Decide heuristic based on topic/script length
        wc = len((prewritten_script or topic).split())
        target_dur = max(28, min(56, 26 + wc))

    chosen_palette = pick_non_repeating_palette(palette)
    chosen_flow = pick_non_repeating_flow_layout()

    plan_core = _try_llm_plan(topic, target_dur, prewritten_script) if use_ai else None
    source = "llm" if plan_core else "local_director"
    if not plan_core:
        plan_core = _build_local_plan(topic, target_dur, chosen_flow, prewritten_script)

    # Assign start/end timestamps to beats
    cursor = 0.0
    beats = plan_core["beats"]
    for b in beats:
        dur = float(b.get("duration", 8))
        b["start"] = round(cursor, 2)
        b["end"] = round(cursor + dur, 2)
        cursor += dur

    project_id = f"reel_{int(time.time())}_{uuid.uuid4().hex[:6]}"
    full_script = " ".join(b["spoken_text"] for b in beats)

    project = {
        "id": project_id,
        "topic": topic,
        "title": plan_core.get("title", topic),
        "subtitle": plan_core.get("subtitle", ""),
        "source": source,
        "palette": chosen_palette,
        "flow_layout": chosen_flow,
        "duration_mode": duration_mode,
        "target_duration": round(cursor, 2),
        "voice": voice,
        "speed": float(speed),
        "karaoke_style": karaoke_style,
        "full_script": full_script,
        "beats": beats,
        "words": [],
        "audio_url": None,
        "output_url": None,
    }

    record_history(project_id, topic, chosen_palette, chosen_flow)
    return project
