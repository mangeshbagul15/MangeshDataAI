"""Storyboard-First beat_plan.json generator with anti-repetition history."""
from __future__ import annotations

import hashlib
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


_GENERIC_ALIASES = {
    "database", "data", "api", "app", "web", "cloud", "server", "client",
    "code", "tool", "tools", "dev", "devtool", "framework", "library",
    "language", "programming", "scripting", "runtime", "platform", "service",
    "engine", "storage", "cache", "queue", "broker", "stream", "streaming",
    "analytics", "testing", "monitoring", "security", "network", "design",
    "mobile", "desktop", "frontend", "backend", "fullstack", "database",
    "sql", "nosql", "orm", "ci", "cd", "cicd", "devops", "cloudnative",
    "container", "orchestration", "visualization", "chart", "ui", "ux",
    "apache", "google", "microsoft", "aws", "amazon", "meta", "ibm", "oracle",
}


def match_brands(text: str, max_count: int = 5) -> list[str]:
    catalog = load_logo_catalog()
    low = text.lower()
    scored: list[tuple[int, str]] = []
    for key, meta in catalog.items():
        if key in _GENERIC_ALIASES or len(key) < 2:
            continue
        pos = -1
        m = re.search(rf"\b{re.escape(key)}\b", low)
        if m:
            pos = m.start()
        else:
            label = (meta.get("label") or "").lower().strip()
            if label and label not in _GENERIC_ALIASES and len(label) >= 3:
                ml = re.search(rf"\b{re.escape(label)}\b", low)
                if ml:
                    pos = ml.start()
            if pos == -1:
                for a in meta.get("aliases", []):
                    al = a.lower().strip()
                    if len(al) < 3 or al in _GENERIC_ALIASES:
                        continue
                    ma = re.search(rf"\b{re.escape(al)}\b", low)
                    if ma:
                        pos = ma.start()
                        break
        if pos >= 0:
            scored.append((pos, key))
    scored.sort(key=lambda x: x[0])
    return [k for _, k in scored[:max_count]]


def pick_non_repeating_palette(requested: str | None = None, palette_mode: str = "auto") -> str:
    if requested and requested in MOOD_PALETTES:
        return requested
    if palette_mode == "dark":
        pool = [k for k, v in MOOD_PALETTES.items() if v.get("mode") == "dark"]
    elif palette_mode == "color":
        pool = [k for k, v in MOOD_PALETTES.items() if v.get("mode", "color") != "dark"]
    else:
        pool = list(MOOD_PALETTES.keys())
    if not pool:
        pool = list(MOOD_PALETTES.keys())
    history = load_json(HISTORY_FILE, {"recent_palettes": [], "recent_flow_layouts": []})
    recent = history.get("recent_palettes", [])[-3:]
    candidates = [k for k in pool if k not in recent]
    return candidates[0] if candidates else pool[0]


def pick_non_repeating_flow_layout() -> str:
    history = load_json(HISTORY_FILE, {"recent_palettes": [], "recent_flow_layouts": []})
    recent = history.get("recent_flow_layouts", [])[-2:]
    candidates = [k for k in FLOW_LAYOUTS if k not in recent]
    return candidates[0] if candidates else FLOW_LAYOUTS[0]


def record_history(project_id: str, topic: str, palette: str, layout: str, engines_used: list[str] | None = None) -> None:
    history = load_json(HISTORY_FILE, {"recent_palettes": [], "recent_flow_layouts": [], "recent_engines": [], "projects": []})
    history.setdefault("recent_palettes", []).append(palette)
    history["recent_palettes"] = history["recent_palettes"][-10:]
    history.setdefault("recent_flow_layouts", []).append(layout)
    history["recent_flow_layouts"] = history["recent_flow_layouts"][-10:]
    if engines_used:
        history.setdefault("recent_engines", []).extend(engines_used)
        history["recent_engines"] = history["recent_engines"][-12:]
    history.setdefault("projects", []).insert(0, {
        "id": project_id,
        "topic": topic,
        "palette": palette,
        "layout": layout,
        "engines": engines_used or [],
        "created_at": int(time.time()),
    })
    history["projects"] = history["projects"][:30]
    save_json(HISTORY_FILE, history)


_PROVIDER_COOLDOWN: dict[str, float] = {}
_LAST_LLM_ERRORS: list[str] = []

_STOP_WORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "your", "about",
    "what", "when", "where", "which", "who", "how", "why", "explain", "describe",
    "difference", "between", "main", "simple", "best", "guide", "tutorial", "basics",
    "learn", "understand", "example", "examples", "using", "use", "used", "does",
    "make", "works", "work", "real", "world", "production", "interview", "question",
    "questions", "cleanly", "step", "steps", "concept", "theory", "overview",
}


def _has_kw(low: str, *kws: str) -> bool:
    """Word-boundary keyword check so 'clean' never hits 'cleanly' and 'rag' never hits 'storage'."""
    for kw in kws:
        if " " in kw or "-" in kw or "/" in kw:
            if kw in low:
                return True
        elif re.search(rf"\b{re.escape(kw)}\b", low):
            return True
    return False


def retrieve_relevant_engines(
    topic: str,
    domain: str,
    banned: list[str] | None = None,
    limit_core: int = 20,
    limit_topo: int = 10,
    limit_pack: int = 8,
    variant: int = 0,
) -> dict[str, list[str]]:
    """De-biased 2-Stage Smart Engine Retriever across ALL 2,243 engines."""
    from backend.engine_registry import ALL_ENGINES, CORE_ENGINES

    banned_set = set(banned or [])
    low = (topic or "").lower()
    raw_tokens = {w for w in re.findall(r"[a-z0-9]+", low) if len(w) >= 3}
    tokens = {w for w in raw_tokens if w not in _STOP_WORDS} or raw_tokens
    is_vs = bool(re.search(r"\b(vs|versus|compare|comparison|difference)\b", low))
    is_fail = _has_kw(low, "fail", "error", "crash", "slow", "skew", "oom", "trap", "latency", "bug", "outage")
    is_sec = _has_kw(low, "security", "dpdpa", "gdpr", "hipaa", "pii", "iam", "auth", "vpc", "tls", "compliance", "zero trust", "waf", "firewall")
    is_pair = _has_kw(low, "self join", "self-join", "pair", "fixture", "schedule", "match", "round robin", "ipl", "flight route", "mutual", "roster", "shift", "date gap", "market basket", "combination", "duplicate pair")
    is_formula = _has_kw(low, "row_number", "dateadd", "interval", "running total", "moving average", "lead", "lag", "formula", "offset", "dense_rank", "rank", "window function")
    is_git = _has_kw(low, "git", "rebase", "merge", "branch", "commit", "cherry-pick", "pull request", "cicd", "ci/cd", "deploy", "pipeline")
    is_storage = _has_kw(low, "cache", "redis", "ram", "disk", "memory", "ssd", "hot", "cold", "glacier", "buffer pool")
    is_filter = _has_kw(low, "where", "filter", "funnel", "prune", "pruning", "shrink", "distinct", "limit", "dedup", "selectivity")
    is_tradeoff = _has_kw(low, "cap", "tradeoff", "trade-off", "consistency", "availability", "acid", "base", "eventual", "strong")
    is_timetravel = _has_kw(low, "time travel", "snapshot", "versioning", "restore", "rollback", "iceberg", "delta lake", "undo", "drop table", "point in time", "cdc")
    is_etl = _has_kw(low, "etl", "elt", "warehouse", "data warehouse", "migration", "snowflake", "bigquery", "redshift", "medallion", "bronze", "silver", "gold", "dbt", "fivetran", "dms", "glue")
    is_arch = _has_kw(low, "architecture", "system design", "kafka", "flink", "spark", "stream", "streaming", "microservice", "data pipeline")
    is_race = _has_kw(low, "benchmark", "speedup", "fast vs slow", "index vs scan", "full scan", "optimize", "performance")
    is_analogy = _has_kw(low, "b-tree", "btree", "hash index", "bloom filter", "token bucket", "proxy", "container", "kubernetes", "k8s", "dns", "load balancer", "sharding")
    is_story = _has_kw(low, "backpressure", "deadlock", "overload", "spike", "retry storm", "thundering herd")

    def _score(eng: str) -> int:
        if eng in banned_set:
            return -50
        el = eng.lower()
        parts = set(el.split("_"))
        sc = len(tokens & parts) * 12
        for tk in tokens:
            if len(tk) >= 4 and tk in el and tk not in parts:
                sc += 6
        if el.startswith(f"{domain}_"):
            sc += 5
        if domain in parts:
            sc += 4
        if is_vs and any(k in parts for k in ("vs", "split", "matrix", "duel", "diff", "tradeoff", "compare", "comparison")):
            sc += 5
        if is_fail and any(k in parts for k in ("error", "skew", "heatmap", "retry", "circuit", "deadlock", "recon")):
            sc += 5
        if is_sec and any(k in parts for k in ("pii", "mask", "vpc", "tls", "iam", "trust", "guard", "audit", "checklist", "security")):
            sc += 5
        if is_git and el in ("git_flow", "diff_compare", "code_diff", "state_machine", "dag_graph", "arrow_pipeline_trace_sim"):
            sc += 12
        if is_etl and el in ("elt_pipeline_sim", "medallion_stack", "data_pipeline", "warehouse_star", "snowflake_clone_sim", "schema_evolution", "recon_gate", "comparison_matrix", "arrow_pipeline_trace_sim", "toy_clay_diorama_sim"):
            sc += 10
        if is_pair and el in ("self_join_matrix_sim", "fixture_schedule_sim", "sql_formula_step_sim", "sql_join_anim", "code_sql", "data_table"):
            sc += 14
        if is_formula and el in ("sql_formula_step_sim", "rank_podium_sim", "group_vs_window_sim", "window_func", "code_sql", "data_table"):
            sc += 13
        if is_analogy and el == "analogy_metaphor_sim":
            sc += 5
        if is_story and el == "story_comic_3panel_sim":
            sc += 5
        if is_storage and el in ("memory_box_sim", "cache_pattern_sim", "sequence"):
            sc += 6
        if is_filter and el in ("traffic_funnel_filter_sim", "sql_table_sim", "sql_execution_order_sim"):
            sc += 6
        if is_tradeoff and el in ("balance_seesaw_sim", "tradeoff_slider", "comparison_matrix"):
            sc += 6
        if is_timetravel and el in ("snapshot_time_strip_sim", "iceberg_snapshot", "scd_history_timeline_sim"):
            sc += 7
        if is_arch and el in ("infinite_canvas_zoom_sim", "live_packet_pipeline_sim", "fan_out", "swimlane", "dag_graph"):
            sc += 5
        if is_race and el in ("split_race_sim", "index_race", "metric_duel"):
            sc += 6
        if el == "toy_clay_diorama_sim":
            from backend.clay_dioramas import match_diorama_key
            if match_diorama_key(topic, min_score=2):
                sc += 9
        return sc

    def _tie(eng: str) -> str:
        return hashlib.md5(f"{low}|{variant}|{eng}".encode("utf-8")).hexdigest()

    core_set = set(CORE_ENGINES)
    core_scored = sorted(((_score(e), _tie(e), e) for e in CORE_ENGINES), key=lambda x: (-x[0], x[1]))
    topo_pool = [e for e in ALL_ENGINES if e.startswith("ctopo_")]
    pack_pool = [e for e in ALL_ENGINES if e not in core_set and not e.startswith("ctopo_")]

    topo_scored = sorted(((_score(e), _tie(e), e) for e in topo_pool), key=lambda x: (-x[0], x[1]))
    pack_scored = sorted(((_score(e), _tie(e), e) for e in pack_pool), key=lambda x: (-x[0], x[1]))

    top_core = [e for _, _, e in core_scored[:limit_core]]
    top_topo = [e for _, _, e in topo_scored[:limit_topo]]
    top_pack = [e for _, _, e in pack_scored[:limit_pack]]

    # Keep ONLY 6 minimal structural anchors so topic-matched engines always win!
    for anchor in ("viral_hook", "code_sql", "code_python", "data_table", "checklist_rules", "cta_outro"):
        if anchor not in top_core and anchor not in banned_set:
            top_core.append(anchor)

    return {
        "core": top_core,
        "topologies": top_topo,
        "packs": top_pack,
        "total_searched": len(ALL_ENGINES),
    }


