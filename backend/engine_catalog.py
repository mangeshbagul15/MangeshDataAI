"""Semantic Engine Knowledge Base & Critic for MangeshDataAI.

Replaces naive filename/substring guessing with structured understanding of what
each of the 159 real distinct engines ACTUALLY renders visually, which beat roles
it serves, what concepts it explains best, when it must NOT be used, and what
JSON `data` fields it reads.
"""
from __future__ import annotations

import hashlib
import re
from typing import Any

# Each entry:
#   visual   : What the viewer literally sees on screen (passed directly to LLM!)
#   roles    : Beat roles it fits (hook, analogy, concept, flow, compare, code, data, proof, trap_fix, outro)
#   concepts : Semantic concept tags matched against topic/beat meaning
#   domains  : Domain affinities (sql, de, py, af, sf, aws, sec, net, ai, bi, bank, dev, any)
#   avoid    : Domain/topic signals that DISQUALIFY or penalize this engine (e.g. non_ai, non_bank, non_sql)
#   schema   : Concise data-key signature for the LLM
#   tier     : "sim" (rich animated simulator), "diag" (clean diagram/chart), "layout" (generic clay layout)

ENGINE_CATALOG: dict[str, dict[str, Any]] = {
    # ── UNIVERSAL DYNAMIC BLENDER 5.3 3D CRAFT ENGINES (Transparent + Live Palette Mode) ──
    "dynamic_craft_prompt": {
        "visual": "Dynamic transparent 3D clay_plasticine scene (4.5s, 0 loop, live Palette Mode): Badge + Question + Input rows + Expected rows + Rule pill",
        "roles": ["hook", "data"],
        "concepts": ["interview", "prompt", "input", "expected", "table", "question", "dynamic", "3d"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"badge":"INTERVIEWER","question":"...","subtitle":"...","input_title":"INPUT","input_items":["..."],"output_title":"EXPECTED","output_rows":["..."],"rule_pill":"..."}',
        "tier": "sim",
    },
    "dynamic_craft_code": {
        "visual": "Dynamic transparent 3D wood_montessori + papercraft IDE (4.5s, 0 loop, live Palette Mode): Complete indented SQL/Python code + gutter cursor + 3 pills",
        "roles": ["code", "concept"],
        "concepts": ["sql", "python", "pyspark", "code", "query", "cte", "walkthrough", "dynamic", "3d"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"badge":"CANDIDATE • LIVE CODE","filename":"solution.sql","lines":["..."],"callouts":["1. ...","2. ...","3. ..."]}',
        "tier": "sim",
    },
    "dynamic_craft_verify": {
        "visual": "Dynamic transparent 3D toy_vinyl tablets (4.5s, 0 loop, live Palette Mode): EXPECTED vs ACTUAL rows + glowing check-orbs + PASS badge",
        "roles": ["proof", "data"],
        "concepts": ["verify", "match", "output", "pass", "result", "test", "dynamic", "3d"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"badge":"RUN • VERIFY","left_title":"EXPECTED","right_title":"OUTPUT","rows":["..."],"result_badge":"PASS"}',
        "tier": "sim",
    },
    "dynamic_craft_followups": {
        "visual": "Dynamic transparent 3D felt_wool + clay cards (4.5s, 0 loop, live Palette Mode): 3 plush Q&A follow-up cards + Save pill",
        "roles": ["trap_fix", "outro"],
        "concepts": ["followup", "twist", "tips", "interview", "round2", "dynamic", "3d"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"badge":"ROUND 2 • FOLLOW-UPS","cards":[{"q":"...","a":"..."}],"footer_pill":"SAVE FOR NEXT INTERVIEW"}',
        "tier": "sim",
    },
    # ── BLENDER 5.3 3D CRAFT CLIP ENGINES (Play Once + Hold Final Frame, 0 Loop) ──
    "clip_interview_s1_prompt": {
        "visual": "Blender 3D clay_plasticine clip (4.5s, 0 loop): Interviewer badge + Question + INPUT: teams (4 tiles) + EXPECTED (6) all 6 rows + rule pill",
        "roles": ["hook", "data"],
        "concepts": ["interview", "prompt", "input", "expected", "table", "sql", "ipl", "schedule"],
        "domains": ["sql", "de", "any"],
        "avoid": [],
        "schema": "{}",
        "tier": "sim",
    },
    "clip_interview_s2_code": {
        "visual": "Blender 3D wood_montessori + papercraft clip (4.5s, 0 loop): Complete 17-line indented SQL IDE + glowing left-gutter cursor + 3 logic pills",
        "roles": ["code", "concept"],
        "concepts": ["sql", "query", "cte", "self-join", "row_number", "dateadd", "code", "walkthrough"],
        "domains": ["sql", "de", "any"],
        "avoid": [],
        "schema": "{}",
        "tier": "sim",
    },
    "clip_interview_s3_match": {
        "visual": "Blender 3D toy_vinyl clip (4.5s, 0 loop): Dual glossy tablets EXPECTED vs YOUR SQL + 6 mint check-orbs + 6/6 EXACT MATCH PASS",
        "roles": ["proof", "data"],
        "concepts": ["verify", "match", "output", "pass", "result", "expected", "sql"],
        "domains": ["sql", "de", "any"],
        "avoid": [],
        "schema": "{}",
        "tier": "sim",
    },
    "clip_interview_s4_followups": {
        "visual": "Blender 3D felt_wool + clay clip (4.5s, 0 loop): ROUND 2 FOLLOW-UPS + 3 plush Q&A cards (Home & Away, DISTINCT/NULL, 10 Teams = 45)",
        "roles": ["trap_fix", "outro"],
        "concepts": ["followup", "interview", "twist", "distinct", "null", "round2", "tips"],
        "domains": ["sql", "de", "any"],
        "avoid": [],
        "schema": "{}",
        "tier": "sim",
    },
    # ── BLENDER 5.3 VIVID 7-BEAT DATA WAREHOUSE CLAY ROBOT SERIES (6.5s, 0 Loop) ──
    "clip_dw_b1_pile": {
        "visual": "Blender 3D vivid clay robot clip (6.5s, 0 loop): Hanging DATA PILE! sign + confused shrugging robot + 26 bouncing data props",
        "roles": ["hook", "analogy"],
        "concepts": ["data warehouse", "data pile", "chaos", "intro", "hook", "robot", "clay"],
        "domains": ["de", "bi", "sql", "any"],
        "avoid": [],
        "schema": "{}",
        "tier": "sim",
    },
    "clip_dw_b2_sources": {
        "visual": "Blender 3D vivid clay clip (6.5s, 0 loop): 4 pastel shelves (APP DATABASE, CRM & SAAS, FILES & CSV, WEBSITE LOGS) + S-pipes + 26 live data packets",
        "roles": ["data", "flow"],
        "concepts": ["data sources", "extract", "app database", "crm", "csv", "logs", "ingest"],
        "domains": ["de", "bi", "sql", "any"],
        "avoid": [],
        "schema": "{}",
        "tier": "sim",
    },
    "clip_dw_b3_etl": {
        "visual": "Blender 3D vivid clay robot clip (6.5s, 0 loop): 1.EXTRACT claw+funnel -> 2.TRANSFORM gears+broom+helper robot -> 3.LOAD S-conveyor -> DATA WAREHOUSE",
        "roles": ["flow", "concept"],
        "concepts": ["etl", "extract", "transform", "load", "pipeline", "cleaning", "warehouse"],
        "domains": ["de", "bi", "sql", "any"],
        "avoid": [],
        "schema": "{}",
        "tier": "sim",
    },
    "clip_dw_b4_cutaway": {
        "visual": "Blender 3D vivid clay robot clip (6.5s, 0 loop): 3-floor DATA WAREHOUSE cutaway (Server Vault LEDs, SALES/MARKETING/FINANCE forklift bots, Dock truck+bot)",
        "roles": ["concept", "data"],
        "concepts": ["data warehouse", "architecture", "storage", "departments", "servers", "central"],
        "domains": ["de", "bi", "sql", "any"],
        "avoid": [],
        "schema": "{}",
        "tier": "sim",
    },
    "clip_dw_b5_oltp_olap": {
        "visual": "Blender 3D vivid clay robot clip (6.5s, 0 loop): Vertical split OLTP checkout store robots vs VS medallion vs OLAP library analyst robot + rainbow books",
        "roles": ["compare", "concept"],
        "concepts": ["oltp", "olap", "comparison", "transactions", "analytics", "database", "warehouse"],
        "domains": ["de", "bi", "sql", "any"],
        "avoid": [],
        "schema": "{}",
        "tier": "sim",
    },
    "clip_dw_b6_cloud": {
        "visual": "Blender 3D vivid clay robot clip (6.5s, 0 loop): CLOUD WAREHOUSE (SNOWFLAKE, BIGQUERY, REDSHIFT clouds + launching rocket + braided pipes + tablet robot)",
        "roles": ["concept", "flow"],
        "concepts": ["cloud", "snowflake", "bigquery", "redshift", "modern", "scalable", "warehouse"],
        "domains": ["de", "sf", "aws", "any"],
        "avoid": [],
        "schema": "{}",
        "tier": "sim",
    },
    "clip_dw_b7_growth": {
        "visual": "Blender 3D vivid clay robot clip (6.5s, 0 loop): BUSINESS GROWTH! live rising SALES GROWTH chart, rotating pie, pulsing lightbulb, 3 celebrating robots",
        "roles": ["proof", "outro"],
        "concepts": ["business growth", "bi", "analytics", "dashboard", "decisions", "insights", "outro"],
        "domains": ["de", "bi", "any"],
        "avoid": [],
        "schema": "{}",
        "tier": "sim",
    },
    # ── HOOKS & OPENERS ───────────────────────────────────────────────────────
    "viral_hook": {
        "visual": "Bold VS showdown (2 brand logos) OR shock metric hero banner + headline",
        "roles": ["hook"],
        "concepts": ["showdown", "vs", "comparison", "mistake", "shock", "battle", "intro", "cost"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"kicker":"...","hero":"...","headline":"...","cta":"..."} or VS {"left_brand","left_label","right_brand","right_label","headline"}',
        "tier": "sim",
    },
    "kinetic_cut_hook_sim": {
        "visual": "Fast slam headline with crossed-out anti-pattern + compact terminal error + reaction sticker",
        "roles": ["hook", "trap_fix"],
        "concepts": ["mistake", "myth", "anti-pattern", "trap", "bug", "bill", "prod", "crash", "dont"],
        "domains": ["any"],
        "avoid": ["pure_compliance"],
        "schema": '{"line1":"...","strike":"...","highlight":"...","cmd":"...","error":"...","stat1":"...","stat2":"...","sticker":"...","footer":"..."}',
        "tier": "sim",
    },
    "quote_myth": {
        "visual": "Crossed-out common myth quote card transforming into the real truth card",
        "roles": ["hook", "concept"],
        "concepts": ["myth", "misconception", "truth", "reality", "beginner", "wrong", "assume"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"myth":"...","truth":"...","tag":"..."}',
        "tier": "diag",
    },

    # ── TEACHING, ANALOGY & MENTAL MODELS ─────────────────────────────────────
    "analogy_metaphor_sim": {
        "visual": "Side-by-side bridge connecting an everyday real-world object to the tech concept",
        "roles": ["analogy", "concept"],
        "concepts": ["analogy", "metaphor", "beginner", "mental", "simple", "explain", "abstract", "index", "cache", "queue", "hash", "proxy", "container"],
        "domains": ["any"],
        "avoid": ["pure_code"],
        "schema": '{"tag":"...","real_ico":"...","real_title":"...","real_desc":"...","tech_ico":"...","tech_title":"...","tech_desc":"...","takeaway":"..."}',
        "tier": "sim",
    },
    "story_comic_3panel_sim": {
        "visual": "3-panel animated comic strip: Chaos Problem -> Clever Trick -> Aha Outcome",
        "roles": ["analogy", "concept", "trap_fix"],
        "concepts": ["story", "why", "problem", "exist", "overload", "backpressure", "deadlock", "outage", "retry", "spike"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"tag":"...","panels":[{"ico":"...","tag":"...","title":"...","desc":"...","tone":"bad|warn|good"}]}',
        "tier": "sim",
    },
    "whiteboard_sketch_sim": {
        "visual": "Hand-drawn cream whiteboard diagram sketching Input -> Core Slot Box -> Output live",
        "roles": ["concept", "flow"],
        "concepts": ["whiteboard", "sketch", "how", "works", "internal", "log", "buffer", "offset", "step", "architecture", "explain"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"title_lead":"...","title_mark":"...","title_tail":"...","top_box":"...","mid_title":"...","slots":["..."],"note":"...","bot_title":"...","bot_sub":"..."}',
        "tier": "sim",
    },
    "mental_model_flow_sim": {
        "visual": "4-step thinking ladder (Understand -> Break Down -> Pattern -> Solution)",
        "roles": ["concept", "trap_fix"],
        "concepts": ["think", "approach", "framework", "interview", "solve", "problem solving", "pattern", "strategy"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"tag":"...","steps":[{"ico":"...","tag":"...","title":"...","sub":"..."}],"note":"..."}',
        "tier": "sim",
    },
    "tips_traps_cards_sim": {
        "visual": "3 stacked cards highlighting Common Mistake, Pro Tip, and Interviewer Twist",
        "roles": ["trap_fix", "outro"],
        "concepts": ["tip", "trap", "mistake", "interview", "twist", "gotcha", "summary", "rule", "best practice", "when"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"tag":"...","cards":[{"kind":"trap|tip|twist","tag":"...","title":"...","sub":"..."}]}',
        "tier": "sim",
    },

    # ── COMPARISONS, TRADEOFFS & RACES ────────────────────────────────────────
    "comparison_matrix": {
        "visual": "Crisp head-to-head feature table comparing Option A vs Option B row by row",
        "roles": ["compare", "proof"],
        "concepts": ["vs", "compare", "difference", "tradeoff", "matrix", "feature", "choose", "pick", "etl", "elt", "rebase", "merge"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"cols":["Factor","Option A","Option B"],"rows":[["Speed","...","..."]]}',
        "tier": "diag",
    },
    "clay_diamond_split": {
        "visual": "Glowing diamond split showing two opposing paths or tools side by side",
        "roles": ["hook", "compare"],
        "concepts": ["vs", "split", "choice", "decision", "two paths", "difference", "battle"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"tag":"...","left_title":"...","left_sub":"...","right_title":"...","right_sub":"..."}',
        "tier": "diag",
    },
    "balance_seesaw_sim": {
        "visual": "Animated physics seesaw tilting between two competing engineering tradeoffs",
        "roles": ["compare", "concept"],
        "concepts": ["tradeoff", "balance", "cap", "consistency", "availability", "cost", "speed", "accuracy", "latency", "acid", "base"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"tag":"...","left_ico":"...","left_title":"...","left_sub":"...","right_ico":"...","right_title":"...","right_sub":"...","fulcrum":"...","right_wins":false,"note":"..."}',
        "tier": "sim",
    },
    "tradeoff_slider": {
        "visual": "Interactive slider bar dialing between two extreme options with impact metrics",
        "roles": ["compare", "proof"],
        "concepts": ["tradeoff", "slider", "balance", "tuning", "cost", "speed", "memory", "cpu", "scale", "vs"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"tag":"...","headline":"...","left_label":"...","left_val":"...","left_pct":85,"right_label":"...","right_val":"...","right_pct":25}',
        "tier": "sim",
    },
    "split_race_sim": {
        "visual": "Dual racing progress lanes comparing slow Approach A vs fast Approach B with live timers",
        "roles": ["proof", "compare"],
        "concepts": ["race", "benchmark", "fast", "slow", "speed", "latency", "optimize", "performance", "index", "scan", "etl", "elt", "compare"],
        "domains": ["any"],
        "avoid": ["pure_compliance"],
        "schema": '{"left_title":"...","left_time":"...","left_sub":"...","right_title":"...","right_time":"...","right_sub":"...","footer":"..."}',
        "tier": "sim",
    },
    "metric_duel": {
        "visual": "Side-by-side stat bars highlighting before vs after or Option A vs B numbers",
        "roles": ["proof", "compare", "outro"],
        "concepts": ["metric", "benchmark", "before", "after", "result", "impact", "saved", "faster", "latency", "cost", "sla"],
        "domains": ["any"],
        "avoid": ["pure_compliance"],
        "schema": '{"tag":"...","headline":"...","left_label":"...","left_val":"...","left_sub":"...","left_pct":90,"right_label":"...","right_val":"...","right_sub":"...","right_pct":20}',
        "tier": "sim",
    },
    "venn_overlap": {
        "visual": "Two overlapping glowing circles showing unique traits vs shared sweet spot",
        "roles": ["compare", "concept"],
        "concepts": ["overlap", "both", "combine", "hybrid", "difference", "shared", "vs", "lakehouse"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"left":"...","right":"...","center":"..."}',
        "tier": "diag",
    },
    "bigo_curve": {
        "visual": "Time-complexity growth chart plotting O(1), O(log N), O(N), and O(N^2) curves",
        "roles": ["proof", "concept"],
        "concepts": ["complexity", "bigo", "algorithm", "scale", "scan", "index", "sort", "hash", "lookup", "performance"],
        "domains": ["sql", "py", "dev"],
        "avoid": ["pure_compliance", "bank_only"],
        "schema": '{"title":"...","highlight":"O(log n)"}',
        "tier": "sim",
    },
    "timeline_race": {
        "visual": "Horizontal racing bars visualizing parallel vs sequential execution timing",
        "roles": ["proof", "flow"],
        "concepts": ["parallel", "sequential", "async", "sync", "duration", "latency", "speed", "concurrent", "thread", "process"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "diag",
    },

    # ── CODE, SQL, DATA & DEBUGGING ───────────────────────────────────────────
    "code_sql": {
        "visual": "macOS-style SQL IDE with line numbers, syntax highlighting, active line + input/output tables",
        "roles": ["code", "proof"],
        "concepts": ["sql", "query", "select", "join", "where", "group by", "window", "rank", "merge", "cte", "ddl", "snowflake", "bigquery", "redshift", "postgres"],
        "domains": ["sql", "de", "sf", "bi"],
        "avoid": ["pure_git", "pure_docker"],
        "schema": '{"file":"query.sql","lines":["..."],"active_line":1,"input_title":"...","input_rows":[["..."]],"output_title":"...","output_rows":[["..."]]}',
        "tier": "sim",
    },
    "code_python": {
        "visual": "macOS-style Python IDE with syntax colors, spotlighted line + input/output preview",
        "roles": ["code", "proof"],
        "concepts": ["python", "pyspark", "pandas", "polars", "fastapi", "asyncio", "gil", "multiprocessing", "generator", "decorator", "script"],
        "domains": ["py", "de", "ai", "dev"],
        "avoid": ["pure_sql"],
        "schema": '{"file":"app.py","lines":["..."],"active_line":1,"input_title":"...","input_rows":[["..."]],"output_title":"...","output_rows":[["..."]]}',
        "tier": "sim",
    },
    "code_builder_walkthrough_sim": {
        "visual": "Step-by-step code block builder revealing WHY each clause/block is written with live output",
        "roles": ["code", "concept"],
        "concepts": ["write", "build", "how to write", "walkthrough", "clause", "step by step", "dockerfile", "query", "pipeline code"],
        "domains": ["sql", "py", "de", "dev"],
        "avoid": [],
        "schema": '{"tag":"...","is_python":false,"blocks":[{"label":"STEP 1","code":"...","why":"..."}],"preview":"..."}',
        "tier": "sim",
    },
    "code_dry_run": {
        "visual": "Line-by-line variable trace debugger watching state values mutate step by step",
        "roles": ["code", "concept"],
        "concepts": ["dry run", "trace", "debug", "loop", "variable", "state", "recursion", "algorithm", "execution"],
        "domains": ["py", "sql", "dev"],
        "avoid": [],
        "schema": '{"title":"...","lines":["..."]}',
        "tier": "sim",
    },
    "diff_compare": {
        "visual": "Red vs green side-by-side code/config/history diff viewer (- old / + new)",
        "roles": ["compare", "code", "trap_fix"],
        "concepts": ["diff", "before", "after", "git", "rebase", "merge", "refactor", "fix", "patch", "config", "dockerfile", "multi-stage", "rewrite", "optimize"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"old_lines":["- ..."],"new_lines":["+ ..."]}',
        "tier": "sim",
    },
    "data_table": {
        "visual": "Animated clay table highlighting ok, warning, duplicate, or clean rows with status pill",
        "roles": ["data", "concept", "proof"],
        "concepts": ["table", "rows", "sample", "data", "duplicate", "null", "schema", "output", "input", "records", "sql"],
        "domains": ["sql", "de", "sf", "bi"],
        "avoid": [],
        "schema": '{"title":"...","status":"...","headers":["c1","c2"],"rows":[{"cells":["a","b"],"state":"ok|bad|good"}]}',
        "tier": "diag",
    },
    "json_tree": {
        "visual": "Indented JSON payload tree highlighting active keys/values",
        "roles": ["data", "code"],
        "concepts": ["json", "payload", "api", "response", "webhook", "event", "message", "jwt", "token", "tool call", "schema"],
        "domains": ["dev", "ai", "de", "net"],
        "avoid": [],
        "schema": '{"title":"payload.json","active_line":2,"lines":["{","...","}"]}',
        "tier": "diag",
    },
    "terminal_error": {
        "visual": "Dark terminal console printing command, glowing red failure line, and root-cause alert",
        "roles": ["hook", "trap_fix"],
        "concepts": ["error", "crash", "exception", "oom", "timeout", "fail", "429", "500", "403", "conflict", "deadlock", "bug", "outage"],
        "domains": ["any"],
        "avoid": ["pure_compliance"],
        "schema": '{"cmd":"...","error":"...","detail":"..."}',
        "tier": "sim",
    },

    # ── SQL & WAREHOUSE INTERACTIVE SIMULATORS ────────────────────────────────
    "sql_table_sim": {
        "visual": "12-block partitioned table grid sweeping red (full scan) vs mint single block (pruned)",
        "roles": ["concept", "proof"],
        "concepts": ["partition pruning", "full scan", "micro-partition", "table scan", "block", "sql bill", "where date", "cluster key"],
        "domains": ["sql", "de", "sf"],
        "avoid": ["non_sql_partition", "non_table"],
        "schema": '{"mode":"full_scan|pruned","tag":"...","size":"...","active_block":"Dec","stat_left":"...","stat_right":"..."}',
        "tier": "sim",
    },
    "sql_join_anim": {
        "visual": "Animated Venn/row matcher sliding Left & Right table rows into matched vs NULL output",
        "roles": ["concept", "flow"],
        "concepts": ["join", "inner join", "left join", "right join", "full outer", "cross join", "null", "key match"],
        "domains": ["sql", "de"],
        "avoid": ["non_sql"],
        "schema": '{"join_type":"INNER|LEFT|FULL","title":"..."}',
        "tier": "sim",
    },
    "self_join_matrix_sim": {
        "visual": "N x N pairing matrix lighting up upper triangle to eliminate self-matches & reverse duplicates",
        "roles": ["concept", "proof"],
        "concepts": ["self join", "self-join", "unique pair", "fixture", "combination", "round robin", "duplicate pair", "a < b"],
        "domains": ["sql"],
        "avoid": ["non_sql"],
        "schema": '{"tag":"...","cond":"a.team < b.team","items":["A","B","C","D"]}',
        "tier": "sim",
    },
    "fixture_schedule_sim": {
        "visual": "Animated match/roster schedule cards generating unique pairs with date gaps",
        "roles": ["data", "proof"],
        "concepts": ["fixture", "schedule", "match", "roster", "shift", "date gap", "pair"],
        "domains": ["sql"],
        "avoid": ["non_sql"],
        "schema": '{"tag":"...","sep":"vs","rows":[{"id":"M1","left":"A","right":"B","date":"..."}],"footer":"..."}',
        "tier": "sim",
    },
    "sql_formula_step_sim": {
        "visual": "Step-by-step formula breakdown table substituting row values into the SQL expression",
        "roles": ["concept", "code"],
        "concepts": ["formula", "row_number", "rank", "dense_rank", "dateadd", "lead", "lag", "running total", "moving average", "calculation", "offset"],
        "domains": ["sql", "bi"],
        "avoid": [],
        "schema": '{"tag":"...","formula":"...","headers":["ROW","CALC","RESULT"],"rows":[["...","...","..."]],"note":"..."}',
        "tier": "sim",
    },
    "sql_execution_order_sim": {
        "visual": "Compares SQL write order (SELECT first) vs actual engine execution order (FROM -> WHERE -> SELECT)",
        "roles": ["concept", "trap_fix"],
        "concepts": ["execution order", "sql order", "from where group having select", "logical order", "alias error"],
        "domains": ["sql"],
        "avoid": ["non_sql"],
        "schema": '{"tag":"...","write_order":["SELECT","FROM"],"run_order":[{"clause":"FROM","rows":"..."}],"note":"..."}',
        "tier": "sim",
    },
    "rank_podium_sim": {
        "visual": "Olympic podium comparing ROW_NUMBER vs RANK (skips tie) vs DENSE_RANK (no skip) side by side",
        "roles": ["concept", "compare"],
        "concepts": ["rank", "dense_rank", "row_number", "tie", "leaderboard", "2nd highest", "nth highest", "window function"],
        "domains": ["sql"],
        "avoid": ["non_sql"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "group_vs_window_sim": {
        "visual": "Visual animation contrasting GROUP BY collapsing rows vs OVER() keeping every row intact",
        "roles": ["compare", "concept"],
        "concepts": ["group by", "window function", "over", "collapse", "partition by", "aggregate"],
        "domains": ["sql"],
        "avoid": ["non_sql"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "window_func": {
        "visual": "Sliding table window highlighting PARTITION BY frame computing rolling metrics",
        "roles": ["concept", "flow"],
        "concepts": ["window", "lead", "lag", "over", "running total", "moving average", "frame"],
        "domains": ["sql", "bi"],
        "avoid": ["non_sql"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "window_frame_sliding": {
        "visual": "Moving frame bracket sliding down sorted rows showing ROWS BETWEEN PRECEDING & CURRENT ROW",
        "roles": ["concept", "proof"],
        "concepts": ["rows between", "sliding window", "rolling", "preceding", "following", "moving average", "frame"],
        "domains": ["sql", "bi"],
        "avoid": ["non_sql"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "cte_vs_subquery_sim": {
        "visual": "Clean readable CTE blocks compared against deeply nested spaghetti subqueries",
        "roles": ["compare", "code"],
        "concepts": ["cte", "with", "subquery", "readability", "refactor", "nested"],
        "domains": ["sql"],
        "avoid": ["non_sql"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "cte_materialized_fork": {
        "visual": "CTE result computed once and reused by multiple downstream branches",
        "roles": ["concept", "flow"],
        "concepts": ["materialized cte", "reuse", "subquery", "query plan", "postgres", "snowflake"],
        "domains": ["sql", "de"],
        "avoid": ["non_sql"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "btree_index": {
        "visual": "Tree traversal hopping Root -> Branch -> Leaf node to locate a row in O(log N)",
        "roles": ["concept", "flow"],
        "concepts": ["btree", "b-tree", "index", "seek", "lookup", "leaf node", "database index", "balanced tree"],
        "domains": ["sql", "dev"],
        "avoid": ["non_index"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "index_race": {
        "visual": "Live race showing Sequential Full Table Scan vs B-Tree Index Seek speed",
        "roles": ["proof", "compare"],
        "concepts": ["index", "scan", "btree", "slow query", "seek", "explain analyze", "performance"],
        "domains": ["sql"],
        "avoid": ["non_index"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "query_plan": {
        "visual": "Bottom-up SQL EXPLAIN execution operator tree with cost/rows pills",
        "roles": ["flow", "concept"],
        "concepts": ["explain", "query plan", "optimizer", "execution plan", "join operator", "hash join", "scan cost"],
        "domains": ["sql", "de", "sf"],
        "avoid": ["non_sql"],
        "schema": '{"title":"..."}',
        "tier": "diag",
    },
    "er_schema": {
        "visual": "Star schema diagram linking central Fact table to surrounding Dimension tables",
        "roles": ["concept", "flow"],
        "concepts": ["star schema", "fact", "dimension", "er diagram", "data model", "warehouse", "olap", "kimball", "fk"],
        "domains": ["sql", "de", "sf", "bi"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "diag",
    },
    "star_vs_snowflake_sim": {
        "visual": "Side-by-side flat Star Schema (fewer joins) vs normalized Snowflake Schema",
        "roles": ["compare", "concept"],
        "concepts": ["star schema", "snowflake schema", "normalize", "denormalize", "modeling", "joins"],
        "domains": ["sql", "de", "sf", "bi"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "sql_normalization_sim": {
        "visual": "Progression splitting redundant flat table through 1NF -> 2NF -> 3NF",
        "roles": ["concept", "flow"],
        "concepts": ["normalization", "1nf", "2nf", "3nf", "oltp", "redundancy", "database design"],
        "domains": ["sql", "dev"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "scd_type2": {
        "visual": "Customer row version table marking old row expired and inserting new active row",
        "roles": ["concept", "data"],
        "concepts": ["scd", "scd2", "slowly changing dimension", "history", "is_current", "end_date", "warehouse"],
        "domains": ["de", "sql", "sf"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "scd_history_timeline_sim": {
        "visual": "Dual timeline comparing SCD Type 1 (overwrite loses history) vs SCD Type 2 (keeps audit trail)",
        "roles": ["compare", "concept"],
        "concepts": ["scd", "type 1", "type 2", "history", "audit", "overwrite", "dimension"],
        "domains": ["de", "sql", "sf"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "partition_vs_cluster_sim": {
        "visual": "Physical folder partitions contrasted with sorted micro-cluster blocks inside a warehouse",
        "roles": ["compare", "concept"],
        "concepts": ["partition", "clustering", "cluster key", "bigquery", "snowflake", "warehouse", "pruning"],
        "domains": ["de", "sf", "sql"],
        "avoid": ["non_sql_partition"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "warehouse_autoscale_sim": {
        "visual": "Multi-cluster warehouse auto-spinning compute nodes on peak load then suspending idle",
        "roles": ["concept", "flow"],
        "concepts": ["autoscale", "snowflake", "warehouse", "compute", "queue", "suspend", "finops", "cost"],
        "domains": ["sf", "de", "aws"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "snowflake_clone_sim": {
        "visual": "Zero-copy clone branching metadata pointer to shared storage blocks without duplicating bytes",
        "roles": ["concept", "proof"],
        "concepts": ["zero copy clone", "clone", "metadata", "storage", "snowflake", "copy on write", "dev env"],
        "domains": ["sf", "de"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "snowpipe_ingest_sim": {
        "visual": "S3 file landing event triggering serverless continuous micro-batch loading into Snowflake",
        "roles": ["flow", "concept"],
        "concepts": ["snowpipe", "ingest", "continuous", "s3", "event", "snowflake", "auto-ingest"],
        "domains": ["sf", "de", "aws"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },

    # ── DATA PIPELINES, STREAMING, LAKEHOUSE & ARCHITECTURE ───────────────────
    "elt_pipeline_sim": {
        "visual": "Multi-stage animated data pipeline track moving glowing batches left-to-right across tools",
        "roles": ["flow", "concept"],
        "concepts": ["etl", "elt", "pipeline", "extract", "transform", "load", "warehouse", "migration", "dbt", "fivetran", "airflow", "ingestion"],
        "domains": ["de", "sf", "aws", "af"],
        "avoid": [],
        "schema": '{"stages":[{"brand":"...","title":"...","sub":"...","badge":"..."}]}',
        "tier": "sim",
    },
    "arrow_pipeline_trace_sim": {
        "visual": "Single packet/row morphing through sequential arrow-connected stations with row-count badges",
        "roles": ["flow", "concept"],
        "concepts": ["pipeline", "flow", "transform", "journey", "stage", "step by step", "etl", "elt", "trace", "lifecycle", "build"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"tag":"...","packet":"...","stations":[{"title":"...","val":"...","badge":"..."}]}',
        "tier": "sim",
    },
    "infinite_canvas_zoom_sim": {
        "visual": "System-design infinite canvas with mini-map zooming smoothly across connected architecture nodes",
        "roles": ["flow", "concept"],
        "concepts": ["architecture", "system design", "distributed", "microservice", "streaming", "end to end", "scale", "pipeline"],
        "domains": ["de", "aws", "net", "dev"],
        "avoid": ["pure_sql"],
        "schema": '{"crumb":"...","top_label":"...","bot_label":"...","left_ico":"...","left_title":"...","left_sub":"...","left_stat":"...","right_ico":"...","right_title":"...","right_sub":"...","right_stat":"..."}',
        "tier": "sim",
    },
    "live_packet_pipeline_sim": {
        "visual": "Continuous animated packets flowing through a multi-node cloud/data pipeline",
        "roles": ["flow", "concept"],
        "concepts": ["stream", "packet", "flow", "pipeline", "ingestion", "sync", "network"],
        "domains": ["de", "net", "aws"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "medallion_stack": {
        "visual": "3 stacked glowing slabs: Bronze (raw) -> Silver (cleaned) -> Gold (analytics-ready)",
        "roles": ["concept", "flow"],
        "concepts": ["medallion", "bronze", "silver", "gold", "lakehouse", "delta", "iceberg", "curated", "raw", "l0", "l1", "l2"],
        "domains": ["de", "sf"],
        "avoid": [],
        "schema": '{"active_layer":0}',
        "tier": "sim",
    },
    "lakehouse_intro": {
        "visual": "Data Lake flexibility merged with Data Warehouse ACID speed into one Lakehouse layer",
        "roles": ["concept", "compare"],
        "concepts": ["lakehouse", "data lake", "warehouse", "iceberg", "delta lake", "hudi", "parquet", "acid"],
        "domains": ["de", "sf"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "lakehouse_engines": {
        "visual": "Open table format shared by multiple compute engines (Spark, Trino, Snowflake, DuckDB)",
        "roles": ["concept", "compare"],
        "concepts": ["open table", "iceberg", "delta", "hudi", "interoperability", "multi-engine", "lakehouse"],
        "domains": ["de", "sf"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "iceberg_snapshot": {
        "visual": "Immutable metadata snapshot pointers allowing instant time-travel queries & zero-copy rollback",
        "roles": ["concept", "flow"],
        "concepts": ["iceberg", "snapshot", "time travel", "metadata", "manifest", "rollback", "acid", "delta"],
        "domains": ["de", "sf"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "snapshot_time_strip_sim": {
        "visual": "Filmstrip timeline of table versions letting you rewind back past an accidental DROP/DELETE",
        "roles": ["concept", "trap_fix"],
        "concepts": ["time travel", "snapshot", "version", "restore", "rollback", "undo", "drop table", "backup", "point in time", "history", "iceberg", "delta"],
        "domains": ["de", "sf", "sql"],
        "avoid": [],
        "schema": '{"tag":"...","snapshots":[{"label":"...","sub":"...","state":"past|target|bad|now"}],"command":"...","note":"..."}',
        "tier": "sim",
    },
    "schema_evolution": {
        "visual": "Old Parquet schema seamlessly mapping added/renamed columns into new files without rewrite",
        "roles": ["concept", "data"],
        "concepts": ["schema evolution", "column add", "rename", "backward compatible", "parquet", "iceberg", "avro", "drift"],
        "domains": ["de", "sf"],
        "avoid": [],
        "schema": '{"map_title":"...","id_col":"...","old_col":"...","new_col":"...","added_col":"...","rows":[["1","A"]],"new_row":["2","B","val"]}',
        "tier": "sim",
    },
    "schema_drift_alarm": {
        "visual": "Upstream payload flashing alert when unexpected column type/field breaks downstream contract",
        "roles": ["hook", "trap_fix"],
        "concepts": ["schema drift", "contract", "breaking change", "pipeline fail", "upstream", "json", "column change"],
        "domains": ["de", "dev"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "small_file_pileup": {
        "visual": "Thousands of tiny 2MB files choking queries, compacted into clean large Parquet blocks",
        "roles": ["trap_fix", "proof"],
        "concepts": ["small file", "compaction", "optimize", "parquet", "iceberg", "delta", "s3", "slow read"],
        "domains": ["de", "sf", "aws"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "cdc_log": {
        "visual": "Live database WAL/binlog streaming INSERT/UPDATE/DELETE change events downstream",
        "roles": ["flow", "concept"],
        "concepts": ["cdc", "change data capture", "debezium", "binlog", "wal", "replication", "real time", "sync", "migration"],
        "domains": ["de", "aws", "sql"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "batch_vs_stream_sim": {
        "visual": "Side-by-side comparison of scheduled chunked Batch loads vs continuous real-time Stream flow",
        "roles": ["compare", "concept"],
        "concepts": ["batch", "stream", "streaming", "real time", "micro-batch", "kafka", "latency", "cron"],
        "domains": ["de", "aws"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "kafka_partitions": {
        "visual": "Kafka topic split into ordered numbered partitions distributing messages to consumer group",
        "roles": ["concept", "flow"],
        "concepts": ["kafka", "partition", "consumer group", "offset", "broker", "topic", "rebalance", "parallelism", "throughput", "ordering"],
        "domains": ["de", "net", "dev"],
        "avoid": ["non_kafka"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "spark_join_sim": {
        "visual": "Spark Broadcast Join (small table sent to executors) vs Sort-Merge Shuffle Join across network",
        "roles": ["compare", "concept"],
        "concepts": ["spark", "broadcast join", "shuffle", "sort merge", "pyspark", "executor", "distributed join"],
        "domains": ["de", "py"],
        "avoid": ["non_spark"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "data_skew_salting_sim": {
        "visual": "Overloaded red worker (96%) balanced across 4 mint workers by adding random salt suffix",
        "roles": ["trap_fix", "proof"],
        "concepts": ["skew", "data skew", "salting", "hot key", "oom", "straggler", "spark", "shuffle", "imbalance"],
        "domains": ["de", "py"],
        "avoid": ["non_spark"],
        "schema": '{"workers":["W1","W2","W3","W4"],"before_loads":[14,96,12,15],"after_loads":[38,41,37,39],"before_banner":"...","after_banner":"...","code":"..."}',
        "tier": "sim",
    },
    "spill_to_disk_overflow": {
        "visual": "Executor RAM bar overflowing into slow yellow disk spill area during heavy sort/shuffle",
        "roles": ["trap_fix", "concept"],
        "concepts": ["spill", "disk spill", "oom", "memory", "shuffle", "spark", "sort", "temp"],
        "domains": ["de", "sql"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "cluster_shards": {
        "visual": "Distributed worker load bars lighting up hot imbalanced shard vs even horizontal shards",
        "roles": ["concept", "trap_fix"],
        "concepts": ["shard", "sharding", "hot partition", "skew", "worker", "cluster", "imbalance", "distributed"],
        "domains": ["de", "net", "sql"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "sharding_vs_replication_sim": {
        "visual": "Horizontal data splitting (Sharding) vs identical standby copies (Replication)",
        "roles": ["compare", "concept"],
        "concepts": ["sharding", "replication", "replica", "scale", "read replica", "horizontal", "distributed db"],
        "domains": ["net", "sql", "de", "dev"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "consistent_hashing": {
        "visual": "Circular hash ring mapping keys clockwise to cache nodes with minimal remapping on node change",
        "roles": ["concept", "flow"],
        "concepts": ["consistent hashing", "hash ring", "distributed cache", "sharding", "redis cluster", "virtual nodes", "rebalance"],
        "domains": ["net", "dev", "de"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "bloom_filter": {
        "visual": "Bit array hashed by k functions rejecting missing keys instantly with small false-positive note",
        "roles": ["concept", "proof"],
        "concepts": ["bloom filter", "probabilistic", "bit array", "lookup", "cache", "sstables", "false positive"],
        "domains": ["net", "dev", "de"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "recon_gate": {
        "visual": "Data quality gate checking Source vs Target row count, sum, and nulls before unlocking Gold",
        "roles": ["trap_fix", "proof"],
        "concepts": ["recon", "reconciliation", "data quality", "dq", "row count", "checksum", "validation", "gate", "audit", "migration"],
        "domains": ["de", "bank", "sec", "sf"],
        "avoid": [],
        "schema": '{"gate_pass":false,"checks":[{"label":"...","src":"...","tgt":"...","ok":false}]}',
        "tier": "sim",
    },
    "lineage_map": {
        "visual": "Upstream-to-downstream dependency map lighting up blast radius when a raw column changes",
        "roles": ["flow", "trap_fix"],
        "concepts": ["lineage", "blast radius", "impact", "dependency", "upstream", "downstream", "catalog", "governance"],
        "domains": ["de", "sf", "bi"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "diag",
    },
    "dlq_magnet_routing": {
        "visual": "Poison/malformed messages pulled off the main conveyor into a Dead Letter Queue for safe retry",
        "roles": ["trap_fix", "flow"],
        "concepts": ["dlq", "dead letter", "poison message", "retry", "sqs", "kafka", "failure isolation"],
        "domains": ["de", "aws", "dev"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "retry_jitter_wave": {
        "visual": "Exponential backoff with random jitter waves preventing synchronized retry storms",
        "roles": ["trap_fix", "concept"],
        "concepts": ["retry", "backoff", "jitter", "thundering herd", "resilience", "rate limit", "api failure"],
        "domains": ["dev", "net", "af", "aws"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "sla_countdown_bar": {
        "visual": "Pipeline SLA countdown timer escalating green -> amber -> breach alert",
        "roles": ["trap_fix", "proof"],
        "concepts": ["sla", "deadline", "freshness", "alert", "late data", "eod", "bod", "sod", "latency"],
        "domains": ["de", "af", "bi"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "zombie_task_reaper": {
        "visual": "Heartbeat monitor detecting stuck zombie task and cleanly killing/restarting worker",
        "roles": ["trap_fix", "flow"],
        "concepts": ["zombie", "stuck task", "heartbeat", "worker", "airflow", "timeout", "orphan"],
        "domains": ["af", "de", "dev"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "dag_graph": {
        "visual": "Directed acyclic task graph with dependencies, parallel branches, and auto-retry node",
        "roles": ["flow", "concept"],
        "concepts": ["dag", "airflow", "dbt", "orchestration", "dependency", "workflow", "task", "retry", "schedule", "celery"],
        "domains": ["af", "de", "dev"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "diag",
    },
    "airflow_sensor_vs_defer_sim": {
        "visual": "Polling sensor blocking worker slot vs Deferrable Operator releasing slot until trigger fires",
        "roles": ["compare", "trap_fix"],
        "concepts": ["sensor", "deferrable", "poke", "reschedule", "airflow", "worker slot", "async"],
        "domains": ["af", "de"],
        "avoid": ["non_airflow"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "airflow_dynamic_mapping_sim": {
        "visual": "Airflow .expand() fanning out one task definition dynamically across N arriving files",
        "roles": ["flow", "concept"],
        "concepts": ["dynamic mapping", "expand", "airflow", "fan out", "parallel tasks"],
        "domains": ["af", "de"],
        "avoid": ["non_airflow"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "xcom_vs_s3_sim": {
        "visual": "Tiny metadata DB choking on raw DataFrame XCom vs healthy tiny S3 URI pointer",
        "roles": ["compare", "trap_fix"],
        "concepts": ["xcom", "airflow", "metadata db", "s3 pointer", "oom", "large payload"],
        "domains": ["af", "de", "aws"],
        "avoid": ["non_airflow"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },

    # ── PYTHON, BACKEND, DOCKER, GIT & CI/CD ──────────────────────────────────
    "python_gil_vs_mp_sim": {
        "visual": "Single GIL lock serializing threads vs parallel multi-process CPU cores running freely",
        "roles": ["compare", "concept"],
        "concepts": ["gil", "python", "multiprocessing", "threading", "cpu bound", "io bound", "concurrency", "parallel"],
        "domains": ["py", "dev"],
        "avoid": ["non_python"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "python_generator_vs_list_sim": {
        "visual": "List loading 10M items blowing RAM vs lazy yield generator streaming 1 item at a time",
        "roles": ["compare", "proof"],
        "concepts": ["generator", "yield", "lazy", "list", "memory", "ram", "python", "iterator"],
        "domains": ["py", "dev"],
        "avoid": ["non_python"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "memory_vs_lazy_sim": {
        "visual": "Eager in-memory loading spiking RAM vs lazy chunked streaming keeping footprint tiny",
        "roles": ["compare", "proof"],
        "concepts": ["lazy", "eager", "polars", "pandas", "spark", "streaming", "memory", "oom", "generator"],
        "domains": ["py", "de"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "async_vs_sync_sim": {
        "visual": "Blocking synchronous queue waiting per call vs async event loop juggling I/O concurrently",
        "roles": ["compare", "concept"],
        "concepts": ["async", "sync", "asyncio", "await", "event loop", "blocking", "non-blocking", "concurrency", "fastapi", "node"],
        "domains": ["py", "dev", "net"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "serverless_event_sim": {
        "visual": "Event trigger waking serverless function on demand -> cold/warm execution -> scale to zero",
        "roles": ["flow", "concept"],
        "concepts": ["serverless", "lambda", "event driven", "cold start", "s3 trigger", "scale to zero", "faas"],
        "domains": ["aws", "de", "dev"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "git_flow": {
        "visual": "Interactive Git commit branch graph showing feature branch, merge, rebase, and main line",
        "roles": ["concept", "flow"],
        "concepts": ["git", "branch", "rebase", "merge", "commit", "pull request", "pr", "cherry-pick", "release", "cicd", "version control"],
        "domains": ["dev", "de"],
        "avoid": ["non_git"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "zero_downtime_deploy": {
        "visual": "Blue-Green / Canary traffic switch shifting users smoothly from v1 to v2 with instant rollback",
        "roles": ["flow", "trap_fix"],
        "concepts": ["zero downtime", "blue green", "canary", "deploy", "cicd", "ci/cd", "rollback", "kubernetes", "release"],
        "domains": ["dev", "aws", "net"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "stack_exploded_3d": {
        "visual": "Isometric exploded 3D layer stack separating base, dependencies, build, and runtime layers",
        "roles": ["concept", "flow"],
        "concepts": ["layers", "stack", "docker", "multi-stage", "container", "image", "architecture", "osi", "build"],
        "domains": ["dev", "aws", "net", "de"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },

    # ── CACHING, NETWORKING, SYSTEM DESIGN ────────────────────────────────────
    "memory_box_sim": {
        "visual": "3 stacked speed shelves: Hot Redis Cache (desk) -> RAM (room) -> Slow Disk DB (warehouse)",
        "roles": ["concept", "analogy", "proof"],
        "concepts": ["cache", "redis", "ram", "disk", "ssd", "memory", "hot", "cold", "storage tier", "latency", "l1", "l2", "buffer pool"],
        "domains": ["net", "dev", "de", "sql"],
        "avoid": [],
        "schema": '{"tag":"...","tiers":[{"ico":"...","title":"...","desc":"...","badge":"...","color":"mint|sky|coral"}],"note":"..."}',
        "tier": "sim",
    },
    "cache_pattern_sim": {
        "visual": "Animated Cache-Aside / Write-Through flow showing hit fast-path vs miss DB read + backfill",
        "roles": ["flow", "concept"],
        "concepts": ["cache", "redis", "cache aside", "write through", "ttl", "eviction", "miss", "hit"],
        "domains": ["net", "dev"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "cache_miss": {
        "visual": "Request hitting empty cache (MISS), fetching slow DB, populating cache for subsequent HIT",
        "roles": ["flow", "concept"],
        "concepts": ["cache miss", "cache hit", "redis", "stampede", "latency", "cold cache"],
        "domains": ["net", "dev"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "sequence": {
        "visual": "UML lifeline sequence diagram passing numbered REQ/ACK arrows between actors over time",
        "roles": ["flow", "concept"],
        "concepts": ["sequence", "handshake", "protocol", "oauth", "pkce", "api flow", "request", "response", "auth", "rpc", "call flow"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"actors":["Client","Server"],"messages":[{"from":0,"to":1,"text":"...","badge":"REQ","state":"normal|hit"}],"footer":"..."}',
        "tier": "diag",
    },
    "state_machine": {
        "visual": "State nodes connected by labeled event arrows transitioning lifecycle status live",
        "roles": ["flow", "concept"],
        "concepts": ["state machine", "lifecycle", "status", "transition", "retry", "order status", "job state", "circuit breaker"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"states":["QUEUED","RUNNING","DONE","RETRY"],"events":["start","ok","err"]}',
        "tier": "diag",
    },
    "load_balancer": {
        "visual": "Single ingress gateway fanning incoming user requests evenly across healthy backend servers",
        "roles": ["flow", "concept"],
        "concepts": ["load balancer", "round robin", "nginx", "alb", "traffic", "horizontal scale", "health check"],
        "domains": ["net", "aws", "dev"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "rate_limiter": {
        "visual": "Gateway throttling excess burst requests into 429 Too Many Requests while normal traffic passes",
        "roles": ["flow", "trap_fix"],
        "concepts": ["rate limit", "throttle", "429", "ddos", "api gateway", "quota", "burst"],
        "domains": ["net", "dev", "sec", "aws"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "rate_limit_bucket_sim": {
        "visual": "Animated Token Bucket filling steadily and consuming 1 token per allowed API request",
        "roles": ["concept", "analogy"],
        "concepts": ["token bucket", "leaky bucket", "rate limiter", "burst", "refill", "429"],
        "domains": ["net", "dev", "sec"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "circuit_breaker": {
        "visual": "Electrical breaker flipping Closed -> Open (fail fast) -> Half-Open probe to save crashing services",
        "roles": ["concept", "trap_fix"],
        "concepts": ["circuit breaker", "fail fast", "cascade failure", "resilience", "microservice", "fallback"],
        "domains": ["net", "dev"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "cqrs_pattern": {
        "visual": "Separate Write command DB syncing asynchronously to optimized Read query projection",
        "roles": ["concept", "flow"],
        "concepts": ["cqrs", "event sourcing", "read write split", "projection", "microservice"],
        "domains": ["net", "dev", "de"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "saga_pattern": {
        "visual": "Multi-service distributed transaction executing forward steps or compensating rollbacks on error",
        "roles": ["flow", "trap_fix"],
        "concepts": ["saga", "distributed transaction", "compensation", "rollback", "microservice", "payment"],
        "domains": ["net", "dev", "bank"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "cap_theorem_sim": {
        "visual": "Triangle showing Consistency, Availability, and Partition Tolerance (pick 2 during split)",
        "roles": ["concept", "compare"],
        "concepts": ["cap", "cap theorem", "consistency", "availability", "partition tolerance", "cp", "ap", "distributed"],
        "domains": ["net", "sql", "de", "dev"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "dns_lookup": {
        "visual": "Domain name resolving hop-by-hop: Browser -> Resolver -> Root -> TLD -> Authoritative IP",
        "roles": ["flow", "concept"],
        "concepts": ["dns", "domain", "ip", "nameserver", "ttl", "resolver", "url"],
        "domains": ["net", "dev", "aws"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "live_telemetry": {
        "visual": "Real-time observability dashboard plotting latency p99, RPS, and error-rate sparklines",
        "roles": ["proof", "data"],
        "concepts": ["telemetry", "observability", "monitoring", "prometheus", "grafana", "p99", "metrics", "alert", "slo"],
        "domains": ["dev", "net", "aws", "de"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },

    # ── SECURITY, PRIVACY, CLOUD NETWORK & BANKING ────────────────────────────
    "vpc_network": {
        "visual": "Nested cloud VPC boundary keeping public gateway exposed and private DB subnet isolated",
        "roles": ["concept", "flow"],
        "concepts": ["vpc", "subnet", "private", "public", "firewall", "security group", "aws", "cloud security", "network"],
        "domains": ["sec", "aws", "net"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "diag",
    },
    "privatelink_vs_nat_sim": {
        "visual": "Packet taking risky expensive public internet via NAT vs private cloud backbone via PrivateLink",
        "roles": ["compare", "flow"],
        "concepts": ["privatelink", "nat gateway", "egress", "vpc endpoint", "private backbone", "aws"],
        "domains": ["sec", "aws", "net"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "pii_masking_lens_sim": {
        "visual": "Same database table switching live between Admin (full email/phone) vs Analyst (masked PII + RLS)",
        "roles": ["concept", "proof"],
        "concepts": ["pii", "masking", "rls", "row level security", "rbac", "privacy", "dpdpa", "gdpr", "hipaa", "consent", "encryption"],
        "domains": ["sec", "de", "sf", "sql"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "zero_trust_mesh_sim": {
        "visual": "Every internal service request verified continuously via identity, mTLS & policy before pass",
        "roles": ["concept", "flow"],
        "concepts": ["zero trust", "mtls", "service mesh", "verify", "least privilege", "iam", "security"],
        "domains": ["sec", "net", "aws"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "tls_handshake_sim": {
        "visual": "Client & Server exchanging Hello, Cert verification, key share, and encrypted HTTPS channel",
        "roles": ["flow", "concept"],
        "concepts": ["tls", "ssl", "https", "handshake", "certificate", "encryption", "public key", "cipher"],
        "domains": ["sec", "net", "dev"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "oauth_jwt_flow_sim": {
        "visual": "Auth redirect flow exchanging code + PKCE verifier for signed JWT access token",
        "roles": ["flow", "concept"],
        "concepts": ["oauth", "oauth2", "pkce", "jwt", "token", "login", "sso", "oidc", "authentication", "mobile auth", "authorization"],
        "domains": ["sec", "dev", "net"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "upi_geo_fraud_sim": {
        "visual": "Impossible-travel map alert flagging two payment attempts minutes apart from distant cities",
        "roles": ["hook", "concept"],
        "concepts": ["fraud", "upi", "impossible travel", "geo", "risk score", "anomaly", "banking", "payment"],
        "domains": ["bank", "sec"],
        "avoid": ["non_bank"],
        "schema": '{"header":"...","loc_a":"...","time_a":"...","loc_b":"...","time_b":"...","risk_start":15,"risk_end":94,"hold_text":"..."}',
        "tier": "sim",
    },
    "ledger_match_sim": {
        "visual": "Two-column financial ledger matching transactions row-by-row and flagging missing entries",
        "roles": ["concept", "proof"],
        "concepts": ["ledger", "reconciliation", "upi", "settlement", "missing row", "banking", "payment"],
        "domains": ["bank", "de"],
        "avoid": ["non_bank"],
        "schema": '{"left_title":"...","right_title":"...","rows":[{"id":"...","left":"...","right":"...","state":"ok|bad","label":"..."}]}',
        "tier": "sim",
    },
    "double_entry_ledger_sim": {
        "visual": "Balanced Debit vs Credit journal entries verifying net sum equals zero",
        "roles": ["concept", "proof"],
        "concepts": ["double entry", "debit", "credit", "ledger", "accounting", "fintech", "banking"],
        "domains": ["bank", "de"],
        "avoid": ["non_bank"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "idempotency_sim": {
        "visual": "Double-tap payment retry carrying the same idempotency key so user is charged only ONCE",
        "roles": ["concept", "trap_fix"],
        "concepts": ["idempotency", "double charge", "retry", "payment", "api", "dedup key", "webhook"],
        "domains": ["bank", "dev", "net"],
        "avoid": [],
        "schema": '{"tap1_title":"...","tap1_key":"...","tap1_result":"...","tap2_title":"...","tap2_key":"...","tap2_result":"...","bad_title":"...","bad_val":"...","good_title":"...","good_val":"..."}',
        "tier": "sim",
    },
    "bank_safety_shield": {
        "visual": "3 concentric security shield layers defending a banking transaction end to end",
        "roles": ["trap_fix", "outro"],
        "concepts": ["banking security", "fraud defense", "3 layer shield", "payment safety", "kyc", "aml"],
        "domains": ["bank", "sec"],
        "avoid": ["non_bank"],
        "schema": '{"start_label":"...","shields":[{"ico":"...","t":"...","s":"..."}],"end_label":"..."}',
        "tier": "sim",
    },

    # ── AI, LLM, RAG, AGENTS & MCP ────────────────────────────────────────────
    "agent_loop": {
        "visual": "Autonomous AI cycle spinning Goal -> Plan -> Tool Call -> Observe -> Final Answer",
        "roles": ["concept", "flow"],
        "concepts": ["ai agent", "agent", "llm", "tool call", "react loop", "autonomous", "function calling"],
        "domains": ["ai"],
        "avoid": ["non_ai"],
        "schema": '{"active_step":2,"steps":[{"label":"GOAL","title":"...","icon":"..."}]}',
        "tier": "sim",
    },
    "rag_pipeline": {
        "visual": "Documents chunked -> embedded into Vector DB -> top-K retrieved -> grounded LLM answer",
        "roles": ["flow", "concept"],
        "concepts": ["rag", "retrieval", "embedding", "vector", "llm", "knowledge base", "grounding"],
        "domains": ["ai"],
        "avoid": ["non_ai"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "rag_chunk_radar": {
        "visual": "Cosine-similarity radar ranking candidate document chunks and keeping only top-K relevant hits",
        "roles": ["concept", "proof"],
        "concepts": ["rag", "chunk", "top-k", "cosine", "similarity", "rerank", "retrieval"],
        "domains": ["ai"],
        "avoid": ["non_ai"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "context_window_meter": {
        "visual": "Token capacity gauge filling with system prompt, history & RAG chunks showing pruning alert",
        "roles": ["trap_fix", "concept"],
        "concepts": ["context window", "tokens", "llm", "pruning", "cost", "memory"],
        "domains": ["ai"],
        "avoid": ["non_ai"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "guardrail_tripwire": {
        "visual": "Incoming prompt injection / PII leak attempt tripped and blocked by safety guardrail",
        "roles": ["trap_fix", "concept"],
        "concepts": ["guardrail", "prompt injection", "jailbreak", "ai safety", "llm security", "pii"],
        "domains": ["ai", "sec"],
        "avoid": ["non_ai"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "hallucination_audit_pin": {
        "visual": "LLM answer sentences audited with green source citation pins vs red unsupported claims",
        "roles": ["proof", "trap_fix"],
        "concepts": ["hallucination", "citation", "grounding", "eval", "verification", "rag", "llm"],
        "domains": ["ai"],
        "avoid": ["non_ai"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "mcp_architecture": {
        "visual": "AI Host connecting via standardized MCP Client-Server bridge to DB, GitHub, and Files tools",
        "roles": ["flow", "concept"],
        "concepts": ["mcp", "model context protocol", "tool server", "ai integration", "llm"],
        "domains": ["ai"],
        "avoid": ["non_ai"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "vector_search": {
        "visual": "2D embedding space plotting query star finding nearest semantic neighbor dots",
        "roles": ["concept", "proof"],
        "concepts": ["vector", "embedding", "similarity", "nearest neighbor", "semantic search", "pgvector", "pinecone"],
        "domains": ["ai", "de"],
        "avoid": ["non_ai"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "multi_agent_crew": {
        "visual": "Orchestrator delegating specialized tasks to Researcher, Coder, and Reviewer agents",
        "roles": ["flow", "concept"],
        "concepts": ["multi agent", "crew", "orchestrator", "swarm", "delegation", "ai agent"],
        "domains": ["ai"],
        "avoid": ["non_ai"],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },

    # ── BI, ANALYTICS & EXPERIMENTATION ───────────────────────────────────────
    "cohort_retention_sim": {
        "visual": "Weekly/monthly retention triangle heatmap fading from D1 to D30 cohorts",
        "roles": ["data", "proof"],
        "concepts": ["cohort", "retention", "churn", "analytics", "bi", "saas", "d30"],
        "domains": ["bi", "sql"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "ab_test_split_sim": {
        "visual": "Incoming traffic split 50/50 into Control vs Variant A/B groups computing lift & significance",
        "roles": ["concept", "proof"],
        "concepts": ["ab test", "experiment", "control", "variant", "conversion", "p-value", "analytics"],
        "domains": ["bi", "dev"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "sim",
    },
    "funnel_chart": {
        "visual": "Step-down conversion funnel showing drop-off percentages between stages",
        "roles": ["data", "proof"],
        "concepts": ["funnel", "conversion", "dropoff", "filtering", "stages", "bi"],
        "domains": ["bi", "any"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "diag",
    },
    "traffic_funnel_filter_sim": {
        "visual": "Animated dots shrinking through sieves (FROM -> WHERE -> DISTINCT -> LIMIT)",
        "roles": ["concept", "flow"],
        "concepts": ["filter", "where", "funnel", "sieve", "prune", "dedup", "shrink", "limit", "selectivity"],
        "domains": ["sql", "de", "bi"],
        "avoid": [],
        "schema": '{"tag":"...","stages":[{"label":"...","count":"...","dots":10}]}',
        "tier": "sim",
    },

    # ── INTERVIEW & QUIZ PACK ─────────────────────────────────────────────────
    "mcq_quiz": {
        "visual": "4-option interactive quiz card ticking down and highlighting the correct answer",
        "roles": ["hook", "proof"],
        "concepts": ["quiz", "mcq", "multiple choice", "mock test", "trivia", "test yourself"],
        "domains": ["any"],
        "avoid": ["non_quiz"],
        "schema": '{"tag":"...","question":"...","options":["A","B","C","D"],"correct_idx":1,"explain":"..."}',
        "tier": "sim",
    },
    "fill_in_blank": {
        "visual": "Code/SQL line with blank slot filled dynamically from 4 token pills",
        "roles": ["hook", "code"],
        "concepts": ["quiz", "fill in blank", "mock test", "practice"],
        "domains": ["sql", "py"],
        "avoid": ["non_quiz"],
        "schema": '{"tag":"...","prefix":"...","suffix":"...","tokens":["..."],"answer":"..."}',
        "tier": "sim",
    },
    "match_the_pairs": {
        "visual": "Two columns animating connector lines pairing concepts with their correct definitions",
        "roles": ["concept", "proof"],
        "concepts": ["quiz", "match pairs", "cheat sheet", "mock test"],
        "domains": ["any"],
        "avoid": ["non_quiz"],
        "schema": '{"left":["..."],"right":["..."],"pairs":[0,1,2]}',
        "tier": "sim",
    },
    "odd_one_out": {
        "visual": "4 cards popping out the single item that doesn't belong with crisp reason pill",
        "roles": ["hook", "compare"],
        "concepts": ["quiz", "odd one out", "spot difference", "mock test"],
        "domains": ["any"],
        "avoid": ["non_quiz"],
        "schema": '{"items":["..."],"odd_idx":3,"reason":"..."}',
        "tier": "sim",
    },
    "two_truths_one_lie": {
        "visual": "3 bold statements revealing which 2 are true and stamping the 1 myth FALSE",
        "roles": ["hook", "trap_fix"],
        "concepts": ["quiz", "two truths", "myth", "lie", "mock test"],
        "domains": ["any"],
        "avoid": ["non_quiz"],
        "schema": '{"items":["..."],"lie_idx":2,"explain":"..."}',
        "tier": "sim",
    },
    "roleplay_split": {
        "visual": "Split Interviewer question card vs Senior Engineer crisp answer card",
        "roles": ["compare", "outro"],
        "concepts": ["roleplay", "interviewer", "candidate", "answer", "mock interview", "quiz"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"q":"...","a":"..."}',
        "tier": "sim",
    },

    # ── GENERAL STRUCTURAL DIAGRAMS & OUTROS ──────────────────────────────────
    "vertical_stack": {
        "visual": "Top-to-bottom stacked component cards connected by animated downward flow packets",
        "roles": ["flow"],
        "concepts": ["stack", "layers", "vertical", "pipeline", "tiers"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"active_step":1,"packet":"...","nodes":[{"brand":"...","title":"...","desc":"..."}]}',
        "tier": "diag",
    },
    "s_curve": {
        "visual": "Winding S-curve path connecting 4 ordered milestones with flowing glowing dot",
        "roles": ["flow"],
        "concepts": ["journey", "roadmap", "pipeline", "workflow", "steps"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"active_step":2,"nodes":[{"brand":"...","title":"...","desc":"..."}]}',
        "tier": "diag",
    },
    "horizontal_pan": {
        "visual": "Left-to-right stage strip panning across ordered steps",
        "roles": ["flow"],
        "concepts": ["pipeline", "timeline", "steps", "left to right", "sequence"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"active_step":1,"nodes":[{"brand":"...","title":"...","desc":"..."}]}',
        "tier": "diag",
    },
    "fan_out": {
        "visual": "Single central hub broadcasting packets simultaneously out to 4 consumer targets",
        "roles": ["flow", "concept"],
        "concepts": ["fan out", "broadcast", "pub sub", "sns", "kafka", "hub", "multiple consumers", "event"],
        "domains": ["de", "aws", "net", "dev"],
        "avoid": [],
        "schema": '{"hub":{"brand":"...","title":"...","sub":"..."},"targets":[{"brand":"...","title":"..."}]}',
        "tier": "diag",
    },
    "fork_join": {
        "visual": "Single input forking into parallel worker branches then merging into one output",
        "roles": ["flow", "concept"],
        "concepts": ["parallel", "fork", "join", "map reduce", "branch", "fan in", "dag"],
        "domains": ["de", "af", "dev"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "diag",
    },
    "swimlane": {
        "visual": "Multi-lane responsibility diagram separating Client, Service, DB, and Queue actions",
        "roles": ["flow"],
        "concepts": ["swimlane", "handoff", "team", "service", "roles", "architecture", "ownership"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "diag",
    },
    "portal_walkthrough": {
        "visual": "Clean step-by-step cloud console / UI card walkthrough",
        "roles": ["flow", "concept"],
        "concepts": ["console", "portal", "setup", "settings", "ui", "walkthrough", "dashboard"],
        "domains": ["aws", "sf", "bi"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "diag",
    },
    "flowchart": {
        "visual": "Decision diamond flowchart routing YES/NO branches cleanly",
        "roles": ["concept", "flow", "trap_fix"],
        "concepts": ["decision", "flowchart", "if else", "when to use", "choose", "routing", "rule"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"start":"...","condition":"...","yes":"...","no":"..."}',
        "tier": "diag",
    },
    "pyramid_tier": {
        "visual": "3-tier hierarchy pyramid ranking foundation, core layer, and peak goal",
        "roles": ["concept", "summary"],
        "concepts": ["hierarchy", "pillars", "layers", "foundation", "priority", "levels", "governance"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "diag",
    },
    "radial_hub": {
        "visual": "Central core node surrounded by 4-6 connected capability spokes",
        "roles": ["concept", "hook"],
        "concepts": ["overview", "ecosystem", "components", "hub", "core", "features"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"title":"...","center":"..."}',
        "tier": "diag",
    },
    "kanban_board": {
        "visual": "3-column Kanban board moving task cards across To Do -> Doing -> Done",
        "roles": ["flow", "concept"],
        "concepts": ["workflow", "stages", "lifecycle", "process", "agile", "deployment"],
        "domains": ["dev", "af", "any"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "diag",
    },
    "kpi_quad": {
        "visual": "2x2 grid of bold stat/outcome cards summarizing 4 crisp numbers or takeaways",
        "roles": ["proof", "outro"],
        "concepts": ["kpi", "metrics", "outcomes", "summary", "takeaway", "results", "impact", "pillars"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "diag",
    },
    "heatmap_grid": {
        "visual": "Color-intensity matrix grid spotlighting hot bottleneck cells vs cool healthy zones",
        "roles": ["data", "trap_fix"],
        "concepts": ["heatmap", "hot spot", "bottleneck", "density", "load", "latency", "distribution"],
        "domains": ["de", "bi", "net", "sql"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "diag",
    },
    "step_stepper": {
        "visual": "Numbered step progression lighting up 1 -> 2 -> 3 -> 4 milestones",
        "roles": ["flow", "concept"],
        "concepts": ["steps", "checklist", "tutorial", "guide", "onboarding"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "diag",
    },
    "checklist_rules": {
        "visual": "Clean checkmarked rule list summarizing 4 actionable golden takeaways",
        "roles": ["outro", "trap_fix"],
        "concepts": ["checklist", "rules", "summary", "takeaway", "best practices", "golden rules", "compliance", "consent"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"rules":["Rule 1","Rule 2","Rule 3","Rule 4"]}',
        "tier": "diag",
    },
    "cta_outro": {
        "visual": "Bold closing banner with crisp takeaway headline + Save/Follow action card",
        "roles": ["outro"],
        "concepts": ["outro", "cta", "save", "follow", "summary", "wrap"],
        "domains": ["any"],
        "avoid": [],
        "schema": '{"headline":"...","sub":"..."}',
        "tier": "diag",
    },
    "toy_clay_diorama_sim": {
        "visual": "3D Blender / Stop-Motion Toy-Clay diorama clip with animated physical craft pieces",
        "roles": ["concept", "flow"],
        "concepts": ["kafka", "spark skew", "zero trust", "data pipeline", "medallion", "diorama", "3d"],
        "domains": ["de", "sec"],
        "avoid": ["non_diorama"],
        "schema": '{"scene_key":"kafka_clay|spark_skew_clay|zero_trust_clay|data_pipeline_3d","tag":"TOY-CLAY 3D"}',
        "tier": "sim",
    },
    # 10 Generic clay layout primitives (tier="layout" — lower priority than real simulators!)
    "clay_orbit_mesh": {"visual": "Orbital nodes rotating around a central concept", "roles": ["concept"], "concepts": ["ecosystem", "orbit", "hub"], "domains": ["any"], "avoid": [], "schema": '{"title":"..."}', "tier": "layout"},
    "clay_star_spoke": {"visual": "Hub-and-spoke star topology diagram", "roles": ["flow"], "concepts": ["hub", "spoke", "star"], "domains": ["any"], "avoid": [], "schema": '{"title":"..."}', "tier": "layout"},
    "clay_tree_hierarchy": {"visual": "Top-down branching tree hierarchy", "roles": ["concept"], "concepts": ["tree", "hierarchy", "taxonomy"], "domains": ["any"], "avoid": [], "schema": '{"title":"..."}', "tier": "layout"},
    "clay_ring_token": {"visual": "Circular token ring passing packets node to node", "roles": ["flow"], "concepts": ["ring", "loop", "consistent", "cycle"], "domains": ["any"], "avoid": [], "schema": '{"title":"..."}', "tier": "layout"},
    "clay_mesh_matrix": {"visual": "Interconnected grid mesh of peer services", "roles": ["flow"], "concepts": ["mesh", "microservices", "peers"], "domains": ["net", "dev"], "avoid": [], "schema": '{"title":"..."}', "tier": "layout"},
    "clay_diagonal_stair": {"visual": "Ascending diagonal staircase showing maturity stages", "roles": ["flow"], "concepts": ["progression", "maturity", "levels"], "domains": ["any"], "avoid": [], "schema": '{"title":"..."}', "tier": "layout"},
    "clay_hourglass_funnel": {"visual": "Hourglass bottleneck narrowing then expanding", "roles": ["concept"], "concepts": ["bottleneck", "funnel", "choke"], "domains": ["any"], "avoid": [], "schema": '{"title":"..."}', "tier": "layout"},
    "clay_bridge_tunnel": {"visual": "Two systems linked across a secure bridge tunnel", "roles": ["flow"], "concepts": ["bridge", "migration", "sync", "tunnel"], "domains": ["de", "sec", "aws"], "avoid": [], "schema": '{"title":"..."}', "tier": "layout"},
    "clay_cascade_waves": {"visual": "Cascading waves propagating downstream updates", "roles": ["flow"], "concepts": ["cascade", "ripple", "propagation"], "domains": ["any"], "avoid": [], "schema": '{"title":"..."}', "tier": "layout"},
}

_STOP = {
    "the", "and", "for", "with", "that", "this", "from", "into", "your", "about",
    "what", "when", "where", "which", "who", "how", "why", "explain", "describe",
    "difference", "between", "main", "simple", "best", "guide", "tutorial", "basics",
    "learn", "understand", "example", "examples", "using", "use", "used", "does",
    "make", "works", "work", "real", "world", "production", "question", "questions",
    "cleanly", "step", "steps", "concept", "theory", "overview", "matters", "strategy",
}


def _tokens(text: str) -> set[str]:
    low = (text or "").lower()
    raw = {w for w in re.findall(r"[a-z0-9_+.-]+", low) if len(w) >= 2}
    return {w for w in raw if w not in _STOP} or raw


def _detect_topic_flags(text: str) -> dict[str, bool]:
    low = (text or "").lower()
    def _has(*kws: str) -> bool:
        for k in kws:
            if " " in k or "-" in k or "/" in k:
                if k in low:
                    return True
            elif re.search(rf"\b{re.escape(k)}\b", low):
                return True
        return False

    return {
        "ai": _has("ai", "llm", "agent", "rag", "mcp", "vector", "embedding", "prompt", "hallucination", "token", "langchain", "gemini", "openai", "claude"),
        "bank": _has("bank", "banking", "upi", "ledger", "payment", "fraud", "kyc", "aml", "neft", "rtgs", "imps", "chargeback", "debit", "credit", "fintech"),
        "sql": _has("sql", "select", "join", "where", "group by", "window", "rank", "dense_rank", "row_number", "cte", "subquery", "postgres", "mysql", "bigquery", "snowflake", "redshift", "table", "query", "index", "btree", "scd", "normalization"),
        "kafka": _has("kafka", "consumer group", "broker", "offset", "rebalance", "debezium"),
        "spark": _has("spark", "pyspark", "executor", "shuffle", "salting", "skew", "broadcast join", "dataframe"),
        "airflow": _has("airflow", "dag", "xcom", "sensor", "deferrable", "celery", "taskgroup"),
        "python": _has("python", "pyspark", "pandas", "polars", "gil", "asyncio", "generator", "yield", "multiprocessing", "decorator", "fastapi", "duckdb"),
        "git": _has("git", "rebase", "merge", "branch", "cherry-pick", "pull request", "commit"),
        "docker": _has("docker", "dockerfile", "container", "multi-stage", "kubernetes", "k8s", "helm"),
        "quiz": _has("quiz", "mcq", "mock test", "odd one out", "two truths", "fill in blank"),
        "compliance": _has("dpdpa", "gdpr", "hipaa", "pci", "soc2", "soc 2", "iso 27001", "compliance", "consent", "privacy"),
        "index": _has("index", "btree", "b-tree", "full scan", "seek", "explain analyze", "lookup"),
        "sql_partition": _has("partition pruning", "micro-partition", "cluster key", "full table scan", "sql bill") or (
            _has("partition") and not _has("kafka", "consumer", "broker", "topic", "stream", "spark", "cap", "cap theorem")
        ),
    }


def is_engine_disqualified(eng: str, flags: dict[str, bool], topic: str = "") -> str | None:
    """Return a crisp reason string if this engine is WRONG for the topic, else None."""
    meta = ENGINE_CATALOG.get(eng)
    if not meta:
        return None
    for cond in meta.get("avoid", []):
        if cond == "non_ai" and not flags["ai"]:
            return "AI-only engine on non-AI topic"
        if cond == "non_bank" and not flags["bank"]:
            return "Banking-only engine on non-banking topic"
        if cond == "non_sql" and not flags["sql"]:
            return "SQL-only engine on non-SQL topic"
        if cond == "non_kafka" and not flags["kafka"]:
            return "Kafka-only engine on non-Kafka topic"
        if cond == "non_spark" and not flags["spark"]:
            return "Spark-only engine on non-Spark topic"
        if cond == "non_airflow" and not flags["airflow"]:
            return "Airflow-only engine on non-Airflow topic"
        if cond == "non_python" and not flags["python"]:
            return "Python-only engine on non-Python topic"
        if cond == "non_git" and not flags["git"]:
            return "Git-only engine on non-Git topic"
        if cond == "non_quiz" and not flags["quiz"]:
            return "Quiz engine on non-quiz topic"
        if cond == "non_index" and not flags["index"]:
            return "Index engine on non-index topic"
        if cond == "non_sql_partition" and not flags["sql_partition"]:
            return "SQL partition engine on non-SQL-partition topic"
        if cond == "pure_compliance" and flags["compliance"] and not flags["index"]:
            return "Speed/error hype engine inappropriate for compliance topic"
        if cond == "pure_sql" and flags["sql"] and not flags["python"]:
            return "Python IDE used for pure SQL query"
        if cond == "pure_git" and flags["git"] and not flags["sql"]:
            return "SQL IDE used for Git topic"
        if cond == "pure_docker" and flags["docker"] and not flags["sql"]:
            return "SQL IDE used for Docker topic"
        if cond == "non_diorama":
            try:
                from backend.clay_dioramas import match_diorama_key
                if not match_diorama_key(topic, min_score=2):
                    return "No matching 3D diorama asset for this topic"
            except Exception:
                return "Diorama matcher unavailable"
    return None


def get_engine_meta(eng: str) -> dict[str, Any]:
    """Return semantic metadata for ANY of the 2,243 engines (real catalog + smart fallback)."""
    if eng in ENGINE_CATALOG:
        return ENGINE_CATALOG[eng]
    if eng.startswith("ctopo_"):
        return {
            "visual": "3D Clay topology preset wrapping a generic node layout",
            "roles": ["flow"],
            "concepts": list(_tokens(eng.replace("ctopo_", "").replace("_", " "))),
            "domains": ["de"],
            "avoid": [],
            "schema": '{"title":"..."}',
            "tier": "wrapper",
        }
    return {
        "visual": "Preset wrapper reusing a core engine with pre-filled nodes",
        "roles": ["concept", "flow"],
        "concepts": list(_tokens(eng.replace("_", " "))),
        "domains": ["any"],
        "avoid": [],
        "schema": '{"title":"..."}',
        "tier": "wrapper",
    }


def score_engine_semantic(
    eng: str,
    text: str,
    domain: str,
    flags: dict[str, bool],
    role: str | None = None,
    banned: set[str] | None = None,
    variant: int = 0,
) -> tuple[int, str]:
    """Score an engine by ACTUAL semantic meaning (concepts + visual + role + domain - avoid)."""
    if banned and eng in banned:
        return -100, "banned (anti-repetition)"
    disq = is_engine_disqualified(eng, flags, topic=text)
    if disq:
        return -100, disq

    meta = get_engine_meta(eng)
    low = (text or "").lower()
    toks = _tokens(text)
    reasons: list[str] = []
    sc = 0

    # Tier preference: real interactive simulators ALWAYS beat generic wrappers!
    tier = meta.get("tier", "wrapper")
    if tier == "sim":
        sc += 6
    elif tier == "diag":
        sc += 3
    elif tier == "layout":
        sc += 1
    else:
        sc -= 6  # Deprioritize blind wrapper packs unless strongly matched

    # Concept phrase matching (rich semantic match, NOT filename split!)
    concept_hits: list[str] = []
    for c in meta.get("concepts", []):
        cl = c.lower()
        if " " in cl:
            if cl in low:
                sc += 16
                concept_hits.append(cl)
        elif re.search(rf"\b{re.escape(cl)}\b", low):
            sc += 10
            concept_hits.append(cl)
    if concept_hits:
        reasons.append(f"matches {', '.join(concept_hits[:3])}")

    # Visual description token overlap
    vis_toks = _tokens(meta.get("visual", ""))
    vis_hit = toks & vis_toks
    if vis_hit:
        sc += min(len(vis_hit) * 4, 12)

    # Role fit
    if role:
        if role in meta.get("roles", []):
            sc += 14
            reasons.append(f"fits '{role}' beat")
        else:
            sc -= 8

    # Domain affinity
    doms = meta.get("domains", ["any"])
    if domain in doms:
        sc += 7
    elif "any" in doms:
        sc += 2

    # Tiny deterministic tie-jitter so different topics / regenerate clicks rotate cleanly
    tie = int(hashlib.md5(f"{low}|{role}|{variant}|{eng}".encode("utf-8")).hexdigest()[:6], 16) % 3
    sc += tie

    reason = f"{meta['visual']}" + (f" ({'; '.join(reasons)})" if reasons else "")
    return sc, reason


def rank_engines_semantic(
    topic: str,
    domain: str,
    role: str | None = None,
    banned: list[str] | None = None,
    variant: int = 0,
    limit: int = 24,
) -> list[tuple[str, int, str]]:
    """Return top semantically matched REAL engines: [(engine_id, score, visual_reason), ...]."""
    flags = _detect_topic_flags(topic)
    banned_set = set(banned or [])
    scored: list[tuple[int, str, str, str]] = []
    for eng in ENGINE_CATALOG:
        sc, reason = score_engine_semantic(eng, topic, domain, flags, role=role, banned=banned_set, variant=variant)
        if sc <= -50:
            continue
        tie = hashlib.md5(f"{topic.lower()}|{variant}|{eng}".encode("utf-8")).hexdigest()
        scored.append((sc, tie, eng, reason))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [(e, sc, r) for sc, _, e, r in scored[:limit]]


def format_catalog_for_llm(
    topic: str,
    domain: str,
    banned: list[str] | None = None,
    variant: int = 0,
    max_entries: int = 26,
) -> str:
    """Build a compact semantic engine menu so the LLM UNDERSTANDS what each engine renders."""
    # Pull best per role so the LLM gets balanced coverage (hooks, concepts, flows, code, comparisons, proofs, outros)
    picked: list[str] = []
    seen: set[str] = set()
    role_quotas = [
        ("hook", 3),
        ("concept", 6),
        ("flow", 5),
        ("compare", 4),
        ("code", 3),
        ("proof", 3),
        ("trap_fix", 3),
        ("outro", 2),
    ]
    for role, quota in role_quotas:
        ranked = rank_engines_semantic(topic, domain, role=role, banned=banned, variant=variant, limit=12)
        added = 0
        for eng, sc, _ in ranked:
            if eng in seen:
                continue
            if sc < 0 and role not in ("outro",):
                continue
            picked.append(eng)
            seen.add(eng)
            added += 1
            if added >= quota or len(picked) >= max_entries:
                break
        if len(picked) >= max_entries:
            break

    lines: list[str] = []
    for eng in picked:
        m = ENGINE_CATALOG[eng]
        roles = "/".join(m["roles"][:3])
        lines.append(f"- {eng} [{roles}] — {m['visual']}. data: {m['schema']}")
    return "\n".join(lines)


def validate_and_explain_plan(
    beats: list[dict[str, Any]],
    topic: str,
    domain: str,
    title: str = "",
) -> tuple[list[dict[str, Any]], list[str]]:
    """Stage 2 Semantic Critic: enforce visual-topic fit, zero duplicates, valid roles & attach engine_reason."""
    flags = _detect_topic_flags(topic)
    notes: list[str] = []
    used: set[str] = set()
    total = len(beats)

    for i, b in enumerate(beats):
        eng = str(b.get("engine") or "").strip()
        is_first = (i == 0)
        is_last = (i == total - 1)
        beat_text = f"{topic} {b.get('label', '')} {b.get('spoken_text', '')} {b.get('visual_goal', '')}"
        beat_role = "hook" if is_first else ("outro" if is_last else str(b.get("role") or ""))
        if not beat_role:
            lbl = f"{b.get('label', '')} {b.get('spoken_text', '')}".lower()
            if any(w in lbl for w in ("code", "query", "sql", "python", "snippet")):
                beat_role = "code"
            elif any(w in lbl for w in ("vs", "compare", "diff", "tradeoff")):
                beat_role = "compare"
            elif any(w in lbl for w in ("proof", "result", "speed", "benchmark", "fast")):
                beat_role = "proof"
            elif any(w in lbl for w in ("trap", "mistake", "fix", "error", "tip")):
                beat_role = "trap_fix"
            elif any(w in lbl for w in ("flow", "pipeline", "step", "journey", "sequence")):
                beat_role = "flow"
            else:
                beat_role = "concept"

        disq = is_engine_disqualified(eng, flags, topic=beat_text) if eng else "empty engine"
        role_bad = False
        if is_first and eng in ("cta_outro", "checklist_rules"):
            role_bad = True
            disq = "outro engine placed on opening hook"
        elif is_last and eng in ("viral_hook", "kinetic_cut_hook_sim"):
            role_bad = True
            disq = "hook engine placed on closing outro"
        # Prevent SQL code_sql / Python code_python mismatch based on actual spoken/data content
        data_blob = f"{b.get('spoken_text', '')} {b.get('data', '')}".lower()
        if eng == "code_python" and re.search(r"\b(select|from|where|group by|order by|merge into|create table)\b", data_blob) and not re.search(r"\b(def |import |spark\.|pd\.|pl\.|asyncio)\b", data_blob):
            disq = "code_python used for SQL snippet"
            eng = "code_sql" if "code_sql" not in used else ""
        if eng in used and not b.get("_locked_engine"):
            disq = f"duplicate engine '{eng}' in same reel"

        if (not eng or disq or role_bad) and not b.get("_locked_engine"):
            old_eng = eng
            ranked = rank_engines_semantic(beat_text, domain, role=beat_role, banned=list(used), limit=8)
            if ranked:
                eng = ranked[0][0]
                notes.append(f"b{i+1}: swapped '{old_eng}' -> '{eng}' ({disq or 'better fit'})")
            else:
                eng = "checklist_rules" if is_last else "arrow_pipeline_trace_sim"
                notes.append(f"b{i+1}: fallback '{eng}'")
            b["engine"] = eng

        used.add(eng)
        meta = get_engine_meta(eng)
        b["role"] = beat_role
        b["engine_reason"] = f"{meta['visual']}"
        b["data"] = hydrate_beat_data(b, topic=topic, title=title)
        _sync_highlight_word(b)

    return beats, notes


def _sync_highlight_word(beat: dict[str, Any]) -> None:
    """Ensure highlight_word ACTUALLY appears inside spoken_text so Karaoke pops on a real spoken word."""
    spoken = str(beat.get("spoken_text") or "").strip()
    if not spoken:
        return
    # Strip any stray emojis from spoken narration for clean TTS
    spoken = re.sub(r"[\U00010000-\U0010ffff]", "", spoken).strip()
    beat["spoken_text"] = spoken
    hl = str(beat.get("highlight_word") or "").strip()
    if hl and hl.lower() in spoken.lower():
        return
    words = [w.strip(".,!?;:\"'()[]") for w in spoken.split()]
    candidates = [w for w in words if len(w) >= 4 and w.lower() not in _STOP and w.lower() not in {"aaj", "mein", "karo", "hota", "hain", "kaise", "dekho", "simple", "ekdam", "jaise", "wala", "liye", "nahi", "kuch", "sirf", "poora", "agar", "toh", "aur", "par", "se", "ke", "ki", "ka", "ko"}]
    if candidates:
        # Prefer uppercase acronyms or longest technical term
        candidates.sort(key=lambda w: (not w.isupper(), -len(w)))
        beat["highlight_word"] = candidates[0]


def hydrate_beat_data(beat: dict[str, Any], topic: str, title: str = "") -> dict[str, Any]:
    """Guarantee EVERY beat's `data` dict has clean, topic-derived keys matching its assigned engine schema."""
    eng = str(beat.get("engine") or "")
    d = dict(beat.get("data")) if isinstance(beat.get("data"), dict) else {}
    short_title = (title or topic or "Tech Concept")[:34].strip()
    spoken = str(beat.get("spoken_text") or "")
    label = str(beat.get("label") or short_title)
    goal = str(beat.get("visual_goal") or "")

    # Extract clean A vs B parts if topic is a comparison
    m_vs = re.split(r"\b(?:vs\.?|versus)\b", re.sub(r"^(?:explain|what is|how does)\s+", "", topic or "", flags=re.I), maxsplit=1, flags=re.I)
    a_name = m_vs[0].strip()[:20] if len(m_vs) == 2 and m_vs[0].strip() else "Approach A"
    b_name = m_vs[1].split("—")[0].split("-")[0].strip()[:20] if len(m_vs) == 2 and m_vs[1].strip() else "Approach B"

    d.setdefault("title", label or short_title)
    if goal:
        d.setdefault("subtitle", goal[:90])

    if eng == "viral_hook":
        d.setdefault("kicker", "2026 DEEP DIVE")
        d.setdefault("headline", short_title)
        d.setdefault("cta", "Watch 30s → Clear Picture")
        if "left_brand" not in d:
            d.setdefault("hero", label.replace("01.", "").strip()[:18] or "KEY FIX")
    elif eng == "comparison_matrix":
        d.setdefault("cols", ["Factor", a_name, b_name])
        if not isinstance(d.get("rows"), list) or not d["rows"]:
            d["rows"] = [
                ["Core Goal", f"{a_name} strength", f"{b_name} strength"],
                ["Speed", "Fast setup", "Scales further"],
                ["Best For", "Focused workloads", "High-volume systems"],
            ]
    elif eng == "checklist_rules":
        if not isinstance(d.get("rules"), list) or not d["rules"]:
            d["rules"] = [
                f"Understand core tradeoff of {short_title}",
                "Measure real latency & cost first",
                "Add guardrails & monitoring early",
                "Document the decision clearly",
            ]
    elif eng == "diff_compare":
        d.setdefault("old_lines", [f"- Before: manual / unoptimized {a_name}"])
        d.setdefault("new_lines", [f"+ After: clean {b_name if len(m_vs) == 2 else short_title}"])
    elif eng == "metric_duel":
        d.setdefault("tag", short_title[:22].upper())
        d.setdefault("headline", f"{a_name} vs {b_name}" if len(m_vs) == 2 else short_title)
        d.setdefault("left_label", a_name)
        d.setdefault("left_val", "High")
        d.setdefault("left_sub", "baseline")
        d.setdefault("left_pct", 82)
        d.setdefault("right_label", b_name)
        d.setdefault("right_val", "Optimal")
        d.setdefault("right_sub", "improved")
        d.setdefault("right_pct", 34)
    elif eng == "cta_outro":
        d.setdefault("headline", short_title)
        d.setdefault("sub", "Save & follow for daily Tech & DE reels")
    elif eng == "tips_traps_cards_sim":
        if not isinstance(d.get("cards"), list) or not d["cards"]:
            d["cards"] = [
                {"kind": "trap", "tag": "COMMON MISTAKE", "title": f"Skipping {short_title} basics", "sub": "Check edge cases before shipping"},
                {"kind": "tip", "tag": "PRO TIP", "title": "Start simple & measure", "sub": "Benchmark on realistic data volume"},
                {"kind": "twist", "tag": "INTERVIEW TWIST", "title": "Explain the tradeoff", "sub": "State when you'd pick the alternative"},
            ]
    elif eng == "arrow_pipeline_trace_sim":
        d.setdefault("tag", "STEP TRACE")
        d.setdefault("packet", short_title[:20])
        if not isinstance(d.get("stations"), list) or not d["stations"]:
            d["stations"] = [
                {"title": "1. Input", "val": a_name, "badge": "START"},
                {"title": "2. Process", "val": short_title[:20], "badge": "CORE"},
                {"title": "3. Output", "val": b_name if len(m_vs) == 2 else "Verified", "badge": "DONE"},
            ]
    elif eng == "data_table":
        d.setdefault("headers", ["Item", "Role", "Status"])
        if not isinstance(d.get("rows"), list) or not d["rows"]:
            d["rows"] = [
                {"cells": [a_name, "Baseline", "warn"], "state": "ok"},
                {"cells": [b_name if len(m_vs) == 2 else short_title[:16], "Target", "ok"], "state": "good"},
            ]
    elif eng in ("code_sql", "code_python"):
        is_sql = (eng == "code_sql")
        d.setdefault("file", "query.sql" if is_sql else "main.py")
        if not isinstance(d.get("lines"), list) or not d["lines"]:
            d["lines"] = (
                [f"-- {short_title}", "SELECT * FROM source_table", "WHERE is_valid = TRUE;"]
                if is_sql
                else [f"# {short_title}", "def run(items):", "    return [x for x in items if x]"]
            )
        d.setdefault("active_line", min(1, len(d["lines"]) - 1))
    elif eng == "kinetic_cut_hook_sim":
        d.setdefault("line1", "STOP DOING")
        d.setdefault("strike", f"OLD {a_name.upper()}" if len(m_vs) == 2 else "BLIND GUESSES")
        d.setdefault("highlight", short_title[:20].upper())
        d.setdefault("footer", "Here's how it works →")
    elif eng == "split_race_sim":
        d.setdefault("left_title", a_name.upper())
        d.setdefault("left_time", "Slow")
        d.setdefault("left_sub", "Baseline path")
        d.setdefault("right_title", b_name.upper())
        d.setdefault("right_time", "Fast")
        d.setdefault("right_sub", "Optimized path")
        d.setdefault("footer", f"{short_title} comparison")
    elif eng == "whiteboard_sketch_sim":
        d.setdefault("title_lead", "How")
        d.setdefault("title_mark", short_title[:22])
        d.setdefault("title_tail", "Works")
        d.setdefault("top_box", a_name)
        d.setdefault("mid_title", short_title[:26])
        d.setdefault("slots", ["1", "2", "3", "4"])
        d.setdefault("bot_title", b_name if len(m_vs) == 2 else "Result")
        d.setdefault("bot_sub", spoken[:48] or "Clean output")
    elif eng == "venn_overlap":
        d.setdefault("left", a_name)
        d.setdefault("right", b_name)
        d.setdefault("center", "Shared")
    elif eng == "tradeoff_slider":
        d.setdefault("left_label", a_name)
        d.setdefault("right_label", b_name)
        d.setdefault("headline", short_title)

    return d


def score_blueprint_qa(project: dict[str, Any]) -> dict[str, Any]:
    """Compute objective Blueprint Intelligence QA score (0-100) for any generated reel."""
    beats = project.get("beats") or []
    n = max(1, len(beats))
    topic = str(project.get("topic") or "")
    flags = _detect_topic_flags(topic)

    engs = [str(b.get("engine") or "") for b in beats]
    unique_ratio = len(set(engs)) / n
    schema_ready = sum(1 for b in beats if isinstance(b.get("data"), dict) and len(b["data"]) >= 2) / n
    disq_violations = sum(1 for b in beats if is_engine_disqualified(str(b.get("engine") or ""), flags, topic=topic))
    real_count = sum(1 for e in engs if ENGINE_CATALOG.get(e, {}).get("tier") in ("sim", "diag"))
    real_ratio = real_count / n
    hl_ok = sum(
        1 for b in beats
        if b.get("highlight_word") and str(b["highlight_word"]).lower() in str(b.get("spoken_text") or "").lower()
    ) / n
    devanagari = any(any("\u0900" <= ch <= "\u097F" for ch in str(b.get("spoken_text") or "")) for b in beats)
    role_arc = " → ".join(str(b.get("role") or "beat").upper() for b in beats)

    raw_score = (
        unique_ratio * 30
        + schema_ready * 25
        + real_ratio * 20
        + hl_ok * 15
        + (10 if disq_violations == 0 and not devanagari else 0)
    )
    return {
        "score": int(round(min(100, raw_score))),
        "unique_engines": f"{len(set(engs))}/{len(beats)}",
        "schema_ready": f"{int(round(schema_ready * len(beats)))}/{len(beats)}",
        "real_engines": f"{real_count}/{len(beats)}",
        "highlight_sync": f"{int(round(hl_ok * len(beats)))}/{len(beats)}",
        "disq_violations": disq_violations,
        "devanagari_leak": devanagari,
        "role_arc": role_arc,
    }