def _try_llm_plan(
    topic: str,
    target_duration: int,
    prewritten: str,
    avoid_engines: list[str] | None = None,
    fresh_variant: int = 0,
) -> dict[str, Any] | None:
    gemini_key = os.getenv("GEMINI_API_KEY")
    groq_key = os.getenv("GROQ_API_KEY")
    openrouter_key = os.getenv("OPENROUTER_API_KEY")
    mistral_key = os.getenv("MISTRAL_API_KEY")
    claude_key = os.getenv("CLAUDE_API_KEY") or os.getenv("CLAUDE_API_KEY_1")
    if not any([gemini_key, groq_key, openrouter_key, mistral_key, claude_key]):
        return None

    history = load_json(HISTORY_FILE, {"recent_engines": []})
    recent_hist = [e for e in history.get("recent_engines", [])[-8:] if e not in ("viral_hook", "cta_outro")]
    extra_avoid = [e for e in (avoid_engines or []) if e not in ("viral_hook", "cta_outro")]
    banned_engines = list(dict.fromkeys(recent_hist + extra_avoid))
    banned_note = (
        f"\nCRITICAL ANTI-REPETITION BAN: Do NOT use these recently/previously used engines: {banned_engines}."
    ) if banned_engines else ""
    _angles = [
        "Direct Practical Walkthrough",
        "Common Production Mistake & Horror Story Fix",
        "Real-World Everyday Analogy First (Zero Jargon)",
        "Senior Interviewer Trick & Twist Angle",
        "Cost, Latency & Benchmark Showdown (Fast vs Slow)",
    ]
    _angle = _angles[fresh_variant % len(_angles)]
    variant_note = (
        f"\nFRESH TAKE #{fresh_variant + 1} (CREATIVE ANGLE: {_angle}) — "
        f"The user clicked Regenerate! Write a COMPLETELY DIFFERENT title, hook, narration phrasing, examples, and engine sequence than before!"
    ) if fresh_variant > 0 else ""
    temp = 0.92 if fresh_variant > 0 else 0.55

    domain = detect_domain(topic)
    style_id = pick_3d_style(domain)
    # 2-STAGE SMART RETRIEVAL across ALL 2,243 engines + ALL 1,500 SVGs!
    retrieved = retrieve_relevant_engines(topic, domain, banned=banned_engines, variant=fresh_variant)
    matched_brands = match_brands(topic, max_count=8)
    matched_3d = match_3d_assets(topic, style_id, limit=10)
    brand_hint = matched_brands + [k for k in matched_3d if k not in matched_brands]

    prompt = f"""You are a Visual Director for 9:16 vertical Claymorphism tech reels in Hinglish.
Current year: 2026 (NEVER say 2024 or 2025!).
Domain: {domain.upper()} | 3D Style: {style_id}
Topic: {topic}
Pre-written script (if provided, keep narration faithful): {prewritten or "None"}
Target duration: {target_duration} seconds.
Matched Brand & 3D SVG Asset keys (use these verbatim inside "brand" fields!): {brand_hint[:16]}

2-STAGE RETRIEVED ENGINES (searched across ALL {retrieved['total_searched']} engines for THIS exact topic — pick the best match for EACH beat!):
- Best Core Simulators: {", ".join(retrieved["core"])}
- Best 3D Clay Topologies (500 pool): {", ".join(retrieved["topologies"])}
- Best Category Pack Engines (1,400 pool): {", ".join(retrieved["packs"])}{banned_note}{variant_note}

Match EVERY beat's engine to what the voice actually explains — do NOT default to vertical_stack/code_sql/metric_duel!
STRICT QUALITY & ENGINE-MATCHING RULES:
- In viral_hook: ONLY use VS mode (left_brand/right_brand) if BOTH brands exist verbatim in Available brand keys above. Otherwise use Shock mode (kicker, hero, headline, cta) OR start with clay_diamond_split / quote_myth / terminal_error!
- NEVER pick AI engines (agent_loop, rag_pipeline, mcp_architecture, vector_search, multi_agent_crew) unless the topic is genuinely about AI/LLMs/Agents/RAG/MCP!
- NEVER pick code_python for SQL/COPY/MERGE/SELECT/Snowflake/Redshift/Athena queries — ALWAYS use code_sql!
- NEVER pick bank_safety_shield or upi_geo_fraud_sim for non-banking topics!
- For the final Outro/CTA/Summary beat, ALWAYS use checklist_rules, cta_outro, or metric_duel — NEVER agent_loop or vertical_stack!
- Factuality: For Security/Compliance topics, NEVER claim fake speedups. Use recon_gate, kpi_quad, checklist_rules, vpc_network, or cta_outro!
- Mentor Voice Quality (natural viral Hinglish): Write 1–2 COMPLETE, natural Hinglish sentences per beat (12–22 words each) in **Roman script (English alphabet ONLY, e.g. "Aaj simple mein samajhte hain") — NEVER Devanagari/Hindi Unicode script!** Avoid robotic 4-word fragments ("bulk load fast.") and awkward literal Hindi ("dabake"). Put ZERO emojis in spoken_text.
- Populate REAL topic-specific data inside EVERY beat's "data" object (real SQL/Python lines, real table rows, real metrics, real labels). Never leave "data": {{}}.

Return ONLY valid JSON with this exact shape. NEVER leave "data" empty — populate realistic, topic-specific values matching the engine schema!
{{
  "title": "short catchy title (max 34 chars)",
  "subtitle": "short subtitle",
  "beats": [
    {{
      "id": "b1",
      "label": "01. Hook",
      "engine": "metric_duel",
      "duration": 5,
      "spoken_text": "Hinglish narration sentence",
      "highlight_word": "key word",
      "visual_goal": "what viewer sees",
      "data": {{ ...exact fields for that engine... }}
    }}
  ]
}}

Engine "data" schemas (MUST fill with topic-specific values!):
- viral_hook (VS mode): {{"kicker":"🔥 WHO WINS?","left_brand":"kafka","left_label":"Kafka","right_brand":"rabbitmq","right_label":"RabbitMQ","headline":"Which One Wins in 2026?"}}
- viral_hook (Shock mode): {{"kicker":"⚠️ 90% DEs MISS THIS!","hero":"₹500?!","headline":"Why 1 SQL Query Costs 10× More","cta":"Watch 20 sec → Fixed ✓"}}
- metric_duel: {{"tag":"SHORT TAG","headline":"e.g. 10x FASTER","left_label":"Option A","left_val":"1M/s","left_sub":"detail","left_pct":90,"right_label":"Option B","right_val":"50K/s","right_sub":"detail","right_pct":35}}
- vertical_stack / s_curve: {{"active_step":2,"packet":"short flow label","nodes":[{{"brand":"kafka","title":"Node 1","desc":"short desc"}},{{"brand":"spark","title":"Node 2","desc":"short desc"}},{{"brand":"snowflake","title":"Node 3","desc":"short desc"}}]}}
- fan_out: {{"hub":{{"brand":"kafka","title":"Hub","sub":"1 stream -> 4"}},"targets":[{{"brand":"snowflake","title":"DWH"}},{{"brand":"redis","title":"Cache"}},{{"brand":"spark","title":"ML"}},{{"brand":"gcp","title":"BI"}}]}}
- code_python / code_sql: {{"file":"producer.py or query.sql","lines":["line 1","line 2","line 3","line 4"],"active_line":2,"input_title":"INPUT","input_rows":[["col1","col2"]],"output_title":"OUTPUT","output_rows":[["val1","val2"]]}}
- data_table: {{"title":"table_name","status":"badge","headers":["c1","c2","c3"],"rows":[{{"cells":["a","b","c"],"state":"ok"}},{{"cells":["d","e","f"],"state":"bad"}}]}}
- diff_compare: {{"old_lines":["- old line"],"new_lines":["+ new line"]}}
- checklist_rules: {{"rules":["Rule 1","Rule 2","Rule 3","Rule 4"]}}
- sequence: {{"actors":["Client","API","Broker"],"messages":[{{"from":0,"to":1,"text":"1. Send msg","badge":"REQ","state":"normal"}},{{"from":1,"to":2,"text":"2. Push topic","badge":"ACK","state":"hit"}}],"footer":"summary"}}
- recon_gate: {{"gate_pass":false,"checks":[{{"label":"Row Count","src":"100K","tgt":"99.8K","ok":false}}]}}
- agent_loop: {{"active_step":2,"steps":[{{"label":"GOAL","title":"...","icon":"🎯"}},{{"label":"PLAN","title":"...","icon":"🧠"}},{{"label":"TOOL","title":"...","icon":"🔧"}},{{"label":"REPLY","title":"...","icon":"✅"}}]}}
- upi_geo_fraud_sim (ANY anomaly/2-location check): {{"header":"...","loc_a":"...","time_a":"...","action_a":"...","sub_a":"...","loc_b":"...","time_b":"...","action_b":"...","sub_b":"...","jump_label":"...","risk_title":"...","risk_start":15,"risk_end":94,"hold_text":"..."}}
- ledger_match_sim (ANY 2-system row match/recon): {{"left_title":"System A","right_title":"System B","mid_title":"MATCH?","rows":[{{"id":"ID #1","left":"val","right":"val","state":"ok","label":"MATCH ✓"}},{{"id":"ID #2","left":"val","right":"MISSING","state":"bad","label":"MISSING ✕"}}],"bad_summary":"..."}}
- idempotency_sim (ANY duplicate-request/retry guard): {{"tap1_title":"...","tap1_key":"key: X","tap1_result":"...","tap2_title":"...","tap2_key":"key: X","tap2_result":"...","bad_title":"...","bad_val":"...","good_title":"...","good_val":"..."}}
- bank_safety_shield (ANY 3-layer guard summary): {{"start_label":"...","shields":[{{"ico":"🛡️","t":"...","s":"..."}},{{"ico":"🔑","t":"...","s":"..."}},{{"ico":"⚖️","t":"...","s":"..."}}],"end_label":"..."}}
- schema_evolution: {{"map_title":"...","id_col":"id","old_col":"old","new_col":"new","added_col":"extra","old_file":"old.parquet","new_file":"new.parquet","rows":[["1","A"]],"new_row":["2","B","val ✓"]}}
- self_join_matrix_sim (ANY self-join, unique pairs, teams/cities/employees/products): {{"tag":"SELF-JOIN MATRIX","cond":"a.team < b.team","items":["csk","dc","mi","rcb"]}}
- fixture_schedule_sim (ANY match fixtures, shift rosters, flight pairs, date-gap schedules): {{"tag":"SCHEDULE","sep":"vs","rows":[{{"id":"M1","left":"CSK","right":"DC","date":"20-Nov-25"}}],"footer":"6 unique pairs • +2 day gap ✓"}}
- sql_formula_step_sim (ANY SQL formula, ROW_NUMBER/DATEADD/LEAD/LAG/running total step math): {{"tag":"FORMULA TRACE","formula":"(ROW_NUMBER() - 1) × 2 days","headers":["ROW","CALC","RESULT"],"rows":[["rn = 1","(1-1)×2 = +0d","20-Nov-25 ✓"]],"note":"Starts at 0 offset!"}}
- mental_model_flow_sim (How to THINK before coding, ANY topic): {{"tag":"HOW TO THINK","steps":[{{"ico":"🤔","tag":"1. UNDERSTAND","title":"...","sub":"..."}},{{"ico":"🧩","tag":"2. BREAK DOWN","title":"...","sub":"..."}},{{"ico":"🔑","tag":"3. PATTERN","title":"...","sub":"..."}},{{"ico":"🚀","tag":"4. SOLUTION","title":"...","sub":"..."}}],"note":"Think pattern first, code second!"}}
- sql_execution_order_sim (How SQL ACTUALLY executes vs write order): {{"tag":"EXECUTION ORDER","write_order":["SELECT","FROM","JOIN","ON","ORDER BY"],"run_order":[{{"clause":"FROM","rows":"4 rows"}},{{"clause":"JOIN","rows":"16 rows"}},{{"clause":"ON a < b","rows":"6 rows ✓"}}],"note":"Filter happens BEFORE SELECT!"}}
- code_builder_walkthrough_sim (How to WRITE code block-by-block with WHY): {{"tag":"BUILD STEP-BY-STEP","is_python":false,"blocks":[{{"label":"STEP 1","code":"FROM teams a","why":"Start base table"}}],"preview":"Live Output: 6 rows ✓"}}
- arrow_pipeline_trace_sim (Single row/packet transforming step-by-step): {{"tag":"DATA JOURNEY","packet":"1 row flowing","stations":[{{"title":"Raw Input","val":"...","badge":"4 rows"}}]}}
- tips_traps_cards_sim (Common Mistake + Pro Tip + Interviewer Twist ending beat): {{"tag":"TIPS & TRAPS","cards":[{{"kind":"trap","tag":"🚫 MISTAKE","title":"...","sub":"..."}},{{"kind":"tip","tag":"💡 PRO TIP","title":"...","sub":"..."}},{{"kind":"twist","tag":"🎯 TWIST","title":"...","sub":"..."}}]}}
- analogy_metaphor_sim (ONLY when a beat introduces an abstract theory/concept via a crisp real-world metaphor!): {{"tag":"ANALOGY METAPHOR","real_ico":"📚","real_tag":"REAL LIFE","real_title":"Book Index Page","real_desc":"Jump straight to page 142!","tech_ico":"⚡","tech_tag":"IN DATABASE","tech_title":"B-Tree Index","tech_desc":"Jump to row #9M in 4ms!","takeaway":"💡 Same Idea: Skip Scanning → Jump Directly!"}}
- story_comic_3panel_sim (ONLY when explaining WHY a tech/pattern exists via Chaos → Trick → Aha!): {{"tag":"3-PANEL STORY","panels":[{{"ico":"🤯","tag":"PANEL 1 • THE CHAOS","title":"...","desc":"...","tone":"bad"}},{{"ico":"🎟️","tag":"PANEL 2 • THE TRICK","title":"...","desc":"...","tone":"warn"}},{{"ico":"😌","tag":"PANEL 3 • AHA!","title":"...","desc":"...","tone":"good"}}]}}
- memory_box_sim (ONLY for tiered storage/cache/RAM/Disk/hot-warm-cold latency comparisons!): {{"tag":"MEMORY SHELVES","tiers":[{{"ico":"🔥","title":"Redis Cache (On Desk)","desc":"Hot items right in front!","badge":"1 ms","color":"mint"}},{{"ico":"⚡","title":"RAM (In Room)","desc":"Active working data","badge":"10 ms","color":"sky"}},{{"ico":"🗄️","title":"Disk / DB (Warehouse)","desc":"Slow trip on cache MISS","badge":"120 ms","color":"coral"}}],"note":"✓ HIT = 1 ms • MISS = Trip to Disk!"}}
- traffic_funnel_filter_sim (ONLY when rows/events/traffic shrink step-by-step via WHERE/JOIN/LIMIT/dedup/filters!): {{"tag":"DATA SIEVE FUNNEL","stages":[{{"label":"FROM orders","count":"1,000 rows","dots":10}},{{"label":"WHERE year = 2026","count":"400 rows","dots":7}},{{"label":"ON a < b","count":"60 unique","dots":4}},{{"label":"LIMIT 6 ✓","count":"Final Output!","dots":0}}]}}
- balance_seesaw_sim (ONLY for real trade-offs like CAP, Consistency vs Availability, Cost vs Speed, Latency vs Accuracy!): {{"tag":"BALANCE SEESAW","left_ico":"🏦","left_title":"Consistency","left_sub":"Banks pick CP!","right_ico":"📱","right_title":"Availability","right_sub":"Social apps pick AP!","fulcrum":"PARTITION (P)","right_wins":false,"note":"You can NEVER max both during a split!"}}
- snapshot_time_strip_sim (ONLY for Time Travel, Iceberg/Delta snapshots, rollback, versioning, DROP recovery!): {{"tag":"TIME MACHINE STRIP","snapshots":[{{"label":"v1 • Mon","sub":"100 rows","state":"past"}},{{"label":"⏪ v2 • Tue","sub":"142 rows ✓","state":"target"}},{{"label":"v3 • Wed","sub":"DROP! ❌","state":"bad"}},{{"label":"NOW","sub":"Restored ✓","state":"now"}}],"command":"SELECT * FROM orders AT (OFFSET => -86400);","note":""}}
- kinetic_cut_hook_sim (Hook beat ONLY for myth-busting/trap topics — populate with THIS topic's real trap, NEVER copy SELECT * or Kafka!): {{"line1":"<short punch>","strike":"<wrong practice>","highlight":"<real impact>","cmd":"<topic cmd>","error":"<real error>","stat1":"<metric 1>","stat2":"<metric 2>","sticker":"<short reaction>","footer":"<hook transition>"}}
- whiteboard_sketch_sim (Explain beat — cream paper hand-drawn diagram with THIS topic's real components!): {{"title_lead":"<lead>","title_mark":"<key term>","title_tail":"<tail>","top_box":"<input component>","mid_title":"<core mechanism>","slots":["<s1>","<s2>","<s3>","<s4>"],"note":"<key insight>","bot_title":"<output component>","bot_sub":"<outcome>"}}
- infinite_canvas_zoom_sim (Architecture/Pipeline beat — auto-zoom + packets for THIS topic's real nodes!): {{"crumb":"<STEP • A → B>","top_label":"<upstream source>","bot_label":"<downstream sink>","left_ico":"<emoji>","left_title":"<node A>","left_sub":"<role A>","left_stat":"<stat A>","right_ico":"<emoji>","right_title":"<node B>","right_sub":"<role B>","right_stat":"<stat B>"}}
- split_race_sim (Proof/Benchmark beat — Approach A vs Approach B side-by-side race!): {{"left_title":"<approach A>","left_time":"<metric A>","left_sub":"<why A>","right_title":"<approach B>","right_time":"<metric B>","right_sub":"<why B>","footer":"<real takeaway>"}}
- toy_clay_diorama_sim (3D Diorama — ONLY when topic directly matches kafka_clay, spark_skew_clay, zero_trust_clay, or data_pipeline_3d!): {{"scene_key":"kafka_clay | spark_skew_clay | zero_trust_clay | data_pipeline_3d","tag":"TOY-CLAY 3D"}}
- STRICT VISUAL–VOICE ALIGNMENT & DIVERSITY RULE:
  * NEVER repeat the same engine twice in one reel!
  * NEVER blindly copy the same 4-engine combo across different topics — choose the SINGLE BEST engine from the retrieved lists above for EACH beat's exact concept!
  * Every word in spoken_text, title, visual_goal, and data MUST directly describe THIS topic ("{topic}") and match the chosen engine's exact visual. Never mention Kafka, B-Tree, Snowflake, Redis, or SELECT * unless the topic actually asks about them!
- CONTEXTUAL ANALOGY RULE: Pick an analogy engine (analogy_metaphor_sim / story_comic_3panel_sim / memory_box_sim / traffic_funnel_filter_sim / balance_seesaw_sim / snapshot_time_strip_sim) ONLY for a beat where it makes the concept click instantly!
- elt_pipeline_sim: {{"stages":[{{"brand":"airflow","title":"1. Step","sub":"...","badge":"..."}}]}}
Create as many scenes as this topic NATURALLY needs — NO hardcoded minimum or maximum scene limit. Simple concepts stay tight; complex architectures get every scene needed so the viewer understands 100%!
- Simple quick tip: 3 beats (short & punchy).
- Comparison / interview concept: 4 to 5 beats.
- Deep architecture / real-world bank or cloud pipeline: 5 to 7 beats.
- Vary beat durations naturally based on concept depth: short hooks/verdicts (3–5s), deep animated walkthroughs (8–14s).
- STRICT "SHOW, DON'T TELL": prefer animated visual simulators (spark_join_sim, snowflake_clone_sim, index_race, cache_pattern_sim, elt_pipeline_sim, lakehouse_intro, iceberg_snapshot, schema_evolution, lakehouse_engines, upi_geo_fraud_sim, ledger_match_sim, idempotency_sim, bank_safety_shield, rank_podium_sim, group_vs_window_sim) over static text slides!
- Total durations should sum to roughly ~{target_duration} seconds.
"""

    global _LAST_LLM_ERRORS
    _LAST_LLM_ERRORS = []
    now = time.time()
    all_providers: list[tuple[str, str]] = []
    if groq_key:
        all_providers.append(("groq", groq_key))
        all_providers.append(("groq_20b", groq_key))
    if gemini_key:
        all_providers.append(("gemini", gemini_key))
    if openrouter_key:
        all_providers.append(("openrouter", openrouter_key))
    if mistral_key:
        all_providers.append(("mistral", mistral_key))
    if claude_key:
        all_providers.append(("claude", claude_key))

    # Try healthy (non-cooldown) providers FIRST so dead 402/429 keys never stall generation!
    active_providers = [p for p in all_providers if _PROVIDER_COOLDOWN.get(p[0], 0.0) <= now]
    providers = active_providers or all_providers

    with httpx.Client(timeout=28) as client:
        for name, key in providers:
            try:
                if name == "gemini":
                    r = client.post(
                        f"https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent?key={key}",
                        json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json", "maxOutputTokens": 4000, "temperature": temp}},
                    )
                    r.raise_for_status()
                    raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                elif name == "groq":
                    r = client.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        headers={"Authorization": f"Bearer {key}"},
                        json={
                            "model": "openai/gpt-oss-120b",
                            "max_tokens": 5000,
                            "temperature": temp,
                            "messages": [
                                {"role": "system", "content": "Return ONLY a single valid JSON object. No markdown fences, no <think> tags, no prose outside JSON."},
                                {"role": "user", "content": prompt},
                            ],
                        },
                    )
                    r.raise_for_status()
                    raw = r.json()["choices"][0]["message"]["content"]
                elif name == "groq_20b":
                    r = client.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        headers={"Authorization": f"Bearer {key}"},
                        json={
                            "model": "openai/gpt-oss-20b",
                            "max_tokens": 5000,
                            "temperature": temp,
                            "messages": [
                                {"role": "system", "content": "Return ONLY a single valid JSON object. No markdown fences, no <think> tags, no prose outside JSON."},
                                {"role": "user", "content": prompt},
                            ],
                        },
                    )
                    r.raise_for_status()
                    raw = r.json()["choices"][0]["message"]["content"]
                elif name == "openrouter":
                    r = client.post(
                        "https://openrouter.ai/api/v1/chat/completions",
                        headers={"Authorization": f"Bearer {key}"},
                        json={
                            "model": "google/gemini-helium",
                            "max_tokens": 2200,
                            "messages": [{"role": "user", "content": prompt}],
                        },
                    )
                    r.raise_for_status()
                    raw = r.json()["choices"][0]["message"]["content"]
                elif name == "mistral":
                    r = client.post(
                        "https://api.mistral.ai/v1/chat/completions",
                        headers={"Authorization": f"Bearer {key}"},
                        json={"model": "mistral-small-latest", "messages": [{"role": "user", "content": prompt}], "response_format": {"type": "json_object"}},
                    )
                    r.raise_for_status()
                    raw = r.json()["choices"][0]["message"]["content"]
                else:
                    r = client.post(
                        "https://api.anthropic.com/v1/messages",
                        headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
                        json={"model": "claude-3-5-haiku-latest", "max_tokens": 1200, "messages": [{"role": "user", "content": prompt}]},
                    )
                    r.raise_for_status()
                    raw = r.json()["content"][0]["text"]

                cleaned = re.sub(r"<think>.*?</think>", "", raw or "", flags=re.DOTALL)
                cleaned = re.sub(r"```(?:json)?", "", cleaned, flags=re.IGNORECASE).strip()
                match = re.search(r"\{.*\}", cleaned, re.DOTALL)
                if match:
                    parsed = json.loads(match.group(0))
                    if isinstance(parsed.get("beats"), list) and parsed["beats"]:
                        parsed["_provider"] = name
                        return parsed
                _LAST_LLM_ERRORS.append(f"{name}: invalid_json")
            except httpx.HTTPStatusError as e:
                code = e.response.status_code
                _LAST_LLM_ERRORS.append(f"{name}: HTTP {code}")
                if code in (400, 402, 429, 503):
                    cd = 120.0 if name.startswith("groq") else 600.0
                    _PROVIDER_COOLDOWN[name] = time.time() + cd
                continue
            except Exception as e:
                _LAST_LLM_ERRORS.append(f"{name}: {type(e).__name__}")
                continue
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

    # Scenario 0A: Apache Iceberg vs Delta Lake / Open Table Formats (Visual-First!)
    if any(k in low for k in ["iceberg", "delta lake", "hudi", "time travel", "schema evolution"]) and not (
        "snowflake" in low and any(k in low for k in ["clone", "cloning", "micro-partition"])
    ):
        left_name = "Iceberg" if "iceberg" in low else "Delta Lake"
        right_name = "Delta Lake" if ("delta" in low and left_name == "Iceberg") else "Hudi"
        return {
            "title": f"{left_name} vs {right_name}" if "vs" in low else "Apache Iceberg Explained",
            "subtitle": "Time Travel • Schema Evolution • Engines",
            "beats": [
                {
                    "id": "b1", "label": "01. Where They Live", "engine": "lakehouse_intro", "duration": b1 + 2,
                    "spoken_text": f"{left_name} aur {right_name} dono Parquet files aur query engines ke beech ka table format layer hain!",
                    "highlight_word": "table format",
                    "visual_goal": "3-layer physical Lakehouse stack animating bottom to top",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. Time Travel Rollback", "engine": "iceberg_snapshot", "duration": b2 + 1,
                    "spoken_text": "Bad load se v3 corrupt ho jaye to files untouched rehti hain — sirf metadata pointer v2 pe rollback hota hai!",
                    "highlight_word": "pointer v2",
                    "visual_goal": "Animated metadata pointer jumping v3 -> v2 while Parquet files stay untouched",
                    "data": {},
                },
                {
                    "id": "b3", "label": "03. Schema Evolution", "engine": "schema_evolution", "duration": b3,
                    "spoken_text": "Column ID map ki wajah se column rename ya naya city column add karo — purani files rewrite nahi hoti!",
                    "highlight_word": "rewrite nahi",
                    "visual_goal": "Live column rename and +city column with old file NULLs & 0 bytes rewritten",
                    "data": {},
                },
                {
                    "id": "b4", "label": "04. Which Engine Wins?", "engine": "lakehouse_engines", "duration": max(5, b4 - 1),
                    "spoken_text": "Multi-engine freedom ke liye Iceberg lo, aur Databricks plus Spark pe ho to Delta best hai! Follow karo.",
                    "highlight_word": "Iceberg",
                    "visual_goal": "Visual ecosystem diagram comparing Iceberg multi-engine vs Delta Databricks",
                    "data": {},
                },
            ],
        }

    # Scenario 0B: Snowflake Zero-Copy Cloning & Micro-Partitions
    if "snowflake" in low and any(k in low for k in ["clone", "cloning", "micro-partition", "micro partition", "time travel"]):
        return {
            "title": "Snowflake Zero-Copy Clone",
            "subtitle": "Micro-Partitions & 0GB Extra Cost",
            "beats": [
                {
                    "id": "b1", "label": "01. Zero-Copy Architecture", "engine": "snowflake_clone_sim", "duration": b1 + 2,
                    "spoken_text": "Snowflake mein 10TB prod table clone karne mein zero extra storage lagta hai — edit hone par sirf 1 naya block banta hai!",
                    "highlight_word": "zero extra",
                    "visual_goal": "Animated Prod + Dev sharing micro-partitions, then Copy-on-Write creating MP3_dev",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. Micro-Partition Pruning", "engine": "sql_table_sim", "duration": b2,
                    "spoken_text": "Snowflake data ko chhote micro-partitions mein store karta hai aur query mein sirf matching blocks padhta hai!",
                    "highlight_word": "micro-partitions",
                    "visual_goal": "Only matching micro-partition block highlighted",
                    "data": {"mode": "pruned", "tag": "MICRO-PARTITIONS", "size": "2 GB", "active_block": "Dec", "stat_left": "1 / 12 Block", "stat_right": "Fast Pruning ⚡"},
                },
                {
                    "id": "b3", "label": "03. Clone vs Full Copy", "engine": "comparison_matrix", "duration": b3,
                    "spoken_text": "Full copy storage double karta hai aur ghante lagata hai, par zero-copy clone sirf metadata pointers copy karta hai!",
                    "highlight_word": "metadata pointers",
                    "visual_goal": "Zero-Copy Clone vs Full Copy matrix",
                    "data": {
                        "cols": ["Metric", "Zero-Copy", "Full Copy"],
                        "rows": [
                            ["Extra Storage", "0 GB ✓", "10 TB ✕"],
                            ["Clone Time", "< 2 sec ✓", "45 min"],
                            ["Dev Safe?", "Isolated ✓", "Isolated ✓"],
                            ["Cost", "Low ✓", "2× Bill ✕"],
                        ],
                    },
                },
                {
                    "id": "b4", "label": "04. Exact SQL Command", "engine": "code_sql", "duration": b4,
                    "spoken_text": "Bas CLONE command chalao aur safe testing start karo! Follow karo aise Snowflake tips ke liye.",
                    "highlight_word": "CLONE",
                    "visual_goal": "Snowflake CLONE SQL example",
                    "data": {
                        "tag": "SNOWFLAKE SQL", "file": "clone_dev.sql",
                        "lines": [
                            "CREATE TABLE dev.orders_test",
                            "CLONE prod.orders_main;",
                            "-- Uses 0 GB extra until edited!",
                        ],
                        "active_line": 1,
                        "input_title": "PROD: prod.orders_main",
                        "input_rows": [["Size", "10 TB", "micro-parts"]],
                        "output_title": "DEV: dev.orders_test",
                        "output_rows": [["New Storage", "0 GB", "instant ✓"]],
                    },
                },
            ],
        }

    # Scenario 0C: Database Indexing (B-Tree vs GIN vs Hash)
    if any(k in low for k in ["b-tree", "btree", "gin index", "hash index", "indexing"]):
        return {
            "title": "Postgres Index Types",
            "subtitle": "B-Tree vs GIN vs Hash",
            "beats": [
                {
                    "id": "b1", "label": "01. Index Speed Race", "engine": "index_race", "duration": b1 + 2,
                    "spoken_text": "Full scan saari rows padhta hai, B-Tree O log n mein jump karta hai, aur GIN JSON keys ko turant pakad leta hai!",
                    "highlight_word": "B-Tree",
                    "visual_goal": "Animated 3-lane race: Full Scan vs B-Tree vs GIN",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. B-Tree Lookup", "engine": "btree_index", "duration": b2,
                    "spoken_text": "B-Tree root se branch aur leaf tak O log n mein pahunchkar range queries super fast karta hai!",
                    "highlight_word": "range queries",
                    "visual_goal": "Animated B-Tree root -> branch -> leaf lookup",
                    "data": {},
                },
                {
                    "id": "b3", "label": "03. B-Tree vs GIN vs Hash", "engine": "comparison_matrix", "duration": b3,
                    "spoken_text": "Range ke liye B-Tree, JSONB aur arrays ke liye GIN, aur sirf equal match ke liye Hash index best hai.",
                    "highlight_word": "JSONB",
                    "visual_goal": "Postgres index comparison matrix",
                    "data": {
                        "cols": ["Index", "Best For", "Avoid On"],
                        "rows": [
                            ["B-Tree", "=, <, >, BETWEEN ✓", "JSONB keys"],
                            ["GIN", "JSONB / Arrays ✓", "Heavy writes"],
                            ["Hash", "Exact = only ✓", "Range queries ✕"],
                            ["Write Cost", "Medium", "GIN Highest"],
                        ],
                    },
                },
                {
                    "id": "b4", "label": "04. Create Index SQL", "engine": "code_sql", "duration": b4,
                    "spoken_text": "Right index lagao, write overhead bachao aur read speed 100x badhao! Follow karo.",
                    "highlight_word": "100x",
                    "visual_goal": "PostgreSQL CREATE INDEX examples",
                    "data": {
                        "tag": "POSTGRESQL", "file": "indexes.sql",
                        "lines": [
                            "CREATE INDEX idx_dt ON orders(created_at);",
                            "CREATE INDEX idx_js ON orders USING GIN(meta);",
                            "CREATE INDEX idx_id ON orders USING HASH(code);",
                        ],
                        "active_line": 1,
                        "input_title": "SCAN TYPE",
                        "input_rows": [["Without Index", "Seq Scan", "slow ✕"]],
                        "output_title": "WITH RIGHT INDEX",
                        "output_rows": [["B-Tree / GIN", "Index Scan", "0.2ms ✓"]],
                    },
                },
            ],
        }

    # Scenario 0E: Real-Time 3D Data Pipeline (Kafka + Spark + Snowflake)
    if any(k in low for k in ["real-time pipeline", "realtime pipeline", "packet flow", "data packet", "streaming pipeline"]) or (
        "kafka" in low and ("snowflake" in low or "spark" in low)
    ):
        return {
            "title": "Real-Time Data Pipeline",
            "subtitle": "Zero-Loss Streaming Architecture",
            "beats": [
                {
                    "id": "b1", "label": "01. 3D Packet Flow", "engine": "live_packet_pipeline_sim", "duration": b1 + 2,
                    "spoken_text": "Real-time pipeline mein Postgres DB se JSON packets Kafka bus aur Spark ETL hokar Snowflake tak live flow hote hain!",
                    "highlight_word": "live flow",
                    "visual_goal": "Animated 3D packet flow from Postgres to Snowflake",
                    "data": {
                        "title": "Real-Time Data Packet Flow (3D Stage)",
                        "packet_label": "JSON",
                        "flow_msg": "● STREAMING JSON PACKETS (12.4k msg/s)",
                        "error_msg": "⚠ PACKET DROP / RETRYING (Backoff 200ms)",
                        "ok_msg": "✓ ALL PACKETS COMMITTED — 0 LOSS",
                        "simulate_error": True,
                        "nodes": [
                            {"name": "Postgres DB", "role": "OLTP Source", "icon": "💾"},
                            {"name": "Kafka Bus", "role": "Stream Buffer", "icon": "⚡"},
                            {"name": "Spark ETL", "role": "Transform", "icon": "🔥"},
                            {"name": "Snowflake", "role": "Warehouse", "icon": "❄️"},
                        ],
                    },
                },
                {
                    "id": "b2", "label": "02. Batch vs Stream", "engine": "batch_vs_stream_sim", "duration": b2,
                    "spoken_text": "Batch job raat ko 1 baar chalti hai, par streaming seconds mein fraud aur dashboard dono live update karti hai!",
                    "highlight_word": "seconds",
                    "visual_goal": "Batch hourly vs streaming real-time comparison",
                    "data": {},
                },
                {
                    "id": "b3", "label": "03. Save & Follow", "engine": "cta_outro", "duration": b3,
                    "spoken_text": "Aise hi visual Data Engineering aur System Design explainers ke liye MangeshDataAI follow karo!",
                    "highlight_word": "follow",
                    "visual_goal": "Clean CTA outro",
                    "data": {"heading": "Save This Pipeline!", "subheading": "Visual DE & System Design", "cta": "Follow @MangeshDataAI"},
                },
            ],
        }

    # Scenario 0F: CAP Theorem & Double-Entry Bank Ledger
    if any(k in low for k in ["cap theorem", "double entry", "double-entry", "double debit"]):
        return {
            "title": "CAP Theorem & Bank Ledger",
            "subtitle": "Zero Double-Debit Architecture",
            "beats": [
                {
                    "id": "b1", "label": "01. CAP Tradeoff", "engine": "cap_theorem_sim", "duration": b1 + 1,
                    "spoken_text": "Network split aane par CAP theorem ke hisaab se bank system CP mode choose karta hai — stale balance kabhi allow nahi hota!",
                    "highlight_word": "CP mode",
                    "visual_goal": "Interactive CAP theorem CP vs AP trade-off",
                    "data": {
                        "title": "Network Split Detected! Choose 2 of 3",
                        "cp_mode": "CP Mode: Bank Ledger / Spanner",
                        "ap_mode": "AP Mode: Cassandra / DynamoDB",
                        "cp_note": "CP: Zero stale reads, blocks writes during split",
                        "ap_note": "AP: Always responds, may serve slightly stale data",
                    },
                },
                {
                    "id": "b2", "label": "02. Idempotency Guard", "engine": "idempotency_sim", "duration": b2,
                    "spoken_text": "Slow internet pe user do baar Pay dabaye toh same idempotency key duplicate request turant block kar deti hai!",
                    "highlight_word": "idempotency key",
                    "visual_goal": "Double tap UPI blocked by idempotency key",
                    "data": {},
                },
                {
                    "id": "b3", "label": "03. Double-Entry Ledger", "engine": "double_entry_ledger_sim", "duration": b3,
                    "spoken_text": "Aur double-entry ledger mein har debit ka exact equal credit row banta hai — isliye balance hamesha match rehta hai!",
                    "highlight_word": "double-entry",
                    "visual_goal": "Debit equals Credit immutable ledger rows",
                    "data": {},
                },
                {
                    "id": "b4", "label": "04. Banking Shields", "engine": "bank_safety_shield", "duration": b4,
                    "spoken_text": "CP consistency, idempotency key aur double-entry ledger — yahi banking ko bulletproof banate hain! Follow karo.",
                    "highlight_word": "bulletproof",
                    "visual_goal": "3-shield summary",
                    "data": {"tag": "BANK SAFETY RULES"},
                },
            ],
        }

    # Scenario 0G: Zero Trust Security, OAuth JWT & Rate Limiting
    if any(k in low for k in ["zero trust", "mtls", "oauth", "jwt", "rate limit", "token bucket"]):
        return {
            "title": "Zero Trust & API Security",
            "subtitle": "mTLS, JWT & Rate Limiting",
            "beats": [
                {
                    "id": "b1", "label": "01. Zero Trust Mesh", "engine": "zero_trust_mesh_sim", "duration": b1 + 1,
                    "spoken_text": "Zero Trust mein private VPC ke andar bhi har hop par mTLS certificate aur SPIFFE ID verify hoti hai!",
                    "highlight_word": "mTLS",
                    "visual_goal": "East-West mTLS verification flow",
                    "data": {
                        "title": "Zero Trust: Never Trust, Always Verify",
                        "subtitle": "Every East-West hop checks mTLS + IAM policy",
                        "nodes": [
                            {"name": "API Gateway", "badge": "mTLS Cert ✓"},
                            {"name": "Payment Svc", "badge": "SPIFFE ID ✓"},
                            {"name": "Core Ledger", "badge": "Policy Allow ✓"},
                        ],
                        "footer": "🔒 Lateral Movement Blocked Even Inside Private VPC",
                    },
                },
                {
                    "id": "b2", "label": "02. OAuth2 + JWT", "engine": "oauth_jwt_flow_sim", "duration": b2,
                    "spoken_text": "User login ke baad server short-lived signed JWT token deta hai jo har API call pe verify hota hai!",
                    "highlight_word": "JWT",
                    "visual_goal": "OAuth2 + JWT authentication flow",
                    "data": {},
                },
                {
                    "id": "b3", "label": "03. Rate Limit Bucket", "engine": "rate_limit_bucket_sim", "duration": b3,
                    "spoken_text": "Aur bot traffic rokne ke liye Token Bucket limit cross hote hi 429 Too Many Requests return karta hai!",
                    "highlight_word": "429",
                    "visual_goal": "Token bucket emptying to 429 blocked",
                    "data": {},
                },
            ],
        }

    # Scenario 0H: Python Generator vs List Memory & GIL
    if any(k in low for k in ["generator", "yield", "gil", "multiprocessing"]) and "python" in low:
        return {
            "title": "Python Memory & Speed",
            "subtitle": "Generators, yield & GIL Fix",
            "beats": [
                {
                    "id": "b1", "label": "01. List vs Generator", "engine": "python_generator_vs_list_sim", "duration": b1 + 1,
                    "spoken_text": "10 million rows ko list mein load karoge toh 3.2 GB RAM mein OOM crash hoga, par yield generator sirf 1.2 MB leta hai!",
                    "highlight_word": "1.2 MB",
                    "visual_goal": "List RAM spike vs Generator O(1) streaming",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. GIL vs Multiprocess", "engine": "python_gil_vs_mp_sim", "duration": b2,
                    "spoken_text": "CPU-heavy tasks mein Python GIL ek core tak limited rehta hai; multiprocessing saare cores parallel chalata hai!",
                    "highlight_word": "multiprocessing",
                    "visual_goal": "Single-core GIL vs multi-core processes",
                    "data": {},
                },
                {
                    "id": "b3", "label": "03. Clean Python Fix", "engine": "code_python", "duration": b3,
                    "spoken_text": "Bas list brackets ki jagah yield use karo aur huge CSV files bina crash ke process karo!",
                    "highlight_word": "yield",
                    "visual_goal": "Streaming CSV Python generator snippet",
                    "data": {
                        "tag": "PYTHON O(1) RAM", "file": "stream_csv.py",
                        "lines": [
                            "def read_rows(path):",
                            "    with open(path) as f:",
                            "        for line in f:",
                            "            yield line.strip().split(',')",
                        ],
                        "active_line": 3,
                        "input_title": "LIST MODE",
                        "input_rows": [["10M Rows", "3.2 GB OOM ✕"]],
                        "output_title": "GENERATOR MODE",
                        "output_rows": [["1 Row at a time", "1.2 MB ✓"]],
                    },
                },
            ],
        }

    # Scenario 0I: Warehouse Partition Pruning vs Clustering
    if any(k in low for k in ["partition pruning", "clustering", "full table scan", "micro-partition", "micro partition"]):
        return {
            "title": "Partition Pruning & Cost",
            "subtitle": "Stop Full Table Scans Forever",
            "beats": [
                {
                    "id": "b1", "label": "01. Full Scan vs Pruned", "engine": "partition_vs_cluster_sim", "duration": b1 + 2,
                    "spoken_text": "Bina partition filter ke warehouse poori 12 blocks scan karta hai, par date partition se sirf 2 blocks read hote hain — 84% sasta!",
                    "highlight_word": "84% sasta",
                    "visual_goal": "12 blocks full scan vs 2 blocks pruned",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. Autoscale Credits", "engine": "warehouse_autoscale_sim", "duration": b2,
                    "spoken_text": "Sahi clustering aur auto-suspend lagao taaki idle warehouse credits waste na kare!",
                    "highlight_word": "auto-suspend",
                    "visual_goal": "Warehouse auto-scaling and cost control",
                    "data": {},
                },
                {
                    "id": "b3", "label": "03. SQL Best Practice", "engine": "code_sql", "duration": b3,
                    "spoken_text": "Query mein hamesha partition column pe direct filter lagao — function wrap mat karo! Follow karo.",
                    "highlight_word": "direct filter",
                    "visual_goal": "Sargable date filter SQL",
                    "data": {
                        "tag": "SNOWFLAKE / BQ", "file": "pruning.sql",
                        "lines": [
                            "-- BAD: disables partition pruning",
                            "WHERE YEAR(order_dt) = 2026;",
                            "-- GOOD: prunes 10 of 12 blocks",
                            "WHERE order_dt >= '2026-01-01';",
                        ],
                        "active_line": 3,
                        "input_title": "BAD QUERY",
                        "input_rows": [["12/12 blocks", "$4.80 ✕"]],
                        "output_title": "PRUNED QUERY",
                        "output_rows": [["2/12 blocks", "$0.08 ✓"]],
                    },
                },
            ],
        }

    # Scenario 0J: Airflow Dynamic Mapping & Deferrable Sensors
    if any(k in low for k in ["dynamic task", "dynamic mapping", "deferrable", "airflow sensor", ".expand("]):
        return {
            "title": "Airflow 2.x Power Tricks",
            "subtitle": "Dynamic Mapping & Deferrable Sensors",
            "beats": [
                {
                    "id": "b1", "label": "01. Dynamic .expand()", "engine": "airflow_dynamic_mapping_sim", "duration": b1 + 1,
                    "spoken_text": "Ek loop task mein fail hone par saari files rerun hoti hain; dot expand se har file alag parallel task banti hai!",
                    "highlight_word": "parallel task",
                    "visual_goal": "Static loop vs Airflow .expand() mapping",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. Sensor vs Deferrable", "engine": "airflow_sensor_vs_defer_sim", "duration": b2,
                    "spoken_text": "Classic sensor worker slot block rakhta hai, par deferrable operator triggerer pe shift karke slot turant free karta hai!",
                    "highlight_word": "free",
                    "visual_goal": "Blocked worker vs deferrable triggerer",
                    "data": {},
                },
                {
                    "id": "b3", "label": "03. XCom vs S3", "engine": "xcom_vs_s3_sim", "duration": b3,
                    "spoken_text": "Aur bade DataFrame kabhi XCom mein mat bhejo — S3 path pass karo taaki metadata DB crash na ho!",
                    "highlight_word": "S3 path",
                    "visual_goal": "Keep large data in S3, pass URI via XCom",
                    "data": {},
                },
            ],
        }

    # Scenario 0N: OLTP vs OLAP (6 Complete Unhurried Scenes — Never Rushed!)
    if ("oltp" in low and "olap" in low):
        return {
            "title": "OLTP vs OLAP Explained",
            "subtitle": "Transactional vs Analytical DB",
            "beats": [
                {
                    "id": "b1", "label": "01. OLTP vs OLAP Split", "engine": "clay_diamond_split", "duration": b1,
                    "spoken_text": "OLTP aur OLAP mein asli farak kya hai? Ek fast daily app transactions chalata hai, doosra crore rows pe deep analytics!",
                    "highlight_word": "OLTP aur OLAP", "visual_goal": "Animated 3D clay diamond split comparing OLTP vs OLAP",
                    "data": {
                        "title": "OLTP vs OLAP — Where Requests Go",
                        "source": {"name": "App / BI Query", "brand": "clay_api_gateway", "sub": "Incoming"},
                        "nodes": [
                            {"name": "OLTP (App DB)", "brand": "clay_upi", "sub": "1ms Writes"},
                            {"name": "CDC / ETL", "brand": "clay_data_pipeline", "sub": "Live Sync"},
                            {"name": "OLAP (DWH)", "brand": "clay_data_warehouse", "sub": "TB Scans"},
                        ],
                        "sink": {"name": "Business Value", "brand": "clay_dashboard", "sub": "Live + BI ✓"},
                    },
                },
                {
                    "id": "b2", "label": "02. OLTP Internals", "engine": "sql_normalization_sim", "duration": b2,
                    "spoken_text": "OLTP mein Postgres ya MySQL jaise normalized 3NF tables hote hain, taaki har insert aur update instant aur duplicate-free rahe!",
                    "highlight_word": "3NF", "visual_goal": "Normalized OLTP tables for fast writes", "data": {},
                },
                {
                    "id": "b3", "label": "03. OLAP Internals", "engine": "partition_vs_cluster_sim", "duration": b2,
                    "spoken_text": "Wahi OLAP warehouse Snowflake ya BigQuery mein columnar parquet aur partition pruning use karta hai, isliye TB scan bhi sasta aur fast hota hai!",
                    "highlight_word": "partition pruning", "visual_goal": "OLAP columnar partition pruning scan", "data": {},
                },
                {
                    "id": "b4", "label": "04. Key Differences", "engine": "comparison_matrix", "duration": b2,
                    "spoken_text": "Short mein dekho: OLTP row-based aur normalized hai app CRUD ke liye; OLAP columnar aur star schema hai BI dashboards ke liye!",
                    "highlight_word": "star schema", "visual_goal": "OLTP vs OLAP comparison matrix",
                    "data": {
                        "cols": ["Feature", "OLTP", "OLAP"],
                        "rows": [
                            ["Purpose", "App Writes", "BI Analytics"],
                            ["Storage", "Row-based", "Columnar ✓"],
                            ["Schema", "3NF Norm.", "Star Schema"],
                            ["Tools", "Postgres", "Snowflake"],
                        ],
                    },
                },
                {
                    "id": "b5", "label": "05. Live Sync Flow", "engine": "clay_bridge_tunnel", "duration": b3,
                    "spoken_text": "Real life mein UPI payment OLTP mein save hota hai, phir ETL ya CDC se sync hokar shaam ki revenue report OLAP se nikalti hai!",
                    "highlight_word": "CDC", "visual_goal": "Live OLTP to OLAP sync bridge",
                    "data": {
                        "title": "OLTP App → OLAP Warehouse",
                        "left_title": "OLTP (LIVE APP)",
                        "right_title": "OLAP (ANALYTICS)",
                        "tunnel_label": "ETL / CDC SYNC",
                        "left_nodes": [
                            {"name": "UPI Payment", "brand": "clay_upi", "sub": "Fast Insert"},
                            {"name": "Postgres DB", "brand": "clay_sql_db", "sub": "3NF Rows"},
                        ],
                        "right_nodes": [
                            {"name": "Snowflake", "brand": "clay_data_warehouse", "sub": "Columnar"},
                            {"name": "BI Report", "brand": "clay_dashboard", "sub": "Monthly Rev"},
                        ],
                    },
                },
                {
                    "id": "b6", "label": "06. Rule of Thumb", "engine": "cta_outro", "duration": b4,
                    "spoken_text": "App chalane ke liye OLTP, aur insights nikalne ke liye OLAP — dono ko kabhi mix mat karo! Save aur follow karo MangeshDataAI.",
                    "highlight_word": "mix mat karo", "visual_goal": "Clean rule-of-thumb CTA",
                    "data": {"headline": "Never Mix Both!", "sub": "OLTP for Apps • OLAP for Analytics"},
                },
            ],
        }

    # Scenario 0K: Tech Interview & Quiz Prep (uses interview_pack_12.js!)
    if _has_kw(low, "quiz", "mcq", "mock test", "odd one out", "two truths"):
        return {
            "title": "DE Interview Rapid Quiz",
            "subtitle": "Test Your SQL & Pipeline Skills",
            "beats": [
                {
                    "id": "b1", "label": "01. MCQ Quiz", "engine": "mcq_quiz", "duration": b1,
                    "spoken_text": "Quick interview check! Kaunsa SQL join duplicate rows avoid karke clean grain rakhta hai? Comment mein answer do!",
                    "highlight_word": "SQL join", "visual_goal": "4-option MCQ quiz with reveal", "data": {},
                },
                {
                    "id": "b2", "label": "02. Fill in the Blank", "engine": "fill_in_blank", "duration": b2,
                    "spoken_text": "Blank mein sahi window function fill karo — ROW_NUMBER har department mein unique rank deta hai!",
                    "highlight_word": "ROW_NUMBER", "visual_goal": "SQL blank fill animation", "data": {},
                },
                {
                    "id": "b3", "label": "03. Odd One Out", "engine": "odd_one_out", "duration": b3,
                    "spoken_text": "Parquet, ORC, Avro aur JSON mein odd one out kaunsa hai? JSON text format hai, baaki sab binary big-data formats!",
                    "highlight_word": "JSON", "visual_goal": "Odd one out pop-out card", "data": {},
                },
                {
                    "id": "b4", "label": "04. Senior Answer", "engine": "roleplay_split", "duration": b4,
                    "spoken_text": "Interviewer aur senior candidate dono ka crisp answer save kar lo! Follow MangeshDataAI.",
                    "highlight_word": "save", "visual_goal": "Interviewer vs candidate roleplay", "data": {},
                },
            ],
        }

    # Scenario 0L: AI Agents & RAG Reliability (uses pipeline_ai_pack_12.js!)
    if any(k in low for k in ["rag", "hallucination", "guardrail", "context window", "prompt injection"]):
        return {
            "title": "Enterprise RAG & Guardrails",
            "subtitle": "Stop Hallucinations in Production",
            "beats": [
                {
                    "id": "b1", "label": "01. Chunk Radar", "engine": "rag_chunk_radar", "duration": b1,
                    "spoken_text": "Production RAG mein top-K cosine similarity se sirf relevant chunks hi LLM ko bheje jaate hain!",
                    "highlight_word": "top-K", "visual_goal": "RAG top-K retrieval scores", "data": {},
                },
                {
                    "id": "b2", "label": "02. Context Meter", "engine": "context_window_meter", "duration": b2,
                    "spoken_text": "Context window 80 percent bhar jaaye toh purani history prune karo taaki token cost aur latency control rahe!",
                    "highlight_word": "prune", "visual_goal": "Context window token meter", "data": {},
                },
                {
                    "id": "b3", "label": "03. Prompt Guardrail", "engine": "guardrail_tripwire", "duration": b3,
                    "spoken_text": "Jailbreak ya PII dump attempt aate hi guardrail tripwire turant safe refusal return karta hai!",
                    "highlight_word": "guardrail", "visual_goal": "Prompt injection blocked", "data": {},
                },
                {
                    "id": "b4", "label": "04. Citation Audit", "engine": "hallucination_audit_pin", "duration": b4,
                    "spoken_text": "Har claim ko source citation pin se verify karo — tabhi AI trustworthy banta hai! Follow karo.",
                    "highlight_word": "citation", "visual_goal": "Verified citation vs unsupported claim", "data": {},
                },
            ],
        }

    # Scenario 0M: Pipeline Failures, Compaction & DLQ (uses pipeline_ai_pack_12.js!)
    if any(k in low for k in ["small file", "compaction", "sla breach", "dlq", "dead letter", "retry jitter", "zombie task", "schema drift"]):
        return {
            "title": "Bulletproof Data Pipelines",
            "subtitle": "Compaction, Backoff & DLQ",
            "beats": [
                {
                    "id": "b1", "label": "01. Small File Fix", "engine": "small_file_pileup", "duration": b1,
                    "spoken_text": "10 hazaar chhoti 2 MB files query slow kar deti hain — compaction se 20 clean Parquet files mein 12x speed milti hai!",
                    "highlight_word": "12x speed", "visual_goal": "Small file pileup vs compaction", "data": {},
                },
                {
                    "id": "b2", "label": "02. SLA Guard", "engine": "sla_countdown_bar", "duration": b2,
                    "spoken_text": "SLA countdown 60 percent cross karte hi warning aur breach par PagerDuty auto-escalate ho jaata hai!",
                    "highlight_word": "PagerDuty", "visual_goal": "SLA countdown breach bar", "data": {},
                },
                {
                    "id": "b3", "label": "03. Retry Jitter", "engine": "retry_jitter_wave", "duration": b3,
                    "spoken_text": "API fail hone par exponential backoff plus random jitter thundering herd crash rokta hai!",
                    "highlight_word": "jitter", "visual_goal": "Exponential backoff wave", "data": {},
                },
                {
                    "id": "b4", "label": "04. DLQ Isolation", "engine": "dlq_magnet_routing", "duration": b4,
                    "spoken_text": "Ek corrupt message ko Dead Letter Queue mein isolate karo taaki poori pipeline kabhi na ruke! Follow karo.",
                    "highlight_word": "Dead Letter Queue", "visual_goal": "DLQ isolates corrupt event", "data": {},
                },
            ],
        }

    # Scenario 0D: PySpark Broadcast Join vs Sort Merge Join
    if any(k in low for k in ["broadcast join", "sort merge", "smj", "spark join"]) or (
        "spark" in low and "join" in low
    ):
        return {
            "title": "Spark Broadcast vs SMJ",
            "subtitle": "Kill Expensive Shuffle Joins",
            "beats": [
                {
                    "id": "b1", "label": "01. Shuffle vs Broadcast", "engine": "spark_join_sim", "duration": b1 + 2,
                    "spoken_text": "Sort Merge Join mein network pe heavy shuffle hota hai, par Broadcast Join chhoti table har worker pe bhejkar shuffle zero karta hai!",
                    "highlight_word": "shuffle zero",
                    "visual_goal": "Animated Sort Merge heavy shuffle vs Broadcast zero shuffle",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. Broadcast vs SMJ", "engine": "comparison_matrix", "duration": b2,
                    "spoken_text": "Chhoti table ko broadcast karne se shuffle zero hota hai; badi tables ke liye Sort Merge Join safe hai!",
                    "highlight_word": "shuffle zero",
                    "visual_goal": "Broadcast Join vs Sort Merge Join matrix",
                    "data": {
                        "cols": ["Factor", "Broadcast", "Sort Merge"],
                        "rows": [
                            ["Shuffle", "None ✓", "Heavy ✕"],
                            ["Table Size", "< 10MB default", "Any TB scale ✓"],
                            ["Speed", "Fastest ✓", "Steady"],
                            ["OOM Risk", "If too big ✕", "Low ✓"],
                        ],
                    },
                },
                {
                    "id": "b3", "label": "03. PySpark Code Fix", "engine": "code_python", "duration": b3,
                    "spoken_text": "Bas chhoti dimension table pe broadcast function wrap karo aur job uda do!",
                    "highlight_word": "broadcast",
                    "visual_goal": "PySpark broadcast() join code",
                    "data": {
                        "tag": "PYSPARK JOIN", "file": "join_opt.py",
                        "lines": [
                            "from pyspark.sql.functions import broadcast",
                            "res = orders_big.join(",
                            "    broadcast(users_small),",
                            '    on="user_id", how="inner"',
                            ")",
                        ],
                        "active_line": 2,
                        "input_title": "INPUT TABLES",
                        "input_rows": [["orders_big", "50 GB"], ["users_small", "8 MB"]],
                        "output_title": "EXECUTION PLAN",
                        "output_rows": [["BroadcastHashJoin", "0 Shuffle ✓"]],
                    },
                },
                {
                    "id": "b4", "label": "04. Real Benchmark", "engine": "metric_duel", "duration": b4,
                    "spoken_text": "Correct join strategy se pipeline time drastically kam hota hai! Follow karo Spark tips ke liye.",
                    "highlight_word": "drastically",
                    "visual_goal": "SMJ vs Broadcast execution bar comparison",
                    "data": {
                        "tag": "SHUFFLE SAVED", "headline": "FAST JOIN ⚡",
                        "left_label": "Sort Merge", "left_val": "18 min", "left_sub": "full shuffle", "left_pct": 92,
                        "right_label": "Broadcast", "right_val": "2 min", "right_sub": "zero shuffle ✓", "right_pct": 20,
                    },
                },
            ],
        }

    # Scenario 0E: Redis Caching Strategies (Cache-Aside vs Write-Through)
    if any(k in low for k in ["cache-aside", "cache aside", "write-through", "write through", "write-back", "caching strateg"]):
        return {
            "title": "Cache-Aside vs Write-Through",
            "subtitle": "Pick the Right Caching Pattern",
            "beats": [
                {
                    "id": "b1", "label": "01. Cache Pattern Flow", "engine": "cache_pattern_sim", "duration": b1 + 2,
                    "spoken_text": "Cache-Aside miss hone par DB se load karta hai, aur Write-Through har write pe Redis aur DB dono sync rakhta hai!",
                    "highlight_word": "Write-Through",
                    "visual_goal": "Side-by-side animated Cache-Aside vs Write-Through packet flow",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. Cache Miss Flow", "engine": "cache_miss", "duration": b2,
                    "spoken_text": "Cache-Aside mein pehle miss hone par app DB se data padhkar Redis mein set karta hai.",
                    "highlight_word": "miss",
                    "visual_goal": "Animated cache miss -> DB -> cache populate flow",
                    "data": {},
                },
                {
                    "id": "b3", "label": "03. Pattern Comparison", "engine": "comparison_matrix", "duration": b3,
                    "spoken_text": "Write-Through har write ko cache aur DB dono mein sync rakhta hai — reads fresh, par writes thode slow!",
                    "highlight_word": "sync",
                    "visual_goal": "Cache-Aside vs Write-Through matrix",
                    "data": {
                        "cols": ["Pattern", "Cache-Aside", "Write-Through"],
                        "rows": [
                            ["Read Miss", "Lazy load", "Rare ✓"],
                            ["Write Speed", "Fast ✓", "Slightly slower"],
                            ["Freshness", "TTL based", "Always fresh ✓"],
                            ["Best Use", "Read-heavy ✓", "Consistent data"],
                        ],
                    },
                },
                {
                    "id": "b4", "label": "04. Design Rule", "engine": "checklist_rules", "duration": b4,
                    "spoken_text": "Read-heavy apps ke liye Cache-Aside, strict freshness ke liye Write-Through lagao! Follow karo.",
                    "highlight_word": "Follow karo",
                    "visual_goal": "Caching rule checklist",
                    "data": {
                        "rules": [
                            "Cache-Aside: great for read-heavy APIs",
                            "Write-Through: keeps cache & DB in sync",
                            "Always set TTL to avoid stale keys",
                            "Handle cache stampede with locks",
                        ]
                    },
                },
            ],
        }

    # Scenario 0F: Apache Kafka vs RabbitMQ (VS mode with real SVG logos)
    if "kafka" in low and "rabbitmq" in low:
        return {
            "title": "Kafka vs RabbitMQ",
            "subtitle": "Event Streaming vs Message Broker",
            "beats": [
                {
                    "id": "b1", "label": "01. VS Hook", "engine": "viral_hook", "duration": b1,
                    "spoken_text": "Kafka ya RabbitMQ — Data Engineering pipeline mein kaunsa kab use karna chahiye?",
                    "highlight_word": "Kafka",
                    "visual_goal": "Kafka vs RabbitMQ clay VS clash with official logos",
                    "data": {
                        "kicker": "🔥 WHO WINS?",
                        "left_brand": "kafka", "left_label": "Kafka",
                        "right_brand": "rabbitmq", "right_label": "RabbitMQ",
                        "headline": "Stream Log vs Smart Broker",
                    },
                },
                {
                    "id": "b2", "label": "02. Kafka Fan-Out", "engine": "fan_out", "duration": b2,
                    "spoken_text": "Kafka events ko disk log mein save karta hai, jise multiple consumers replay kar sakte hain!",
                    "highlight_word": "replay",
                    "visual_goal": "Kafka hub fanning out to 4 consumers",
                    "data": {
                        "hub": {"brand": "kafka", "title": "Kafka Topic", "sub": "Replayable Log"},
                        "targets": [
                            {"brand": "snowflake", "title": "DWH"},
                            {"brand": "spark", "title": "Spark"},
                            {"brand": "redis", "title": "Cache"},
                            {"brand": "gcp", "title": "BI"},
                        ],
                    },
                },
                {
                    "id": "b3", "label": "03. Side-by-Side Matrix", "engine": "comparison_matrix", "duration": b3,
                    "spoken_text": "High throughput aur event replay mein Kafka aage hai; low-latency task queues mein RabbitMQ simple hai.",
                    "highlight_word": "throughput",
                    "visual_goal": "Kafka vs RabbitMQ feature comparison",
                    "data": {
                        "cols": ["Feature", "Kafka", "RabbitMQ"],
                        "rows": [
                            ["Throughput", "1M+ msg/s ✓", "50K msg/s"],
                            ["Event Replay", "Yes (Log) ✓", "No (ACK del)"],
                            ["Routing", "Topic/Part.", "Smart Exch. ✓"],
                            ["Setup", "Heavier", "Easy ✓"],
                        ],
                    },
                },
                {
                    "id": "b4", "label": "04. Final Rule", "engine": "checklist_rules", "duration": b4,
                    "spoken_text": "Analytics aur CDC streaming ke liye Kafka, background jobs ke liye RabbitMQ! Follow karo.",
                    "highlight_word": "CDC streaming",
                    "visual_goal": "Decision checklist",
                    "data": {
                        "rules": [
                            "Use Kafka for high-volume event streams",
                            "Use Kafka when replay & audit matter",
                            "Use RabbitMQ for task queues & routing",
                            "Don't use Kafka just for simple emails",
                        ]
                    },
                },
            ],
        }

    # Scenario 0G: Modern ELT Stack (Airflow + dbt + Snowflake)
    if ("airflow" in low and "dbt" in low) or ("dbt" in low and "snowflake" in low) or ("elt" in low and "dbt" in low):
        return {
            "title": "Airflow + dbt + Snowflake",
            "subtitle": "Modern ELT Pipeline Architecture",
            "beats": [
                {
                    "id": "b1", "label": "01. Modern ELT Flow", "engine": "elt_pipeline_sim", "duration": b1 + 2,
                    "spoken_text": "Airflow schedule karta hai, raw data land hota hai, dbt SQL tests chalata hai aur Snowflake Gold ready hota hai!",
                    "highlight_word": "dbt SQL",
                    "visual_goal": "Animated 4-stage Airflow -> Raw -> dbt -> Snowflake ELT flow",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. Orchestration DAG", "engine": "dag_graph", "duration": b2,
                    "spoken_text": "Airflow pehle raw data load trigger karta hai, aur load pass hone par hi dbt models run karta hai!",
                    "highlight_word": "dbt models",
                    "visual_goal": "DAG execution dependency graph",
                    "data": {},
                },
                {
                    "id": "b3", "label": "03. dbt SQL Transform", "engine": "code_sql", "duration": b3,
                    "spoken_text": "Snowflake compute pe dbt modular SQL, ref lineage aur data quality tests chalata hai.",
                    "highlight_word": "modular SQL",
                    "visual_goal": "dbt SQL model with ref()",
                    "data": {
                        "tag": "DBT MODEL", "file": "mart_revenue.sql",
                        "lines": [
                            "SELECT date_trunc('day', order_ts) AS dt,",
                            "       SUM(amount) AS revenue",
                            "FROM {{ ref('stg_orders') }}",
                            "GROUP BY 1;",
                        ],
                        "active_line": 2,
                        "input_title": "STAGING: stg_orders",
                        "input_rows": [["Raw Load", "Snowflake", "EL done ✓"]],
                        "output_title": "MART: mart_revenue",
                        "output_rows": [["dbt test", "unique+not_null", "PASS ✓"]],
                    },
                },
                {
                    "id": "b4", "label": "04. Stack Responsibilities", "engine": "checklist_rules", "duration": b4,
                    "spoken_text": "Simple rule: Airflow schedule karta hai, dbt transform karta hai, Snowflake compute deta hai! Follow karo.",
                    "highlight_word": "Simple rule",
                    "visual_goal": "Clear separation of concerns",
                    "data": {
                        "rules": [
                            "Airflow → Orchestration, retries & alerts",
                            "dbt → SQL transforms, lineage & tests",
                            "Snowflake → Scalable storage & compute",
                            "Result → Reliable BI tables every morning",
                        ]
                    },
                },
            ],
        }

    # Scenario 0H: Real-time CDC (Debezium + Kafka)
    if any(k in low for k in ["cdc", "debezium", "change data capture", "binlog", "wal log"]):
        return {
            "title": "Real-Time CDC Pipeline",
            "subtitle": "Debezium + Kafka → Snowflake",
            "beats": [
                {
                    "id": "b1", "label": "01. WAL Change Capture", "engine": "cdc_log", "duration": b1 + 1,
                    "spoken_text": "Heavy SELECT queries se DB slow karne ki jagah CDC seedha database WAL log se live changes padhta hai!",
                    "highlight_word": "WAL log",
                    "visual_goal": "Animated CDC WAL stream capturing INSERT/UPDATE/DELETE",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. Kafka Fan-Out", "engine": "fan_out", "duration": b2,
                    "spoken_text": "Debezium events ko Kafka topic mein push karta hai jisse Snowflake, Redis aur analytics sab real-time sync hote hain!",
                    "highlight_word": "Kafka topic",
                    "visual_goal": "Kafka fanning CDC events to Snowflake, Redis, Spark",
                    "data": {
                        "hub": {"brand": "kafka", "title": "Kafka CDC Topic", "sub": "orders.changes"},
                        "targets": [
                            {"brand": "snowflake", "title": "Snowflake"},
                            {"brand": "redis", "title": "Redis"},
                            {"brand": "spark", "title": "Spark"},
                            {"brand": "postgresql", "title": "Audit DB"},
                        ],
                    },
                },
                {
                    "id": "b3", "label": "03. JSON Event Payload", "engine": "json_tree", "duration": b3,
                    "spoken_text": "Har event mein before, after aur op type hota hai — isliye deletes bhi accurate track hote hain!",
                    "highlight_word": "before, after",
                    "visual_goal": "Structured Debezium CDC JSON payload",
                    "data": {
                        "title": "cdc_event.json", "active_line": 2,
                        "lines": ["{", '  "op": "UPDATE",', '  "before": {"amt": 500},', '  "after": {"amt": 750},', '  "ts_ms": 1766680000', "}"],
                    },
                },
                {
                    "id": "b4", "label": "04. Polling vs CDC", "engine": "metric_duel", "duration": b4,
                    "spoken_text": "Hourly batch polling se 2 second real-time latency! Follow karo DE architectures ke liye.",
                    "highlight_word": "2 second",
                    "visual_goal": "Batch polling vs CDC latency comparison",
                    "data": {
                        "tag": "CDC IMPACT", "headline": "REAL-TIME SYNC ⚡",
                        "left_label": "Batch Poll", "left_val": "60 min", "left_sub": "high DB load", "left_pct": 94,
                        "right_label": "Debezium CDC", "right_val": "2 sec", "right_sub": "zero lock ✓", "right_pct": 12,
                    },
                },
            ],
        }

    # Scenario 0I: SQL Window Functions (ROW_NUMBER vs RANK vs DENSE_RANK — Visual-First!)
    if any(k in low for k in ["window function", "row_number", "dense_rank", "rank()", "over("]):
        return {
            "title": "SQL Window Functions",
            "subtitle": "ROW_NUMBER vs RANK vs DENSE_RANK",
            "beats": [
                {
                    "id": "b1", "label": "01. Olympic Medal Tie Demo", "engine": "rank_podium_sim", "duration": b1 + 3,
                    "spoken_text": "Amit aur Neha dono ₹100K par tie hain. ROW_NUMBER alag rank deta hai, RANK position 2 skip karke 3 pe jump karta hai, aur DENSE_RANK 2 hi rakhta hai.",
                    "highlight_word": "silver skip",
                    "visual_goal": "Animated 3-column podium showing Amit, Neha tie, and Raj #3 vs #2",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. GROUP BY vs OVER()", "engine": "group_vs_window_sim", "duration": b2 + 1,
                    "spoken_text": "GROUP BY saari rows ko merge karke ek single row bana deta hai — par OVER() har row ko intact rakhke uska rank add kar deta hai.",
                    "highlight_word": "OVER()",
                    "visual_goal": "Left GROUP BY collapsing into 1 row vs Right OVER() keeping all 4 rows with rank badges",
                    "data": {"sql": "SELECT name, DENSE_RANK() OVER(ORDER BY salary DESC) FROM emp;"},
                },
                {
                    "id": "b3", "label": "03. Exact SQL Query", "engine": "code_sql", "duration": b3 - 1,
                    "spoken_text": "Bas OVER ORDER BY salary DESC likho — teeno ranks ek hi query mein mil jayenge!",
                    "highlight_word": "ORDER BY",
                    "visual_goal": "Clean single-line SQL query matching the 3 visual tracks",
                    "data": {
                        "tag": "SQL INTERVIEW", "file": "ranking.sql",
                        "lines": [
                            "SELECT name, salary,",
                            "  ROW_NUMBER() OVER(ORDER BY salary DESC) rn,",
                            "  RANK() OVER(ORDER BY salary DESC) rnk,",
                            "  DENSE_RANK() OVER(ORDER BY salary DESC) drnk",
                            "FROM employees;",
                        ],
                        "active_line": 3,
                        "input_title": "TIE SCORES",
                        "input_rows": [["100K", "Amit"], ["100K", "Neha"], ["90K", "Raj"]],
                        "output_title": "RAJ (90K) RESULT",
                        "output_rows": [["RN: 3", "RANK: 3", "DENSE: 2 ✓"]],
                    },
                },
                {
                    "id": "b4", "label": "04. Which One When?", "engine": "bank_safety_shield", "duration": max(5, b4 - 1),
                    "spoken_text": "Dedup ke liye ROW_NUMBER, sports leaderboard ke liye RANK, aur 2nd highest salary ke liye DENSE_RANK use karo. Save kar lo.",
                    "highlight_word": "2nd highest",
                    "visual_goal": "3 crisp visual picker cards for when to use each ranking function",
                    "data": {
                        "tag": "WHICH ONE WHEN",
                        "start_label": "Which SQL Rank Function Should I Pick?",
                        "shields": [
                            {"ico": "🔢", "t": "ROW_NUMBER() → 1, 2, 3", "s": "Best for dedup & top-1 per user"},
                            {"ico": "🏆", "t": "RANK() → 1, 1, —, 3", "s": "Best for sports / exam leaderboard"},
                            {"ico": "💰", "t": "DENSE_RANK() → 1, 1, 2 ✓", "s": "Best for 2nd highest salary"},
                        ],
                        "end_label": "✓ Never Fail This SQL Interview Question!",
                    },
                },
            ],
        }

    # Scenario 0J: Python Pandas vs Polars
    if "polars" in low or ("pandas" in low and "vs" in low):
        return {
            "title": "Pandas vs Polars",
            "subtitle": "Processing 10GB CSV in Python",
            "beats": [
                {
                    "id": "b1", "label": "01. RAM Spike vs Lazy Stream", "engine": "memory_vs_lazy_sim", "duration": b1 + 2,
                    "spoken_text": "10GB CSV file pe Pandas saara data RAM mein load karke crash ho jata hai, jabki Polars lazy stream se flat RAM mein uda deta hai!",
                    "highlight_word": "Polars",
                    "visual_goal": "Animated Pandas 98% RAM OOM spike vs Polars 18% flat lazy stream",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. Lazy Polars Code", "engine": "code_python", "duration": b2,
                    "spoken_text": "Polars scan_csv aur lazy evaluation se sirf wahi columns padhta hai jo query ko chahiye!",
                    "highlight_word": "scan_csv",
                    "visual_goal": "Polars lazy scan_csv code",
                    "data": {
                        "tag": "POLARS LAZY", "file": "fast_etl.py",
                        "lines": [
                            "import polars as pl",
                            'df = pl.scan_csv("sales_10gb.csv")',
                            'res = df.filter(pl.col("amt") > 500)',
                            '  .group_by("city").sum().collect()',
                        ],
                        "active_line": 1,
                        "input_title": "SCAN MODE",
                        "input_rows": [["Pandas", "Eager load all", "OOM risk"]],
                        "output_title": "POLARS MODE",
                        "output_rows": [["Lazy Plan", "Predicate pushdown", "✓"]],
                    },
                },
                {
                    "id": "b3", "label": "03. Feature Matrix", "engine": "comparison_matrix", "duration": b3,
                    "spoken_text": "Multi-core CPU, Arrow memory aur low RAM usage ki wajah se bade ETL jobs mein Polars jeetta hai.",
                    "highlight_word": "Arrow memory",
                    "visual_goal": "Pandas vs Polars comparison matrix",
                    "data": {
                        "cols": ["Feature", "Pandas", "Polars"],
                        "rows": [
                            ["Engine", "C / Single-core", "Rust / Multi-core ✓"],
                            ["Execution", "Eager", "Lazy + Optimized ✓"],
                            ["RAM Usage", "High (5–10×)", "Low (2–3×) ✓"],
                            ["Ecosystem", "Huge ML ✓", "Growing fast"],
                        ],
                    },
                },
                {
                    "id": "b4", "label": "04. When to Pick", "engine": "checklist_rules", "duration": b4,
                    "spoken_text": "Quick notebook EDA ke liye Pandas, aur heavy production ETL ke liye Polars pick karo! Follow karo.",
                    "highlight_word": "heavy production",
                    "visual_goal": "Pandas vs Polars picker checklist",
                    "data": {
                        "rules": [
                            "Small files (< 500MB) → Pandas works great",
                            "Large CSV/Parquet (1GB+) → Polars ✓",
                            "Use scan_csv / scan_parquet for lazy mode",
                            "Export back with .to_pandas() if needed",
                        ]
                    },
                },
            ],
        }

    # Scenario 0K: Data Analyst Funnel / Cohort Drop-off
    if any(k in low for k in ["funnel", "drop-off", "dropoff", "checkout", "cohort", "retention", "data analyst"]):
        return {
            "title": "Checkout Funnel Analysis",
            "subtitle": "Where Users Drop Off & Why",
            "beats": [
                {
                    "id": "b1", "label": "01. Live Conversion Funnel", "engine": "funnel_chart", "duration": b1 + 2,
                    "spoken_text": "Data Analyst sirf total revenue nahi dekhta — funnel bana ke dekhta hai ki users kis step pe bhaag rahe hain!",
                    "highlight_word": "funnel",
                    "visual_goal": "Animated E-commerce conversion funnel chart",
                    "data": {
                        "stages": [
                            {"label": "Product Views", "val": "100K (100%)", "w": 98, "bg": "linear-gradient(145deg,#87C5FF,#4A94EE)", "fg": "#0B2542"},
                            {"label": "Add to Cart", "val": "38K (38%)", "w": 80, "bg": "linear-gradient(145deg,#A494FF,#7662EC)", "fg": "#fff"},
                            {"label": "Checkout Page", "val": "14K (14%)", "w": 62, "bg": "linear-gradient(145deg,#FF8E72,#E04836)", "fg": "#fff"},
                            {"label": "Paid Orders", "val": "9.2K (9.2%) ✓", "w": 46, "bg": "linear-gradient(145deg,#5CE6BC,#24A982)", "fg": "#092B20"},
                        ]
                    },
                },
                {
                    "id": "b2", "label": "02. Drop-Off SQL Query", "engine": "code_sql", "duration": b2,
                    "spoken_text": "COUNT DISTINCT user_id se har stage ka conversion rate aur sabse bada leak turant milta hai!",
                    "highlight_word": "conversion rate",
                    "visual_goal": "SQL funnel conversion query",
                    "data": {
                        "tag": "ANALYST SQL", "file": "funnel.sql",
                        "lines": [
                            "SELECT step,",
                            "  COUNT(DISTINCT user_id) AS users,",
                            "  ROUND(100.0 * COUNT(DISTINCT user_id)",
                            "    / FIRST_VALUE(COUNT(DISTINCT user_id)) OVER(), 1) AS pct",
                            "FROM events GROUP BY step;",
                        ],
                        "active_line": 2,
                        "input_title": "BIGGEST LEAK",
                        "input_rows": [["Cart → Checkout", "63% dropped ✕"]],
                        "output_title": "ACTION ITEM",
                        "output_rows": [["Fix hidden shipping", "fee surprise ✓"]],
                    },
                },
                {
                    "id": "b3", "label": "03. Impact Duel", "engine": "metric_duel", "duration": b3,
                    "spoken_text": "Shipping fee surprise hatane se checkout completion direct improve hota hai — yahi asli data storytelling hai!",
                    "highlight_word": "data storytelling",
                    "visual_goal": "Before vs After checkout conversion",
                    "data": {
                        "tag": "BUSINESS IMPACT", "headline": "CONVERSION LIFT",
                        "left_label": "Before Fix", "left_val": "9.2%", "left_sub": "hidden fee", "left_pct": 42,
                        "right_label": "After Fix", "right_val": "12.8%", "right_sub": "transparent ✓", "right_pct": 78,
                    },
                },
                {
                    "id": "b4", "label": "04. Analyst Checklist", "engine": "checklist_rules", "duration": b4,
                    "spoken_text": "Har metric ke saath root cause aur business action do! Follow karo Data Analyst tips ke liye.",
                    "highlight_word": "business action",
                    "visual_goal": "Analyst storytelling checklist",
                    "data": {
                        "rules": [
                            "Track unique users per step (not hits)",
                            "Highlight the single biggest drop-off",
                            "Slice by device, city & payment mode",
                            "End every chart with a clear action",
                        ]
                    },
                },
            ],
        }

    # Scenario 0L: Bank Real Scenario (UPI Fraud Detection & Ledger Reconciliation — Visual-First!)
    if any(k in low for k in ["bank", "upi", "fraud", "ledger", "payment"]):
        return {
            "title": "Bank UPI Fraud & Recon",
            "subtitle": "Geo-Fraud • Ledger Match • Idempotency",
            "beats": [
                {
                    "id": "b1", "label": "01. Impossible Travel Fraud", "engine": "upi_geo_fraud_sim", "duration": b1 + 2,
                    "spoken_text": "10 baje Mumbai mein coffee aur 10:02 pe Delhi se 45 hazaar send — risk score 94 hote hi UPI turant HOLD kar deta hai!",
                    "highlight_word": "risk score 94",
                    "visual_goal": "Animated Mumbai -> Delhi 920km impossible travel arc + risk gauge spiking to 94/100",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. Ledger Recon Match", "engine": "ledger_match_sim", "duration": b2 + 1,
                    "spoken_text": "Shaam ko Bank CBS aur UPI switch har UTR match karte hain — ek bhi missing ya duplicate row mili to pipeline block!",
                    "highlight_word": "missing ya duplicate",
                    "visual_goal": "Side-by-side live UTR matcher catching MISSING and DUP rows",
                    "data": {},
                },
                {
                    "id": "b3", "label": "03. Idempotency Key Magic", "engine": "idempotency_sim", "duration": b3,
                    "spoken_text": "Slow net pe do baar Pay dabane par bhi same idempotency key double debit rok deti hai — balance safe rehta hai!",
                    "highlight_word": "idempotency key",
                    "visual_goal": "Double-tap PAY 500 showing key TXN_99 blocking second debit",
                    "data": {},
                },
                {
                    "id": "b4", "label": "04. 3-Shield Bank Safety", "engine": "bank_safety_shield", "duration": max(5, b4 - 1),
                    "spoken_text": "Fraud score, idempotency key aur T+0 recon gate — yahi teen shields banking safe banate hain! Follow karo.",
                    "highlight_word": "teen shields",
                    "visual_goal": "3-shield visual pipeline protecting every UPI settlement",
                    "data": {},
                },
            ],
        }

    # Scenario 0L: Amazon Redshift Modeling & Query Tuning (DISTKEY, SORTKEY, WLM, COPY Manifest)
    if any(k in low for k in ["redshift", "distkey", "sortkey", "wlm queue"]):
        return {
            "title": "Redshift Query Tuning",
            "subtitle": "DISTKEY • SORTKEY • WLM • COPY",
            "beats": [
                {
                    "id": "b1", "label": "01. Interview Hook", "engine": "clay_diamond_split", "duration": 6,
                    "spoken_text": "Redshift interview mein DISTKEY aur SORTKEY to sab bolte hain — par asli tuning kaise hoti hai? Paanch tricks save kar lo.",
                    "highlight_word": "DISTKEY",
                    "visual_goal": "Diamond split introducing DISTKEY vs SORTKEY",
                    "data": {
                        "tag": "REDSHIFT TUNING",
                        "left_title": "DISTKEY", "left_sub": "Co-locate joins across nodes",
                        "right_title": "SORTKEY", "right_sub": "Prune blocks on range filters",
                    },
                },
                {
                    "id": "b2", "label": "02. DISTKEY Placement", "engine": "cluster_shards", "duration": 7,
                    "spoken_text": "DISTKEY ko highest-frequency join key par lock karo taaki shuffle band ho. Skew ho to EVEN, aur chhoti dimension tables ke liye ALL use karo.",
                    "highlight_word": "shuffle",
                    "visual_goal": "Balanced worker nodes showing zero skew with proper DISTKEY",
                    "data": {
                        "workers": [
                            {"name": "Node 1 (Join Key)", "load": 44, "status": "ok"},
                            {"name": "Node 2 (Join Key)", "load": 46, "status": "ok"},
                            {"name": "Node 3 (Join Key)", "load": 42, "status": "ok"},
                            {"name": "Node 4 (EVEN)", "load": 45, "status": "ok"},
                        ]
                    },
                },
                {
                    "id": "b3", "label": "03. SORTKEY Zone Maps", "engine": "sql_table_sim", "duration": 7,
                    "spoken_text": "SORTKEY ko date ya range filter column par set karo. Zone maps purane blocks skip kar dete hain — query speed double hoti hai.",
                    "highlight_word": "Zone maps",
                    "visual_goal": "Zone map pruning 11 of 12 blocks",
                    "data": {
                        "mode": "pruned",
                        "tag": "ZONE MAP PRUNING",
                        "size": "8 GB",
                        "active_block": "Dec",
                        "stat_left": "1 / 12 Block",
                        "stat_right": "2× Faster ✓",
                    },
                },
                {
                    "id": "b4", "label": "04. WLM & Concurrency", "engine": "comparison_matrix", "duration": 7,
                    "spoken_text": "WLM queues banake Ad-hoc BI aur ETL ko alag rakho. Concurrency scaling on karo taaki BI queries kabhi ETL ko starve na karein.",
                    "highlight_word": "WLM queues",
                    "visual_goal": "ETL queue vs BI queue separation matrix",
                    "data": {
                        "tag": "WLM ISOLATION",
                        "left_head": "ETL Queue", "right_head": "Ad-Hoc BI Queue",
                        "rows": [
                            {"metric": "Memory", "left": "High (batch)", "right": "Balanced"},
                            {"metric": "Concurrency", "left": "2–3 slots", "right": "Auto-scale ON ✓"},
                            {"metric": "Timeout", "left": "Long safe", "right": "Short QMR cap"},
                        ],
                    },
                },
                {
                    "id": "b5", "label": "05. S3 COPY + MERGE", "engine": "code_sql", "duration": 8,
                    "spoken_text": "Data load karne ke liye COPY from S3 with manifest use karo staging table mein, phir idempotent MERGE ya delete-insert chalao.",
                    "highlight_word": "manifest",
                    "visual_goal": "Exact Redshift COPY manifest and MERGE SQL",
                    "data": {
                        "tag": "REDSHIFT LOAD",
                        "file": "redshift_load.sql",
                        "lines": [
                            "COPY stg_orders (id, dt, amt)",
                            "FROM 's3://lake/orders.manifest'",
                            "IAM_ROLE 'arn:aws:iam::role/rs'",
                            "MANIFEST FORMAT AS PARQUET;",
                        ],
                        "active_line": 1,
                        "input_title": "STAGE",
                        "input_rows": [["stg_orders", "Fast parallel COPY"]],
                        "output_title": "FINAL FACT",
                        "output_rows": [["MERGE / DEL+INS", "Idempotent ✓"]],
                    },
                },
                {
                    "id": "b6", "label": "06. Golden Rules", "engine": "checklist_rules", "duration": 6,
                    "spoken_text": "Bas! DISTKEY join pe, SORTKEY date pe, WLM alag, aur COPY with manifest. Yeh tricks yaad rakh — interview ready.",
                    "highlight_word": "interview ready",
                    "visual_goal": "4 crisp Redshift interview rules",
                    "data": {
                        "rules": [
                            "DISTKEY = top join key (or EVEN / ALL)",
                            "SORTKEY = common date / range filter",
                            "WLM queues + Concurrency Scaling ON",
                            "COPY S3 MANIFEST → staging → MERGE",
                        ]
                    },
                },
            ],
        }

    # Scenario 0L2: Step Functions + Glue + Lambda + Athena Orchestration
    if any(k in low for k in ["step functions", "stepfunction", "orchestration", "exponential backoff", "catch branch"]):
        return {
            "title": "Fault-Tolerant AWS Pipeline",
            "subtitle": "Lambda → Glue → Step Functions → Athena",
            "beats": [
                {
                    "id": "b1", "label": "01. Orchestration Hook", "engine": "clay_diamond_split", "duration": 6,
                    "spoken_text": "Lambda, Glue aur Athena to sab use karte hain — par pipeline fail ho jaye to retry aur reconcile kaise karein? Paanch steps save kar lo.",
                    "highlight_word": "reconcile",
                    "visual_goal": "Compare basic pipeline vs fault-tolerant orchestrated flow",
                    "data": {
                        "tag": "ORCHESTRATION",
                        "left_title": "Naive Trigger", "left_sub": "Silent drops & duplicates",
                        "right_title": "Step Functions", "right_sub": "Retries + Catch + Audit ✓",
                    },
                },
                {
                    "id": "b2", "label": "02. Lambda Validation", "engine": "code_python", "duration": 7,
                    "spoken_text": "Pehle Lambda lightweight validation karta hai aur unique batch_id ke saath idempotency key generate karta hai.",
                    "highlight_word": "idempotency key",
                    "visual_goal": "Python Lambda validator creating idempotent batch key",
                    "data": {
                        "tag": "LAMBDA VALIDATE",
                        "file": "validate.py",
                        "lines": [
                            "batch_id = sha256(s3_key + etag)",
                            "if already_processed(batch_id): return",
                            "validate_schema(s3_key)",
                            "return {'batch_id': batch_id}",
                        ],
                        "active_line": 1,
                        "input_title": "INPUT EVENT",
                        "input_rows": [["s3_key + etag", "raw drop"]],
                        "output_title": "GUARDED",
                        "output_rows": [["batch_id", "Unique ✓"]],
                    },
                },
                {
                    "id": "b3", "label": "03. Glue Transform", "engine": "data_table", "duration": 6,
                    "spoken_text": "Heavy lifting ke liye Glue PySpark job raw files ko clean karke partitioned Parquet format mein likhta hai.",
                    "highlight_word": "Parquet",
                    "visual_goal": "Raw CSV to clean partitioned Parquet table",
                    "data": {
                        "tag": "GLUE PYSPARK",
                        "title": "gold_events (Partitioned)",
                        "status": "dt=YYYY-MM-DD",
                        "headers": ["batch_id", "format", "status"],
                        "rows": [
                            {"cells": ["b_901", "raw CSV", "cleaned →"], "state": "ok"},
                            {"cells": ["b_901", "Parquet", "saved ✓"], "state": "good"},
                        ],
                    },
                },
                {
                    "id": "b4", "label": "04. Retry & Catch Flow", "engine": "sequence", "duration": 7,
                    "spoken_text": "Step Functions mein exponential backoff ke saath retry lagao — aur permanent failure pe Catch branch alert bhej ke DLQ mein daal dega.",
                    "highlight_word": "exponential backoff",
                    "visual_goal": "Step Functions Retry -> Catch -> DLQ sequence",
                    "data": {
                        "actors": ["StepFn", "Glue", "DLQ/SNS"],
                        "messages": [
                            {"from": 0, "to": 1, "text": "1. Start Glue Job", "badge": "RUN", "state": "normal"},
                            {"from": 1, "to": 0, "text": "2. Transient Fail", "badge": "RETRY 2x", "state": "hit"},
                            {"from": 0, "to": 2, "text": "3. Catch → Alert", "badge": "SAFE ✓", "state": "ok"},
                        ],
                        "footer": "Zero silent data loss",
                    },
                },
                {
                    "id": "b5", "label": "05. Athena Recon Gate", "engine": "recon_gate", "duration": 6,
                    "spoken_text": "Job complete hote hi Athena row-count aur missing partition reconcile karta hai — data match nahi hua to alert turant.",
                    "highlight_word": "reconcile",
                    "visual_goal": "Source vs target row count reconciliation gate",
                    "data": {
                        "gate_pass": True,
                        "checks": [
                            {"label": "Row Count", "src": "1.24M", "tgt": "1.24M", "ok": True},
                            {"label": "Partitions", "src": "24 hrs", "tgt": "24 hrs", "ok": True},
                            {"label": "Null PKs", "src": "0", "tgt": "0", "ok": True},
                        ],
                    },
                },
                {
                    "id": "b6", "label": "06. Idempotency Guard", "engine": "idempotency_sim", "duration": 6,
                    "spoken_text": "Bas! Control table mein batch_id aur watermark lock rakho — retry kitni bhi baar chale, duplicate zero. Save kar lo.",
                    "highlight_word": "duplicate zero",
                    "visual_goal": "Idempotency key blocking duplicate retry writes",
                    "data": {},
                },
            ],
        }

    # Scenario 0M: AWS Serverless Data Lake (S3 + Glue + Athena)
    if (
        ("athena" in low or "glue" in low or ("aws" in low and "serverless" in low))
        and not any(x in low for x in ["privatelink", "nat", "redshift", "distkey", "sortkey", "step function", "stepfunction", "orchestration"])
    ):
        return {
            "title": "AWS Serverless Data Lake",
            "subtitle": "S3 + Glue Catalog + Athena SQL",
            "beats": [
                {
                    "id": "b1", "label": "01. Serverless Event Flow", "engine": "serverless_event_sim", "duration": b1 + 2,
                    "spoken_text": "Bina ek bhi server manage kiye S3 upload, SQS trigger, Lambda auto-scale aur Athena SQL se poora AWS data lake pay-per-use pe chalta hai!",
                    "highlight_word": "pay-per-use",
                    "visual_goal": "Animated S3 -> EventBridge/SQS -> Lambda -> Athena serverless flow",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. Scan Less = Pay Less", "engine": "sql_table_sim", "duration": b2,
                    "spoken_text": "Athena per TB scan charge karta hai — Parquet plus date partition lagate hi bill 95 percent kam ho jata hai!",
                    "highlight_word": "per TB scan",
                    "visual_goal": "Athena partition pruning saving scan cost",
                    "data": {"mode": "pruned", "tag": "ATHENA PARTITION", "size": "2 GB", "active_block": "Dec", "stat_left": "1 / 12 Block", "stat_right": "95% Saved ✓"},
                },
                {
                    "id": "b3", "label": "03. Athena Partition SQL", "engine": "code_sql", "duration": b3,
                    "spoken_text": "Sirf zaroori columns select karo aur WHERE dt lagao — SELECT star Athena mein mehenga padta hai!",
                    "highlight_word": "SELECT star",
                    "visual_goal": "Cost-efficient Athena SQL",
                    "data": {
                        "tag": "ATHENA SQL", "file": "athena_opt.sql",
                        "lines": [
                            "SELECT order_id, amount",
                            "FROM lake.orders_parquet",
                            "WHERE dt >= '2026-12-01';",
                        ],
                        "active_line": 2,
                        "input_title": "AVOID",
                        "input_rows": [["CSV + SELECT *", "100 GB scanned"]],
                        "output_title": "BEST PRACTICE",
                        "output_rows": [["Parquet + dt", "2 GB scanned ✓"]],
                    },
                },
                {
                    "id": "b4", "label": "04. Cost Checklist", "engine": "checklist_rules", "duration": b4,
                    "spoken_text": "S3 mein Parquet rakho, Glue Catalog maintain karo aur partition pruning zaroor lagao! Follow karo.",
                    "highlight_word": "Parquet",
                    "visual_goal": "AWS lake best practices",
                    "data": {
                        "rules": [
                            "Store Parquet/Iceberg (never raw CSV)",
                            "Compact tiny files (128MB–512MB)",
                            "Partition by date (dt=YYYY-MM-DD)",
                            "Avoid SELECT * in Athena queries",
                        ]
                    },
                },
            ],
        }

    # Scenario 0N: Snowflake Virtual Warehouse Cost Optimization
    if "snowflake" in low and any(k in low for k in ["warehouse", "auto-suspend", "auto suspend", "credit", "cost", "bill"]):
        return {
            "title": "Snowflake Credit Saver",
            "subtitle": "Auto-Suspend & Right-Sizing",
            "beats": [
                {
                    "id": "b1", "label": "01. Auto-Scale & Suspend", "engine": "warehouse_autoscale_sim", "duration": b1 + 2,
                    "spoken_text": "Snowflake warehouse load aane par scale up hota hai, aur 60 second idle hote hi auto-suspend hokar 0 credits bill karta hai!",
                    "highlight_word": "auto-suspend",
                    "visual_goal": "Animated XS -> L -> 2x Clusters -> 60s AUTO-SUSPEND (0 credits)",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. Exact Warehouse SQL", "engine": "code_sql", "duration": b2,
                    "spoken_text": "Warehouse ko AUTO_SUSPEND 60 aur AUTO_RESUME TRUE set karo, plus X-Small se start karo!",
                    "highlight_word": "AUTO_SUSPEND 60",
                    "visual_goal": "ALTER WAREHOUSE SQL command",
                    "data": {
                        "tag": "SNOWFLAKE SQL", "file": "finops.sql",
                        "lines": [
                            "ALTER WAREHOUSE bi_wh SET",
                            "  WAREHOUSE_SIZE = 'XSMALL'",
                            "  AUTO_SUSPEND = 60",
                            "  AUTO_RESUME = TRUE;",
                        ],
                        "active_line": 2,
                        "input_title": "DEFAULT TRAP",
                        "input_rows": [["XL running idle", "16 credits/hr ✕"]],
                        "output_title": "RIGHT-SIZED",
                        "output_rows": [["XS + 60s stop", "1 credit/hr ✓"]],
                    },
                },
                {
                    "id": "b3", "label": "03. Micro-Partition Pruning", "engine": "sql_table_sim", "duration": b3,
                    "spoken_text": "Query mein cluster key aur WHERE filter lagane se कम blocks scan hote hain aur credit aur bachte hain.",
                    "highlight_word": "WHERE filter",
                    "visual_goal": "Snowflake partition pruning",
                    "data": {"mode": "pruned", "tag": "PRUNING", "size": "2 GB", "active_block": "Dec", "stat_left": "1 / 12 Block", "stat_right": "Fast ✓"},
                },
                {
                    "id": "b4", "label": "04. FinOps Checklist", "engine": "checklist_rules", "duration": b4,
                    "spoken_text": "Separate warehouses, resource monitors aur 60s auto-suspend lagao! Follow karo Snowflake tips ke liye.",
                    "highlight_word": "resource monitors",
                    "visual_goal": "Snowflake cost optimization rules",
                    "data": {
                        "rules": [
                            "Set AUTO_SUSPEND = 60 & AUTO_RESUME = TRUE",
                            "Start XSMALL, scale up only if queued",
                            "Set Resource Monitor quota alerts",
                            "Separate BI, ETL & Ad-hoc warehouses",
                        ]
                    },
                },
            ],
        }

    # Scenario 0O: Airflow XCom vs S3 Pass-Through & Dynamic Task Mapping
    if "airflow" in low and any(k in low for k in ["xcom", "dynamic task", "expand", "pass-through", "memory"]):
        return {
            "title": "Airflow XCom Best Practices",
            "subtitle": "Never Push DataFrames in XCom!",
            "beats": [
                {
                    "id": "b1", "label": "01. XCom Trap vs S3 Pointer", "engine": "xcom_vs_s3_sim", "duration": b1 + 2,
                    "spoken_text": "Airflow XCom mein bada DataFrame push karne se metadata DB crash hota hai — S3 pe likho aur sirf tiny URI bhejo!",
                    "highlight_word": "metadata DB",
                    "visual_goal": "Animated 5GB DataFrame choking Airflow DB vs 42-byte S3 URI pointer",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. Dynamic Task Mapping", "engine": "dag_graph", "duration": b2,
                    "spoken_text": "Dynamic task mapping se ek hi template har file ke liye parallel tasks automatically spawn karta hai!",
                    "highlight_word": "Dynamic task",
                    "visual_goal": "Airflow parallel DAG execution",
                    "data": {},
                },
                {
                    "id": "b3", "label": "03. Right Python Code", "engine": "code_python", "duration": b3,
                    "spoken_text": "Data S3 pe likho aur XCom se sirf file path pass karo — pipeline rock solid ban jayegi!",
                    "highlight_word": "file path",
                    "visual_goal": "Airflow TaskFlow returning S3 URI instead of DataFrame",
                    "data": {
                        "tag": "AIRFLOW TASKFLOW", "file": "etl_dag.py",
                        "lines": [
                            "@task",
                            "def extract():",
                            '    path = "s3://lake/raw/dt=today.parquet"',
                            "    df.to_parquet(path)",
                            "    return path  # tiny XCom! ✓",
                        ],
                        "active_line": 4,
                        "input_title": "WRONG ✕",
                        "input_rows": [["return df", "OOM + DB Crash"]],
                        "output_title": "RIGHT ✓",
                        "output_rows": [["return s3_path", "42 bytes XCom"]],
                    },
                },
                {
                    "id": "b4", "label": "04. Golden Rules", "engine": "checklist_rules", "duration": b4,
                    "spoken_text": "XCom mein pointers rakho, S3 mein data, aur retries + SLAs hamesha set rakho! Follow karo.",
                    "highlight_word": "pointers",
                    "visual_goal": "Airflow production checklist",
                    "data": {
                        "rules": [
                            "Pass S3/GCS URIs via XCom (not DataFrames)",
                            "Use .expand() for dynamic parallel files",
                            "Make every task idempotent for safe retries",
                            "Avoid heavy DB queries at DAG parse time",
                        ]
                    },
                },
            ],
        }

    # Scenario 0P: Data Modeling — SCD Type 1 vs SCD Type 2
    if any(k in low for k in ["scd", "slowly changing", "type 1", "type 2", "dimensional model"]):
        return {
            "title": "SCD Type 1 vs Type 2",
            "subtitle": "Keep Full History in Your DWH",
            "beats": [
                {
                    "id": "b1", "label": "01. Type 1 vs Type 2 Live", "engine": "scd_history_timeline_sim", "duration": b1 + 2,
                    "spoken_text": "Customer city Mumbai se Pune badli to Type 1 overwrite karke history mita deta hai — par Type 2 purani row close karke nayi add karta hai!",
                    "highlight_word": "Type 2",
                    "visual_goal": "Side-by-side live SCD Type 1 overwrite vs Type 2 history timeline",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. Type 1 vs Type 2", "engine": "comparison_matrix", "duration": b2,
                    "spoken_text": "Typo fix karne ke liye Type 1 thik hai, par audit aur past revenue analysis ke liye Type 2 zaroori hai.",
                    "highlight_word": "audit",
                    "visual_goal": "SCD Type 1 vs Type 2 comparison",
                    "data": {
                        "cols": ["Feature", "SCD Type 1", "SCD Type 2"],
                        "rows": [
                            ["Action", "Overwrite row", "Close old + Insert ✓"],
                            ["History", "Lost ✕", "Full audit trail ✓"],
                            ["Storage", "Low ✓", "Grows over time"],
                            ["Best For", "Typo fixes", "City / Plan changes ✓"],
                        ],
                    },
                },
                {
                    "id": "b3", "label": "03. MERGE Logic SQL", "engine": "code_sql", "duration": b3,
                    "spoken_text": "Purani row ka is_current FALSE aur end_date set karo, aur nayi row ko TRUE karke insert karo!",
                    "highlight_word": "is_current FALSE",
                    "visual_goal": "SCD Type 2 SQL update + insert pattern",
                    "data": {
                        "tag": "SCD TYPE 2 SQL", "file": "dim_customer.sql",
                        "lines": [
                            "UPDATE dim_customer",
                            "SET end_date = CURRENT_DATE, is_current = FALSE",
                            "WHERE cust_id = 101 AND is_current = TRUE;",
                            "INSERT INTO dim_customer VALUES (101, 'Pune', TRUE);",
                        ],
                        "active_line": 1,
                        "input_title": "OLD ROW",
                        "input_rows": [["101", "Mumbai", "is_current=FALSE"]],
                        "output_title": "NEW ROW",
                        "output_rows": [["101", "Pune", "is_current=TRUE ✓"]],
                    },
                },
                {
                    "id": "b4", "label": "04. Modeling Rules", "engine": "checklist_rules", "duration": b4,
                    "spoken_text": "Surrogate key lagao aur active rows ke liye is_current filter use karo! Follow karo data modeling reels ke liye.",
                    "highlight_word": "Surrogate key",
                    "visual_goal": "Dimensional modeling checklist",
                    "data": {
                        "rules": [
                            "Always use a surrogate key in SCD2",
                            "Track start_date, end_date & is_current",
                            "Never overwrite auditable business fields",
                            "Use Type 1 only for typo corrections",
                        ]
                    },
                },
            ],
        }

    # Scenario 0Q: Security — PII Data Masking & Row-Level Security
    if any(k in low for k in ["pii", "masking", "row-level", "row level", "rbac", "gdpr", "encryption", "data security"]):
        return {
            "title": "PII Masking & RLS Security",
            "subtitle": "Protect Customer Data by Role",
            "beats": [
                {
                    "id": "b1", "label": "01. Role-Based Masking Lens", "engine": "pii_masking_lens_sim", "duration": b1 + 2,
                    "spoken_text": "Analyst ko email aur phone plain text mein kabhi mat dikhao — Dynamic Masking aur RLS se role ke hisaab se data hide karo!",
                    "highlight_word": "Dynamic Masking",
                    "visual_goal": "Animated same table switching from Admin full view to Analyst masked + RLS view",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. Masking Policy SQL", "engine": "code_sql", "duration": b2,
                    "spoken_text": "Ek reusable masking policy bana ke column pe attach kar do — bina extra duplicate views banaye!",
                    "highlight_word": "masking policy",
                    "visual_goal": "Dynamic data masking SQL policy",
                    "data": {
                        "tag": "DATA SECURITY", "file": "mask_pii.sql",
                        "lines": [
                            "CREATE MASKING POLICY mask_email AS (val STRING) ->",
                            "  CASE WHEN CURRENT_ROLE() = 'ADMIN' THEN val",
                            "       ELSE '***@' || SPLIT_PART(val, '@', 2)",
                            "  END;",
                        ],
                        "active_line": 2,
                        "input_title": "ADMIN SEES",
                        "input_rows": [["email", "amit@bank.in"]],
                        "output_title": "ANALYST SEES",
                        "output_rows": [["email", "***@bank.in 🔒"]],
                    },
                },
                {
                    "id": "b3", "label": "03. Network Boundary", "engine": "vpc_network", "duration": b3,
                    "spoken_text": "Masking ke saath DB hamesha private subnet aur RBAC least-privilege pe rakho.",
                    "highlight_word": "least-privilege",
                    "visual_goal": "VPC security boundary",
                    "data": {},
                },
                {
                    "id": "b4", "label": "04. Security Checklist", "engine": "checklist_rules", "duration": b4,
                    "spoken_text": "Zero raw PII in dev, dynamic masking in prod, aur audit logs on! Follow karo security architecture ke liye.",
                    "highlight_word": "audit logs",
                    "visual_goal": "Data warehouse security checklist",
                    "data": {
                        "rules": [
                            "Classify PII columns (email, phone, PAN)",
                            "Apply Dynamic Masking & Row-Level policies",
                            "Enforce RBAC least-privilege access",
                            "Enable immutable query & access audit logs",
                        ]
                    },
                },
            ],
        }

    # Scenario 0R: Networking — AWS PrivateLink vs NAT Gateway
    if any(k in low for k in ["privatelink", "private link", "nat gateway", "egress"]):
        return {
            "title": "PrivateLink vs NAT Gateway",
            "subtitle": "Cut Egress Cost & Stay Private",
            "beats": [
                {
                    "id": "b1", "label": "01. PrivateLink vs NAT Route", "engine": "privatelink_vs_nat_sim", "duration": b1 + 2,
                    "spoken_text": "NAT Gateway traffic public internet pe bhejta hai aur mehenga padta hai — PrivateLink traffic ko backbone mein private rakhta hai!",
                    "highlight_word": "PrivateLink",
                    "visual_goal": "Animated packet flowing NAT public internet vs PrivateLink private backbone",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. Cost & Security Diff", "engine": "comparison_matrix", "duration": b2,
                    "spoken_text": "AWS PrivateLink traffic ko backbone network ke andar private rakhta hai aur security plus cost dono bachata hai!",
                    "highlight_word": "backbone network",
                    "visual_goal": "PrivateLink vs NAT Gateway comparison",
                    "data": {
                        "cols": ["Factor", "NAT Gateway", "PrivateLink"],
                        "rows": [
                            ["Traffic Path", "Public Internet", "AWS Backbone ✓"],
                            ["Data Exposure", "Higher risk", "Private IP only ✓"],
                            ["Large Egress", "Very costly ✕", "Much lower ✓"],
                            ["Best For", "General web out", "S3/Snowflake/APIs ✓"],
                        ],
                    },
                },
                {
                    "id": "b3", "label": "03. Routing Decision", "engine": "flowchart", "duration": b3,
                    "spoken_text": "Internal cloud services ke liye PrivateLink endpoint lagao, sirf external web APIs ke liye NAT rakho.",
                    "highlight_word": "PrivateLink endpoint",
                    "visual_goal": "Network routing decision flowchart",
                    "data": {
                        "start": "Private Subnet Traffic",
                        "condition": "Target = S3 / Snowflake / SaaS?",
                        "yes": "Route via PrivateLink ✓",
                        "no": "Route via NAT Gateway",
                    },
                },
                {
                    "id": "b4", "label": "04. Cloud Network Rules", "engine": "checklist_rules", "duration": b4,
                    "spoken_text": "S3 Gateway Endpoint to free hai — sabse pehle wahi enable karo! Follow karo cloud networking reels ke liye.",
                    "highlight_word": "free hai",
                    "visual_goal": "Cloud networking checklist",
                    "data": {
                        "rules": [
                            "Enable S3 / DynamoDB Gateway Endpoint (FREE!)",
                            "Use PrivateLink for Snowflake & SaaS",
                            "Reserve NAT only for external internet",
                            "Monitor egress GB bills every month",
                        ]
                    },
                },
            ],
        }

    # Scenario 1: SQL Partition Pruning / Full Scan
    if any(k in low for k in ["partition pruning", "full scan", "full table", "sql bill", "100gb"]) or (
        "partition" in low
        and not _has_kw(low, "micro-partition", "iceberg", "kafka", "consumer", "broker", "topic", "stream", "spark", "rebalance")
    ):
        return {
            "title": "SQL Partition Pruning",
            "subtitle": "100GB Full Scan → 2GB Query",
            "beats": [
                {
                    "id": "b1", "label": "01. Cost Trap Hook", "engine": "tradeoff_slider", "duration": b1,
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

    # Scenario 2B: Medallion / Lakehouse
    if _has_kw(low, "medallion", "bronze", "silver", "gold", "lakehouse", "delta lake"):
        return {
            "title": "Medallion Architecture",
            "subtitle": "Bronze → Silver → Gold Layers",
            "beats": [
                {"id": "b1", "label": "01. Bronze Raw", "engine": "medallion_stack", "duration": b1,
                 "spoken_text": "Bronze layer mein raw data bina change kiye save hota hai.",
                 "highlight_word": "Bronze layer", "visual_goal": "Bronze slab glowing", "data": {"active_layer": 0}},
                {"id": "b2", "label": "02. Silver Clean", "engine": "medallion_stack", "duration": b2,
                 "spoken_text": "Silver layer mein nulls, duplicates aur schema issues clean hote hain.",
                 "highlight_word": "Silver layer", "visual_goal": "Silver slab glowing", "data": {"active_layer": 1}},
                {"id": "b3", "label": "03. Gold Ready", "engine": "medallion_stack", "duration": b3,
                 "spoken_text": "Gold layer mein business ready KPIs aur dashboards ke tables milte hain.",
                 "highlight_word": "Gold layer", "visual_goal": "Gold slab glowing", "data": {"active_layer": 2}},
                {"id": "b4", "label": "04. Lakehouse Flow", "engine": "s_curve", "duration": b4,
                 "spoken_text": "Isse pipeline clean, debuggable aur fast banti hai! Follow karo.",
                 "highlight_word": "fast", "visual_goal": "S-curve recap",
                 "data": {"active_step": 2, "nodes": [
                     {"brand": "postgresql", "title": "Raw CSV", "desc": "Ingest"},
                     {"brand": "databricks", "title": "Bronze", "desc": "Raw Delta"},
                     {"brand": "spark", "title": "Silver", "desc": "Clean & Dedup"},
                     {"brand": "snowflake", "title": "Gold BI", "desc": "KPI Marts"},
                 ]}},
            ],
        }

    # Scenario 2C: Sequence / Caching / Redis
    if any(k in low for k in ["sequence", "redis", "cache hit", "api latency", "caching"]):
        return {
            "title": "Redis Cache Hit Flow",
            "subtitle": "How APIs Reply in 4ms",
            "beats": [
                {"id": "b1", "label": "01. API Request", "engine": "sequence", "duration": b1,
                 "spoken_text": "Jab user profile mangta hai to API pehle Redis cache check karta hai.",
                 "highlight_word": "Redis cache", "visual_goal": "Step 1 & 2 lifelines", "data": {"visible_steps": 2}},
                {"id": "b2", "label": "02. Cache HIT!", "engine": "sequence", "duration": b2,
                 "spoken_text": "Agar data Redis mein mil gaya to sirf 4 millisecond mein jawab aa jata hai!",
                 "highlight_word": "4 millisecond", "visual_goal": "Cache HIT glowing yellow", "data": {"visible_steps": 3}},
                {"id": "b3", "label": "03. Full Response", "engine": "sequence", "duration": b3,
                 "spoken_text": "Database pe load zero aur app lightning fast!",
                 "highlight_word": "zero", "visual_goal": "All 4 sequence steps visible", "data": {"visible_steps": 4}},
                {"id": "b4", "label": "04. Latency Duel", "engine": "metric_duel", "duration": b4,
                 "spoken_text": "DB query 180ms vs Redis 4ms! Follow karo aise system design reels ke liye.",
                 "highlight_word": "4ms", "visual_goal": "180ms vs 4ms comparison",
                 "data": {"tag": "CACHE IMPACT", "headline": "45× FASTER ⚡",
                          "left_label": "Direct DB", "left_val": "180ms", "left_sub": "SQL query", "left_pct": 94,
                          "right_label": "Redis Hit", "right_val": "4ms", "right_sub": "in-memory ✓", "right_pct": 14}},
            ],
        }

    # Scenario 2D: Star Schema / ER Diagram
    if any(k in low for k in ["star schema", "er diagram", "fact table", "data model", "dimension"]):
        return {
            "title": "Star Schema Explained",
            "subtitle": "Fact + Dimension Tables",
            "beats": [
                {"id": "b1", "label": "01. Star Schema", "engine": "er_schema", "duration": b1 + b2,
                 "spoken_text": "Star schema mein center mein fact orders aur charo taraf dimension tables hote hain.",
                 "highlight_word": "fact orders", "visual_goal": "Star schema diagram", "data": {}},
                {"id": "b2", "label": "02. Query Plan", "engine": "query_plan", "duration": b3,
                 "spoken_text": "Joins kam hone ki wajah se analytics query super fast chalti hai.",
                 "highlight_word": "super fast", "visual_goal": "Bottom-up execution plan", "data": {}},
                {"id": "b3", "label": "03. Benchmark", "engine": "metric_duel", "duration": b4,
                 "spoken_text": "Normalized 8 joins se 3 joins — BI dashboard instant!",
                 "highlight_word": "instant", "visual_goal": "Speedup bars",
                 "data": {"tag": "MODELING WIN", "headline": "5× FASTER BI",
                          "left_label": "Normalized", "left_val": "8 joins", "left_sub": "slow", "left_pct": 90,
                          "right_label": "Star Schema", "right_val": "3 joins", "right_sub": "fast ✓", "right_pct": 38}},
            ],
        }

    # Scenario 2E: Airflow / dbt DAG
    if any(k in low for k in ["airflow", "dag", "retry", "orchestrat", "workflow"]):
        return {
            "title": "Airflow DAG & Retry",
            "subtitle": "Fault-Tolerant Pipelines",
            "beats": [
                {"id": "b1", "label": "01. Daily DAG", "engine": "dag_graph", "duration": b1 + b2,
                 "spoken_text": "Airflow DAG mein agar koi task fail ho jaye to auto retry usse bacha leta hai.",
                 "highlight_word": "auto retry", "visual_goal": "DAG with retry node", "data": {}},
                {"id": "b2", "label": "02. Job Lifecycle", "engine": "state_machine", "duration": b3,
                 "spoken_text": "Har task Pending se Running, phir Success ya Retry state mein jump karta hai.",
                 "highlight_word": "Retry state", "visual_goal": "State machine transitions",
                 "data": {"states": ["QUEUED", "RUNNING", "SUCCESS", "RETRY"], "events": ["trigger", "pass", "error"]}},
                {"id": "b3", "label": "03. Reliability", "engine": "metric_duel", "duration": b4,
                 "spoken_text": "Manual midnight fixes khatam! Follow karo DE tips ke liye.",
                 "highlight_word": "khatam", "visual_goal": "Manual vs Automated uptime",
                 "data": {"tag": "OPS WIN", "headline": "99.9% SLA",
                          "left_label": "Manual Cron", "left_val": "88%", "left_sub": "fragile", "left_pct": 62,
                          "right_label": "Airflow DAG", "right_val": "99.9%", "right_sub": "auto-heal ✓", "right_pct": 96}},
            ],
        }

    # Scenario 2F: Data Skew / Spark Shards (Complete 5-Beat Teaching Reel!)
    if _has_kw(low, "skew", "shuffle", "salting", "oom") or (_has_kw(low, "worker") and not _has_kw(low, "airflow", "celery", "dag")):
        return {
            "title": "Spark Data Skew Fix",
            "subtitle": "Root Cause → Salting → PySpark Code",
            "beats": [
                {
                    "id": "b1", "label": "01. The Skew Trap", "engine": "cluster_shards", "duration": 6,
                    "spoken_text": "Spark mein 99 tasks 10 second mein complete ho jate hain — par ek akela task 96 percent load lekar stuck ho jata hai. Isko Data Skew kehte hain.",
                    "highlight_word": "Data Skew",
                    "visual_goal": "Worker 2 overloaded red bar at 96% while others sit idle",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. Why It Happens", "engine": "data_table", "duration": 8,
                    "spoken_text": "Aisa kyun hota hai? Jab kisi ek hot key — jaise NULL ya guest user zero — ke crore rows same partition par hash ho jate hain.",
                    "highlight_word": "hot key",
                    "visual_goal": "Sample orders table showing repeated NULL/0 hot key rows in red",
                    "data": {
                        "tag": "ROOT CAUSE",
                        "title": "orders_raw (Skewed Key)",
                        "status": "90% rows → 1 key!",
                        "headers": ["order_id", "user_id", "target"],
                        "rows": [
                            {"cells": ["101", "NULL (hot!)", "Worker 2"], "state": "bad"},
                            {"cells": ["102", "NULL (hot!)", "Worker 2"], "state": "bad"},
                            {"cells": ["103", "NULL (hot!)", "Worker 2"], "state": "bad"},
                            {"cells": ["104", "u_482", "Worker 1"], "state": "ok"},
                        ],
                    },
                },
                {
                    "id": "b3", "label": "03. The Salting Trick", "engine": "data_skew_salting_sim", "duration": 9,
                    "spoken_text": "Solution simple hai: Salting. Hot key ke aage random number zero se teen jod do. Ab wahi ek key chaaron workers mein equally split ho jati hai.",
                    "highlight_word": "Salting",
                    "visual_goal": "Before skew (96%) transforming into balanced 4-worker load after adding _0.._3 salt",
                    "data": {
                        "workers": ["Worker 1", "Worker 2", "Worker 3", "Worker 4"],
                        "before_loads": [14, 96, 12, 15],
                        "after_loads": [38, 41, 37, 39],
                        "before_banner": "⚠️ 1 Hot Key → Worker 2 at 96% (OOM!)",
                        "after_banner": "🧂 SALTED: key_0..key_3 → Balanced ✓",
                        "code": 'salt_key = concat(user_id, "_", rand_0_to_3)',
                    },
                },
                {
                    "id": "b4", "label": "04. PySpark Code", "engine": "code_python", "duration": 9,
                    "spoken_text": "Code mein bas do steps: pehle salt key par groupBy karo, aur phir original user_id par final sum nikaal lo. Zero OOM crash.",
                    "highlight_word": "groupBy",
                    "visual_goal": "Clean 2-phase salting aggregation in PySpark",
                    "data": {
                        "tag": "PYSPARK SALTING",
                        "file": "fix_skew.py",
                        "lines": [
                            "df = df.withColumn('salt', (rand()*4).cast('int'))",
                            "p1 = df.groupBy('user_id', 'salt').sum('amt')",
                            "final = p1.groupBy('user_id').sum('sum(amt)')",
                            "# Bonus: spark.sql.adaptive.skewJoin.enabled=true",
                        ],
                        "active_line": 1,
                        "input_title": "BEFORE (1 KEY)",
                        "input_rows": [["NULL", "90M rows → W2"]],
                        "output_title": "AFTER (4 SALTS)",
                        "output_rows": [["NULL_0..3", "22M each ✓"]],
                    },
                },
                {
                    "id": "b5", "label": "05. Result & Pro Tip", "engine": "metric_duel", "duration": 6,
                    "spoken_text": "Jo job 45 minute lekar crash ho raha tha, ab 4 minute mein smoothly finish! Aur join skew ke liye Spark AQE on rakhna mat bhulo. Save kar lo.",
                    "highlight_word": "4 minute",
                    "visual_goal": "45 min vs 4 min speedup comparison",
                    "data": {
                        "tag": "SPARK TUNING", "headline": "11× FASTER ⚡",
                        "left_label": "Skewed", "left_val": "45 min", "left_sub": "OOM risk", "left_pct": 94,
                        "right_label": "Salted", "right_val": "4 min", "right_sub": "balanced ✓", "right_pct": 16,
                    },
                },
            ],
        }

    # Scenario 2G: Recon Gate / Data Quality Reconciliation
    if any(k in low for k in ["recon", "reconcil", "mismatch", "row count", "data quality", "dq gate"]):
        return {
            "title": "Data Recon Gate",
            "subtitle": "Never Promote Bad Data to Gold",
            "beats": [
                {"id": "b1", "label": "01. Silent Data Loss", "engine": "recon_gate", "duration": b1 + b2,
                 "spoken_text": "Migration ke baad agar row count match na ho to recon gate turant pipeline rok deta hai!",
                 "highlight_word": "recon gate", "visual_goal": "Blocked mismatch gate",
                 "data": {"gate_pass": False, "checks": [
                     {"label": "Row Count Match", "src": "1,000,450", "tgt": "999,820", "ok": False},
                     {"label": "Total Amount SUM", "src": "₹48.2L", "tgt": "₹47.9L", "ok": False},
                     {"label": "Null Primary Keys", "src": "0", "tgt": "14", "ok": False},
                 ]}},
                {"id": "b2", "label": "02. All Checks Pass", "engine": "recon_gate", "duration": b3,
                 "spoken_text": "Bug fix hone ke baad jab count, sum aur nulls match hon tabhi Gold table open hota hai!",
                 "highlight_word": "Gold table", "visual_goal": "Green open recon gate", "data": {"gate_pass": True}},
                {"id": "b3", "label": "03. Golden Rules", "engine": "checklist_rules", "duration": b4,
                 "spoken_text": "Finance pipelines mein recon gate zaroor lagao! Follow karo.",
                 "highlight_word": "zaroor", "visual_goal": "Data quality checklist",
                 "data": {"rules": ["Check source vs target row count", "Compare SUM / Hash checksums", "Block Gold load on mismatch", "Alert Slack/Teams automatically"]}},
            ],
        }

    # Scenario 2H: Lineage Map / Blast Radius
    if _has_kw(low, "lineage", "blast radius", "upstream", "downstream", "schema change"):
        return {
            "title": "Data Lineage & Impact",
            "subtitle": "Track Column Blast Radius",
            "beats": [
                {"id": "b1", "label": "01. Blast Radius", "engine": "lineage_map", "duration": b1 + b2,
                 "spoken_text": "Ek raw column change hone se kaunse tables aur BI dashboards tootenge, lineage turant dikhata hai!",
                 "highlight_word": "lineage", "visual_goal": "Lineage map blast radius", "data": {}},
                {"id": "b2", "label": "02. Safe Diff Check", "engine": "diff_compare", "duration": b3,
                 "spoken_text": "Deploy se pehle SQL diff aur staging check zaroor run karo.",
                 "highlight_word": "SQL diff", "visual_goal": "Old vs new column SQL",
                 "data": {"old_lines": ["- SELECT amt FROM orders_raw"], "new_lines": ["+ SELECT COALESCE(net_amt, amt) AS net_amt"]}},
                {"id": "b3", "label": "03. CI/CD Guard", "engine": "git_flow", "duration": b4,
                 "spoken_text": "Automated checks se production safe! Follow karo aise DE tips ke liye.",
                 "highlight_word": "production safe", "visual_goal": "PR CI checks", "data": {}},
            ],
        }

    # Scenario 2I: VPC Network / Cloud Security
    if _has_kw(low, "vpc", "subnet", "firewall", "private endpoint", "security group", "nat gateway"):
        return {
            "title": "Cloud VPC Security",
            "subtitle": "Public vs Private Subnets",
            "beats": [
                {"id": "b1", "label": "01. VPC Boundaries", "engine": "vpc_network", "duration": b1 + b2,
                 "spoken_text": "Production database ko kabhi public subnet mein mat rakho — hamesha private subnet mein lock karo!",
                 "highlight_word": "private subnet", "visual_goal": "Nested VPC Clay diagram", "data": {}},
                {"id": "b2", "label": "02. Traffic Rules", "engine": "flowchart", "duration": b3,
                 "spoken_text": "Sirf verified HTTPS traffic API Gateway se andar jata hai, baki sab block!",
                 "highlight_word": "block", "visual_goal": "Firewall decision flow",
                 "data": {"start": "Incoming Traffic", "condition": "Valid TLS + SG Rule?", "yes": "Allow Private Link", "no": "DROP (403)"}},
                {"id": "b3", "label": "03. Checklist", "engine": "checklist_rules", "duration": b4,
                 "spoken_text": "Security first architecture! Follow karo system design reels ke liye.",
                 "highlight_word": "Security first", "visual_goal": "Security checklist",
                 "data": {"rules": ["Keep DB in Private Subnet", "Allow only least-privilege SG", "Use Private Link / VPC Peering", "Audit all access logs"]}},
            ],
        }

    # Scenario 2J: AI Agent Loop / MCP / RAG
    if _has_kw(low, "agent", "mcp", "rag", "tool call", "gemini agent", "langchain", "llm loop"):
        return {
            "title": "How AI Agents Work",
            "subtitle": "Reason → Tool Call → Observe",
            "beats": [
                {"id": "b1", "label": "01. Goal & Plan", "engine": "agent_loop", "duration": b1,
                 "spoken_text": "AI agent sirf jawab nahi deta — wo goal samajhkar plan banata hai!",
                 "highlight_word": "plan", "visual_goal": "Agent loop step 1-2", "data": {"active_step": 1}},
                {"id": "b2", "label": "02. Tool Execution", "engine": "agent_loop", "duration": b2,
                 "spoken_text": "Phir wo khud SQL ya API tool call karke real data lekar aata hai!",
                 "highlight_word": "tool call", "visual_goal": "Agent loop step 3", "data": {"active_step": 2}},
                {"id": "b3", "label": "03. JSON Payload", "engine": "json_tree", "duration": b3,
                 "spoken_text": "Result verify karke structured JSON mein final answer return karta hai!",
                 "highlight_word": "JSON", "visual_goal": "Structured tool response",
                 "data": {"title": "tool_result.json", "active_line": 2, "lines": ["{", '  "tool": "run_sql",', '  "rows": 142,', '  "status": "verified"', "}"]}},
                {"id": "b4", "label": "04. Verified Answer", "engine": "agent_loop", "duration": b4,
                 "spoken_text": "Aise autonomous AI agents kaam 10x fast karte hain! Follow karo.",
                 "highlight_word": "10x fast", "visual_goal": "Agent loop completed", "data": {"active_step": 3}},
            ],
        }

    # Scenario 2: Mixed Code + Sample Data + Output
    if _has_kw(low, "duplicate", "dedup", "group by", "pyspark", "pandas"):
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

    # Scenario 3: Dynamic Topic-Driven Director (ZERO cookie-cutter 4-beat vertical_stack!)
    clean_topic = (topic or "Modern Tech Architecture").strip()
    # Strip leading prompt verbs ("Explain DPDPA" -> "DPDPA") so narration sounds human!
    display_topic = re.sub(r"^(?:explain|describe|what\s+is|tell\s+me\s+about|how\s+does|teach\s+me)\s+", "", clean_topic, flags=re.IGNORECASE).strip() or clean_topic
    words_t = [w for w in re.findall(r"[A-Za-z0-9_+.-]+", display_topic) if len(w) >= 2]
    short_title = display_topic[:36].strip() or "Tech Deep Dive"
    is_compliance = any(k in low for k in ["dpdpa", "gdpr", "hipaa", "pci", "soc2", "soc 2", "iso 27001", "rbi", "compliance", "privacy", "consent", "data protection", "regulation", "penalty"])
    if is_compliance:
        return {
            "title": f"{short_title} Compliance"[:36],
            "subtitle": "Privacy Rules • Consent • Governance",
            "beats": [
                {
                    "id": "b1", "label": "01. Why It Matters", "engine": "clay_diamond_split", "duration": 6,
                    "spoken_text": f"Aaj simple Hinglish mein samajhte hain ki {display_topic} kya hai aur har company ko iske rules follow karna kyun zaroori hai.",
                    "highlight_word": display_topic.split()[0],
                    "visual_goal": "Overview of compliance obligations",
                    "data": {
                        "tag": "COMPLIANCE",
                        "left_title": "Non-Compliant", "left_sub": "Heavy fines & trust loss",
                        "right_title": f"{short_title} Ready", "right_sub": "Consent + Security + Audit ✓",
                    },
                },
                {
                    "id": "b2", "label": "02. Core Pillars", "engine": "pyramid_tier", "duration": 7,
                    "spoken_text": f"{display_topic} mein user consent, purpose limitation, data minimization aur clear accountability sabse important pillars hote hain.",
                    "highlight_word": "consent",
                    "visual_goal": "Core governance pillars pyramid",
                    "data": {"title": f"{short_title} Pillars"},
                },
                {
                    "id": "b3", "label": "03. Governance Flow", "engine": "checklist_rules", "duration": 7,
                    "spoken_text": "Data collect karne se pehle explicit consent lo, PII encrypt aur mask karo, aur user deletion requests time pe process karo.",
                    "highlight_word": "PII encrypt",
                    "visual_goal": "Actionable compliance checklist",
                    "data": {
                        "rules": [
                            "Take clear, explicit user consent first",
                            "Encrypt & mask sensitive PII fields",
                            "Honor user data deletion & access requests",
                            "Maintain audit logs & breach alerts",
                        ]
                    },
                },
                {
                    "id": "b4", "label": "04. Safe Takeaway", "engine": "kpi_quad", "duration": 6,
                    "spoken_text": f"{display_topic} ko sirf legal checklist mat samjho — yeh user trust aur safe data engineering ki foundation hai. Save kar lo.",
                    "highlight_word": "user trust",
                    "visual_goal": "4 key compliance outcomes",
                    "data": {},
                },
            ],
        }
    # Scenario 2K: Git rebase / merge / branching
    if _has_kw(low, "git", "rebase", "cherry-pick"):
        return {
            "title": short_title,
            "subtitle": "Clean History vs Merge Commits",
            "beats": [
                {
                    "id": "b1", "label": "01. Git Branch Graph", "engine": "git_flow", "duration": 7,
                    "spoken_text": f"Aaj {display_topic} ko simple branch graph se samajhte hain — dono ka history result ekdam alag hota hai.",
                    "highlight_word": "branch graph",
                    "visual_goal": "Git branch graph showing commits moving vs merging",
                    "data": {"title": short_title},
                },
                {
                    "id": "b2", "label": "02. Diff & History View", "engine": "diff_compare", "duration": 8,
                    "spoken_text": "Merge ek naya merge commit banakar dono branches jodta hai, jabki rebase aapke commits ko main ke upar cleanly replay karta hai.",
                    "highlight_word": "rebase",
                    "visual_goal": "Side-by-side merge commit vs linear rebased history",
                    "data": {
                        "old_lines": ["- merge: keeps branch bubble", "- git merge main -> merge commit"],
                        "new_lines": ["+ rebase: linear clean history", "+ git rebase main -> replayed commits"],
                    },
                },
                {
                    "id": "b3", "label": "03. When to Pick What", "engine": "comparison_matrix", "duration": 7,
                    "spoken_text": "Shared branches par hamesha merge safe hai, par apni private feature branch ko PR se pehle rebase karna best practice hai.",
                    "highlight_word": "Shared branches",
                    "visual_goal": "Git merge vs rebase decision matrix",
                    "data": {
                        "cols": ["Factor", "git merge", "git rebase"],
                        "rows": [
                            ["History", "Preserves branches", "Linear & clean ✓"],
                            ["Shared Branch", "Safe ✓", "Risky (force-push)"],
                            ["Conflicts", "Once at merge", "Per replayed commit"],
                            ["Best For", "Team main/dev", "Local feature PRs ✓"],
                        ],
                    },
                },
                {
                    "id": "b4", "label": "04. Golden Rule", "engine": "checklist_rules", "duration": 6,
                    "spoken_text": "Golden rule yaad rakho — kabhi bhi pushed shared branch ko rebase mat karo. Save kar lo.",
                    "highlight_word": "shared branch",
                    "visual_goal": "Safe git workflow checklist",
                    "data": {
                        "rules": [
                            "Rebase only your local feature branches",
                            "Never rebase main or shared team branches",
                            "Use merge commits to preserve release context",
                            "Force-push safely with --force-with-lease",
                        ]
                    },
                },
            ],
        }

    is_vs = bool(re.search(r"\b(vs|versus|or|compared|difference between)\b", low))
    is_why = any(k in low for k in ["why", "fail", "error", "crash", "slow", "issue", "trap", "mistake", "fix", "problem"])
    is_how = any(k in low for k in ["how", "work", "internal", "behind", "explain", "architecture", "design", "flow"])

    if is_vs:
        if re.search(r"\b(?:vs\.?|versus)\b", display_topic, flags=re.IGNORECASE):
            parts = re.split(r"\b(?:vs\.?|versus)\b", display_topic, maxsplit=1, flags=re.IGNORECASE)
        else:
            m_btw = re.search(r"between\s+(.+?)\s+and\s+([^?.!]+)", display_topic, flags=re.IGNORECASE)
            parts = [m_btw.group(1), m_btw.group(2)] if m_btw else re.split(r"\bor\b", display_topic, maxsplit=1, flags=re.IGNORECASE)
        left_name = (parts[0].strip()[:18] if len(parts) >= 1 and parts[0].strip() else (matched[0].title() if matched else "Option A"))
        right_name = (parts[1].strip()[:18] if len(parts) >= 2 and parts[1].strip() else (matched[1].title() if len(matched) > 1 else "Option B"))
        return {
            "title": f"{left_name} vs {right_name}"[:36],
            "subtitle": "Real-World Tradeoffs & When to Pick What",
            "beats": [
                {
                    "id": "b1", "label": f"01. {left_name} vs {right_name}", "engine": "clay_diamond_split", "duration": 6,
                    "spoken_text": f"Aaj simple mein samajhte hain — {left_name} aur {right_name} mein asli difference kya hai aur interview mein kya bolna chahiye.",
                    "highlight_word": right_name,
                    "visual_goal": "Diamond split comparing both technologies side by side",
                    "data": {
                        "tag": "TECH FACE-OFF",
                        "left_title": left_name, "left_sub": "Strength & primary use",
                        "right_title": right_name, "right_sub": "Key advantage & scale",
                    },
                },
                {
                    "id": "b2", "label": "02. Core Difference", "engine": "comparison_matrix", "duration": 8,
                    "spoken_text": f"{left_name} apne core strengths ke liye best hai, jabki {right_name} alag workload pattern mein better perform karta hai.",
                    "highlight_word": "workload",
                    "visual_goal": "Side-by-side matrix comparing speed, scale, and use case",
                    "data": {
                        "tag": "HEAD TO HEAD",
                        "left_head": left_name, "right_head": right_name,
                        "rows": [
                            {"metric": "Primary Goal", "left": "Core workload", "right": "Specialized scale"},
                            {"metric": "Speed", "left": "Fast setup", "right": "High throughput"},
                            {"metric": "Best For", "left": "Daily production", "right": "Heavy pipelines"},
                        ],
                    },
                },
                {
                    "id": "b3", "label": "03. How They Interact", "engine": "venn_overlap", "duration": 7,
                    "spoken_text": f"Production systems mein aksar dono compete nahi karte — sahi jagah par {left_name} aur {right_name} saath mein best result dete hain.",
                    "highlight_word": "saath mein",
                    "visual_goal": "Venn overlap showing shared capabilities",
                    "data": {"left": left_name, "right": right_name, "center": "Modern Stack"},
                },
                {
                    "id": "b4", "label": "04. Tradeoff Meter", "engine": "tradeoff_slider", "duration": 7,
                    "spoken_text": f"Agar priority simplicity aur fast launch hai to {left_name} pick karo. Agar extreme scale chahiye to {right_name} better choice hai.",
                    "highlight_word": "priority",
                    "visual_goal": "Balance slider showing exact decision tradeoff",
                    "data": {"left": left_name, "right": right_name, "label": "Pick Based on Workload"},
                },
                {
                    "id": "b5", "label": "05. Decision Rules", "engine": "checklist_rules", "duration": 6,
                    "spoken_text": f"Interview ya design review mein hamesha workload, latency aur cost bolke {left_name} ya {right_name} choose karo. Save kar lo.",
                    "highlight_word": "Save kar lo",
                    "visual_goal": "Actionable decision checklist",
                    "data": {
                        "rules": [
                            f"Use {left_name} for core simplicity & fast delivery",
                            f"Use {right_name} when workload demands extra scale",
                            "Measure latency, cost & maintenance before locking",
                            "Combine both when requirements clearly split",
                        ]
                    },
                },
            ],
        }

    if is_why:
        return {
            "title": short_title,
            "subtitle": "Root Cause → Impact → Clean Fix",
            "beats": [
                {
                    "id": "b1", "label": "01. What Goes Wrong", "engine": "terminal_error", "duration": 6,
                    "spoken_text": f"{clean_topic} mein sabse bada trap tab aata hai jab scale badhta hai aur system silently bottleneck ban jata hai.",
                    "highlight_word": "bottleneck",
                    "visual_goal": "Error alert explaining real production failure",
                    "data": {},
                },
                {
                    "id": "b2", "label": "02. Root Cause Breakdown", "engine": "heatmap_grid", "duration": 7,
                    "spoken_text": "Root cause aksar ek hidden hot spot ya wrong config hota hai jo normal testing mein dikhai nahi deta.",
                    "highlight_word": "hot spot",
                    "visual_goal": "Heatmap highlighting bottleneck zone",
                    "data": {},
                },
                {
                    "id": "b3", "label": "03. Fix Architecture", "engine": pick_smart_clay_engine(clean_topic, detect_domain(clean_topic)), "duration": 8,
                    "spoken_text": f"Isko solve karne ke liye architecture mein proper guardrails aur smart routing add karni padti hai.",
                    "highlight_word": "guardrails",
                    "visual_goal": "Domain-specific visual simulator showing the fix",
                    "data": {},
                },
                {
                    "id": "b4", "label": "04. Safe Checklist", "engine": "checklist_rules", "duration": 6,
                    "spoken_text": "Production deploy karne se pehle monitoring, alerts aur fallback limits hamesha verify karo. Save kar lo.",
                    "highlight_word": "verify karo",
                    "visual_goal": "Production checklist",
                    "data": {
                        "rules": [
                            "Identify the real bottleneck with metrics",
                            "Add retries, timeouts & circuit limits",
                            "Test at realistic peak production load",
                            "Monitor alerting before shipping live",
                        ]
                    },
                },
            ],
        }

    # Dynamic Concept / How-It-Works / Deep Dive (5 varied engines rotated by topic hash!)
    topic_hash = sum(ord(c) for c in clean_topic)
    opener_pool = ["radial_hub", "pyramid_tier", "kpi_quad", "quote_myth", "clay_diamond_split"]
    mid_pool = ["sequence", "state_machine", "funnel_chart", "kanban_board", "heatmap_grid"]
    opener = opener_pool[topic_hash % len(opener_pool)]
    mid_eng = mid_pool[(topic_hash // 3) % len(mid_pool)]
    smart_eng = pick_smart_clay_engine(clean_topic, detect_domain(clean_topic), exclude={opener, mid_eng})

    beats = [
        {
            "id": "b1", "label": "01. Core Idea", "engine": opener, "duration": 6,
            "spoken_text": f"Aaj {display_topic} ko ekdam practical angle se samajhte hain — ye real-world systems mein kyun itna important hai.",
            "highlight_word": words_t[0] if words_t else "concept",
            "visual_goal": f"Visual overview of {clean_topic}",
            "data": {"title": short_title, "center": words_t[0] if words_t else "Core"},
        },
        {
            "id": "b2", "label": "02. Inside the Engine", "engine": smart_eng, "duration": 8,
            "spoken_text": prewritten.strip() if prewritten.strip() else f"{display_topic} mein har layer ek specific responsibility handle karta hai taaki reliability aur clarity maintain rahe.",
            "highlight_word": "reliability",
            "visual_goal": "Domain-matched animated clay engine",
            "data": {},
        },
        {
            "id": "b3", "label": "03. Step-by-Step Flow", "engine": mid_eng, "duration": 7,
            "spoken_text": "Request ya data aate hi yeh clear sequence follow hoti hai — har step measurable aur debug-friendly rehta hai.",
            "highlight_word": "measurable",
            "visual_goal": "Dynamic mid-beat diagram matched to topic",
            "data": {},
        },
    ]
    if is_how or len(words_t) >= 4:
        beats.append({
            "id": "b4", "label": "04. Key Metrics", "engine": "kpi_quad" if opener != "kpi_quad" else "tradeoff_slider", "duration": 6,
            "spoken_text": "Sahi implementation se latency kam hoti hai, debugging easy hoti hai aur cloud cost control mein rehta hai.",
            "highlight_word": "cloud cost",
            "visual_goal": "Impact metrics & tradeoffs",
            "data": {},
        })
    beats.append({
        "id": f"b{len(beats)+1}", "label": f"0{len(beats)+1}. Takeaway Rules", "engine": "checklist_rules", "duration": 6,
        "spoken_text": f"{clean_topic} apply karte waqt clear goals, metrics aur clean design rakho. Save kar lo.",
        "highlight_word": "Save kar lo",
        "visual_goal": "Concise actionable rules",
        "data": {
            "rules": [
                f"Start with the core problem {short_title} solves",
                "Keep architecture modular & easy to observe",
                "Benchmark real cost & latency early",
                "Document tradeoffs for your team",
            ]
        },
    })
    return {
        "title": short_title,
        "subtitle": "Deep Dive • Visual Breakdown",
        "beats": beats,
    }


# =============================================================================
# MASTER ORCHESTRATOR BRAIN — Connects ALL 2,200 Engines, 1,000 3D Assets,
# 4 Ambient Beds, 8 Semantic SFX, and 318 Speech Rules automatically per topic!
# =============================================================================
DOMAIN_KEYWORDS: dict[str, list[str]] = {
    "bank": ["upi", "bank", "ledger", "neft", "rtgs", "imps", "swift", "kyc", "aml", "fraud", "debit", "credit", "atm", "pos", "payment", "recon", "double entry", "chargeback"],
    "sec": ["security", "dpdpa", "gdpr", "hipaa", "soc2", "soc 2", "consent", "compliance", "privacy", "regulation", "data protection", "hacker", "firewall", "waf", "ddos", "oauth", "jwt", "mtls", "zero trust", "pii", "masking", "xss", "csrf", "sql injection", "iam", "rbac", "siem", "ransomware", "phishing", "encryption", "tls"],
    "net": ["network", "vpc", "subnet", "nat", "privatelink", "dns", "cdn", "bgp", "tcp", "udp", "quic", "grpc", "websocket", "load balancer", "router", "5g", "wifi", "latency", "raft", "gossip", "cap theorem"],
    "sf": ["snowflake", "snowpipe", "warehouse", "autoscale", "clustering", "micro-partition", "zero-copy", "clone", "time travel", "failsafe", "snowpark", "credit"],
    "af": ["airflow", "dag", "sensor", "deferrable", "xcom", "backfill", "celery", "scheduler", "task group", ".expand(", "dynamic mapping"],
    "aws": ["aws", "s3", "lambda", "sqs", "sns", "kinesis", "glue", "emr", "athena", "ecs", "eks", "fargate", "cloudfront", "route53", "kms", "serverless", "terraform"],
    "py": ["python", "gil", "generator", "yield", "asyncio", "multiprocessing", "threadpool", "pandas", "polars", "numpy", "pydantic", "fastapi", "decorator", "memory", "lazy"],
    "sql": ["sql", "join", "window", "rank", "dense_rank", "cte", "subquery", "index", "btree", "mvcc", "deadlock", "vacuum", "normaliz", "3nf", "group by", "partition pruning"],
    "dm": ["modeling", "star schema", "snowflake schema", "kimball", "inmon", "data vault", "scd", "fact table", "dimension", "olap", "oltp", "er diagram"],
    "bi": ["analytics", "bi", "dashboard", "cohort", "retention", "ab test", "a/b", "funnel", "churn", "rfm", "ltv", "cac", "kpi", "tableau", "powerbi", "looker", "metabase", "finops"],
    "ai": ["ai", "agent", "agentic", "llm", "rag", "vector", "embedding", "prompt", "mcp", "multi-agent", "guardrail", "eval", "lora", "fine-tune", "langgraph", "crewai", "openai"],
    "de": ["data engineering", "pipeline", "etl", "elt", "kafka", "spark", "databricks", "iceberg", "delta", "parquet", "lakehouse", "medallion", "cdc", "debezium", "compaction", "schema evolution", "skew", "salting"],
}

DOMAIN_MUSIC_BED: dict[str, str] = {
    "sql": "ambient_focus_bed.mp3",
    "py": "ambient_focus_bed.mp3",
    "sf": "ambient_focus_bed.mp3",
    "dm": "ambient_focus_bed.mp3",
    "bank": "soft_chord_bed.mp3",
    "bi": "soft_chord_bed.mp3",
    "sec": "data_pulse_bed.mp3",
    "net": "data_pulse_bed.mp3",
    "af": "data_pulse_bed.mp3",
    "de": "tech_lofi_bed.mp3",
    "aws": "tech_lofi_bed.mp3",
    "ai": "tech_lofi_bed.mp3",
}

DOMAIN_3D_STYLE: dict[str, str] = {
    "sec": "neon_dark",
    "bank": "clay_glass",
    "ai": "fluid_meta",
    "aws": "glass",
    "net": "glass",
    "de": "voxel_iso",
    "sf": "voxel_iso",
    "py": "vinyl_toy",
    "sql": "matte_pastel",
    "bi": "ui_widget",
    "dm": "terrazzo",
    "af": "handmade",
}

_SMART_CORE_IDS_CACHE: list[str] | None = None
_SMART_TOPO_IDS_CACHE: list[str] | None = None


def _get_live_engine_pools() -> tuple[list[str], list[str]]:
    global _SMART_CORE_IDS_CACHE, _SMART_TOPO_IDS_CACHE
    if _SMART_CORE_IDS_CACHE is None or _SMART_TOPO_IDS_CACHE is None:
        try:
            from backend.engine_registry import ALL_ENGINES, CORE_ENGINES
            _SMART_CORE_IDS_CACHE = [e for e in CORE_ENGINES if e]
            _SMART_TOPO_IDS_CACHE = [e for e in ALL_ENGINES if e.startswith("ctopo_")]
        except Exception:
            _SMART_CORE_IDS_CACHE, _SMART_TOPO_IDS_CACHE = [], []
    return _SMART_CORE_IDS_CACHE, _SMART_TOPO_IDS_CACHE


def detect_domain(topic: str) -> str:
    low = (topic or "").lower()
    best_dom, best_score = "de", 0
    for dom, kws in DOMAIN_KEYWORDS.items():
        # Word-boundary matching so "ai" inside "explain" never misclassifies compliance/DE topics!
        score = sum(1 for kw in kws if re.search(rf"\b{re.escape(kw)}\b", low))
        if score > best_score:
            best_dom, best_score = dom, score
    return best_dom


def pick_bg_music(domain: str) -> str:
    return DOMAIN_MUSIC_BED.get(domain, "tech_lofi_bed.mp3")


def pick_3d_style(domain: str) -> str:
    return DOMAIN_3D_STYLE.get(domain, "matte_pastel")


def pick_smart_clay_engine(topic: str, domain: str, exclude: set[str] | None = None) -> str:
    """Select the highest-scoring live-animated Core Engine or Clay Topology Preset for any topic."""
    exclude = exclude or set()
    low = (topic or "").lower()
    raw_tokens = {w for w in re.findall(r"[a-z0-9]+", low) if len(w) >= 3}
    tokens = {w for w in raw_tokens if w not in _STOP_WORDS} or raw_tokens
    core_ids, topo_ids = _get_live_engine_pools()
    candidates = [e for e in core_ids if e not in exclude] + [e for e in topo_ids if e not in exclude]
    best_eng, best_key = "", (-1, "")
    for eng in candidates:
        parts = set(eng.lower().split("_"))
        score = len(tokens & parts) * 4
        if eng.startswith(f"{domain}_"):
            score += 4
        if eng.startswith("ctopo_") and domain in eng:
            score += 2
        tie = hashlib.md5(f"{low}|{eng}".encode("utf-8")).hexdigest()
        key = (score, tie)
        if key > best_key:
            best_eng, best_key = eng, key
    return best_eng or "live_packet_pipeline_sim"


def match_3d_assets(topic: str, style_id: str, limit: int = 8) -> list[str]:
    """Return top matching keys from the 1,000-asset SVG catalog, preferring the topic's 3D style."""
    cat = load_logo_catalog()
    tokens = {w for w in re.findall(r"[a-z0-9]+", (topic or "").lower()) if len(w) >= 3}
    scored: list[tuple[int, str]] = []
    for k, meta in cat.items():
        hay = f"{k} {meta.get('label', '')} {' '.join(meta.get('aliases') or [])}".lower()
        score = sum(3 for t in tokens if t in hay)
        if meta.get("style") == style_id:
            score += 2
        if k.startswith("s3d_") or k.startswith("clay_") or k.startswith("uiw_"):
            score += 1
        if score > 2:
            scored.append((score, k))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [k for _, k in scored[:limit]]


def _upgrade_generic_beats(beats: list[dict[str, Any]], topic: str, domain: str, style_id: str) -> list[dict[str, Any]]:
    """Ensure zero generic/repeated engines AND rotate opening hook engine against recent history."""
    generic_set = {"vertical_stack", "horizontal_pan", "step_stepper", "fork_join", "s_curve", "fan_out", "swimlane"}
    # Read last 3 reels' engines from dict OR list history format so anti-repeat ACTUALLY works!
    recent_hooks: set[str] = set()
    recent_all: set[str] = set()
    try:
        hist = load_json(HISTORY_FILE, {})
        if isinstance(hist, dict):
            for e in (hist.get("recent_engines") or [])[-8:]:
                recent_all.add(str(e))
            for entry in (hist.get("projects") or [])[:3]:
                engs = entry.get("engines") or []
                if engs:
                    recent_hooks.add(str(engs[0]))
        elif isinstance(hist, list):
            for entry in hist[-3:]:
                engs = entry.get("engines") or []
                if engs:
                    recent_hooks.add(str(engs[0]))
    except Exception:
        pass
    seen: set[str] = set()
    for i, b in enumerate(beats):
        eng = str(b.get("engine", ""))
        need_swap = (not eng) or (eng in generic_set) or (eng in seen)
        # Rotate opening hook if it matches a recent reel's opening hook
        if i == 0 and eng in recent_hooks and eng in {"viral_hook", "metric_duel", "quote_myth", "clay_diamond_split"}:
            need_swap = True
        if need_swap:
            excl = seen | (recent_hooks if i == 0 else set()) | (recent_all if i == 0 else set())
            smart = pick_smart_clay_engine(f"{topic} {b.get('spoken_text', '')}", domain, exclude=excl)
            b["engine"] = smart
            eng = smart
            b.setdefault("data", {})
            b["data"].setdefault("style", style_id)
        seen.add(eng)
    return beats


def create_project_plan(
    topic: str,
    prewritten_script: str = "",
    duration_mode: str = "ai_decide",
    manual_duration: int = 42,
    voice: str = DEFAULT_VOICE,
    speed: float = 1.0,
    karaoke_style: str = "pill",
    palette: str | None = None,
    palette_mode: str = "auto",
    use_ai: bool = True,
    avoid_engines: list[str] | None = None,
    fresh_variant: int = 0,
) -> dict[str, Any]:
    if duration_mode == "manual":
        target_dur = max(15, min(90, int(manual_duration)))
    else:
        # AI Decide heuristic based on topic/script length
        wc = len((prewritten_script or topic).split())
        target_dur = max(28, min(56, 26 + wc))

    domain = detect_domain(topic)
    chosen_music = pick_bg_music(domain)
    chosen_style = pick_3d_style(domain)
    recommended_assets = match_3d_assets(topic, chosen_style, limit=8)

    chosen_palette = pick_non_repeating_palette(palette, palette_mode)
    chosen_flow = pick_non_repeating_flow_layout()

    # Clean format slugs (e.g. "— vs_comparison") out of topic before planning spoken text
    clean_for_speech = re.sub(r"\s*[—–-]\s*[a-z]+_[a-z0-9_]+\b", "", topic or "").strip() or topic
    plan_core = _try_llm_plan(
        clean_for_speech,
        target_dur,
        prewritten_script,
        avoid_engines=avoid_engines,
        fresh_variant=fresh_variant,
    ) if use_ai else None
    source = f"llm:{plan_core.pop('_provider', 'ai')}" if plan_core else "local_director"
    if not plan_core:
        plan_core = _build_local_plan(clean_for_speech, target_dur, chosen_flow, prewritten_script)

    # Respect AI's exact blueprint when LLM succeeded, with smart domain-mismatch guardrails!
    if source.startswith("llm:"):
        try:
            from backend.engine_registry import ALL_ENGINES
            valid_eng = set(ALL_ENGINES)
        except Exception:
            valid_eng = set()
        ai_topic = any(k in (topic or "").lower() for k in ("ai", "llm", "agent", "rag", "mcp", "vector", "embedding", "prompt"))
        ai_only_engines = {"agent_loop", "rag_pipeline", "mcp_architecture", "vector_search", "multi_agent_crew"}
        bank_topic = any(k in (topic or "").lower() for k in ("bank", "upi", "ledger", "payment", "fraud", "kyc", "aml", "neft", "rtgs"))
        bank_only_engines = {"upi_geo_fraud_sim", "bank_safety_shield", "double_entry_ledger_sim", "ledger_match_sim"}
        beats = plan_core["beats"]
        used_in_reel: set[str] = set()
        for i, b in enumerate(beats):
            eng = str(b.get("engine") or "")
            txt_blob = f"{b.get('label', '')} {b.get('spoken_text', '')} {b.get('data', '')}".lower()
            is_last = (i == len(beats) - 1)
            # Fix obvious LLM engine mismatches while keeping the AI's custom script & data!
            if eng in ai_only_engines and not ai_topic:
                eng = "checklist_rules" if is_last else pick_smart_clay_engine(f"{topic} {txt_blob}", domain, exclude=used_in_reel)
            elif eng in bank_only_engines and not bank_topic:
                eng = "checklist_rules" if is_last else pick_smart_clay_engine(f"{topic} {txt_blob}", domain, exclude=used_in_reel)
            elif eng == "code_python" and any(k in txt_blob for k in ("select ", "from ", "copy ", "merge ", "distkey", "sortkey", "group by", "where ")):
                eng = "code_sql"
            elif is_last and any(k in txt_blob for k in ("outro", "cta", "save", "follow", "interview ready")) and eng in ("vertical_stack", "s_curve", "fan_out"):
                eng = "checklist_rules"
            if not eng or (valid_eng and eng not in valid_eng) or eng in used_in_reel:
                eng = pick_smart_clay_engine(f"{topic} {b.get('spoken_text', '')}", domain, exclude=used_in_reel)
            b["engine"] = eng
            used_in_reel.add(eng)
            if not isinstance(b.get("data"), dict) or not b["data"]:
                b["data"] = {
                    "title": b.get("label") or plan_core.get("title", topic),
                    "subtitle": b.get("visual_goal") or "",
                }
    else:
        beats = _upgrade_generic_beats(plan_core["beats"], topic, domain, chosen_style)
        for b in beats:
            if not isinstance(b.get("data"), dict) or not b["data"]:
                b["data"] = {
                    "title": b.get("label") or plan_core.get("title", topic),
                    "subtitle": b.get("visual_goal") or "",
                }

    # Assign natural, speech-length-aware start/end timestamps to beats
    cursor = 0.0
    spd = max(0.7, float(speed))
    for b in beats:
        wc_b = len([w for w in (b.get("spoken_text") or "").split() if w.strip()])
        # Estimate real natural speaking duration (~2.55 words/sec @ 1.0x) instead of fixed equal blocks
        est_dur = round(max(3.2, wc_b / (2.55 * spd) + 0.55), 2) if wc_b >= 4 else float(b.get("duration", 5))
        b["duration"] = est_dur
        b["start"] = round(cursor, 2)
        b["end"] = round(cursor + est_dur, 2)
        cursor += est_dur

    project_id = f"reel_{int(time.time())}_{uuid.uuid4().hex[:6]}"
    full_script = " ".join(b["spoken_text"] for b in beats)

    project = {
        "id": project_id,
        "topic": topic,
        "domain": domain,
        "visual_style": chosen_style,
        "bg_music": chosen_music,
        "recommended_3d_assets": recommended_assets,
        "title": plan_core.get("title", topic),
        "subtitle": plan_core.get("subtitle", ""),
        "source": source,
        "llm_errors": list(_LAST_LLM_ERRORS) if source == "local_director" and use_ai else [],
        "palette": chosen_palette,
        "flow_layout": chosen_flow,
        "duration_mode": duration_mode,
        "manual_target_sec": int(manual_duration) if duration_mode == "manual" else 0,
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

    # Auto-enrich ONLY beats that the AI Director genuinely chose as toy_clay_diorama_sim
    # (NO blind keyword hijack overwriting beat #2!)
    from backend.clay_dioramas import enrich_diorama_data
    for b in beats:
        if b.get("engine") == "toy_clay_diorama_sim":
            b["data"] = enrich_diorama_data(topic, b.get("spoken_text", ""), b.get("data"))

    record_history(project_id, topic, chosen_palette, chosen_flow, [b.get("engine", "") for b in beats])
    return project
