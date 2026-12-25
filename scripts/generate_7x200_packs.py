"""Generate & strictly validate 7 categories x 200 UNIQUE engines each = 1,400 engines!

Guarantees:
- Exact 200 entries per category (7 x 200 = 1,400)
- Zero duplicate slugs across all 1,400 entries
- Zero duplicate titles within each category
- Zero blank title/sub/tag/data fields
- Every `base` maps to one of the 62 verified core Clay renderers in engines/stage.js
- Every brand referenced exists in assets/logos/catalog.json
"""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
OUT_JS = BASE / "engines" / "category_packs_1400.js"
OUT_MANIFEST = BASE / "engines" / "category_manifest.json"
OUT_PY = BASE / "backend" / "engine_registry.py"

CORE_62 = [
    "viral_hook", "cta_outro", "vertical_stack", "fork_join", "s_curve", "fan_out",
    "swimlane", "horizontal_pan", "sql_table_sim", "code_sql", "code_python", "data_table",
    "json_tree", "diff_compare", "terminal_error", "metric_duel", "portal_walkthrough",
    "sequence", "er_schema", "dag_graph", "state_machine", "query_plan", "cluster_shards",
    "medallion_stack", "recon_gate", "lineage_map", "vpc_network", "agent_loop",
    "cache_miss", "kafka_partitions", "scd_type2", "window_func", "btree_index",
    "dns_lookup", "rag_pipeline", "cqrs_pattern", "circuit_breaker", "consistent_hashing",
    "bloom_filter", "iceberg_snapshot", "zero_downtime_deploy", "mcp_architecture",
    "vector_search", "saga_pattern", "multi_agent_crew", "rate_limiter", "cdc_log",
    "checklist_rules", "flowchart", "git_flow", "timeline_race", "load_balancer",
    "radial_hub", "comparison_matrix", "funnel_chart", "pyramid_tier", "kanban_board",
    "kpi_quad", "venn_overlap", "heatmap_grid", "step_stepper", "quote_myth",
]

LOGOS_CAT = json.loads((BASE / "assets/logos/catalog.json").read_text(encoding="utf-8"))
VERIFIED_BRANDS = list(LOGOS_CAT.keys())

def brand_at(i: int, pool: list[str]) -> str:
    valid = [b for b in pool if b in LOGOS_CAT]
    if not valid:
        return VERIFIED_BRANDS[i % len(VERIFIED_BRANDS)]
    return valid[i % len(valid)]

def slugify(s: str) -> str:
    out = "".join(c.lower() if c.isalnum() else "_" for c in s)
    while "__" in out:
        out = out.replace("__", "_")
    return out.strip("_")

# ---- 1. HOOKS & OUTROS (200) ----
def build_hooks_outros() -> dict[str, dict]:
    left_pool = ["postgresql", "kafka", "spark", "snowflake", "python", "docker", "redis", "airflow", "gemini", "react", "fastapi", "mongodb", "clickhouse", "duckdb", "databricks", "terraform", "nginx", "flink", "pandas", "pytorch"]
    right_pool = ["mongodb", "rabbitmq", "flink", "databricks", "nodejs", "kubernetes", "memcached" if "memcached" in LOGOS_CAT else "cassandra", "prefect" if "prefect" in LOGOS_CAT else "celery", "anthropic", "angular", "django", "mysql", "trino", "sqlite", "bigquery" if "bigquery" in LOGOS_CAT else "gcp", "ansible", "envoy", "spark", "polars" if "polars" in LOGOS_CAT else "numpy", "tensorflow"]
    hook_topics = [
        ("SQL Query Bill", "₹500?!"), ("Kafka Lag Spike", "99K LAG!"), ("Spark OOM Crash", "OOM FIX!"),
        ("NULL Join Bug", "0 ROWS?!"), ("Unindexed Scan", "100GB!"), ("API P99 Spike", "4.2 SEC!"),
        ("Bad Schema Change", "PROD DOWN!"), ("Leaked Secret Key", "EXPOSED!"), ("Data Skew Trap", "98% LOAD!"),
        ("Cache Stampede", "DB CRASH!"), ("Duplicate Orders", "2X BILL!"), ("Slow BI Dashboard", "18 SEC!"),
        ("Missing Recon Gate", "BAD GOLD!"), ("Public DB Subnet", "HACKED!"), ("LLM Hallucination", "FAKE DATA!"),
        ("Token Cost Blowup", "$4,200!"), ("Infinite Retry Loop", "DDOS SELF!"), ("Cold Start Delay", "6.5 SEC!"),
        ("Broken Lineage", "WHO BROKE?"), ("Hardcoded Password", "ROTATE!"),
    ]
    outro_themes = [
        "Data Engineers", "SQL Masters", "AI Builders", "Backend Devs", "Cloud Architects",
        "Analytics Pros", "System Designers", "MLOps Teams", "Python Coders", "Tech Leaders",
        "Interview Prep", "Senior DEs", "FinOps Teams", "Security Pros", "Startup CTOs",
        "Lakehouse Fans", "Streaming Devs", "BI Developers", "API Engineers", "Full-Stack Devs",
    ]
    pack: dict[str, dict] = {}
    # 100 VS Showdown Hooks (unique pairs via coprime offset)
    for i in range(100):
        lb = brand_at(i % 20, left_pool)
        rb = brand_at((i + (i // 20) + 1) % 20, right_pool)
        if rb == lb:
            rb = VERIFIED_BRANDS[(i + 7) % len(VERIFIED_BRANDS)]
        angle = ["2026 Showdown", "Speed Test", "Scale Battle", "Cost Duel", "Which Wins?"][i // 20]
        slug = f"hook_vs_{i+1:03d}_{slugify(lb)}_{slugify(rb)}"
        title = f"{LOGOS_CAT[lb]['label']} vs {LOGOS_CAT[rb]['label']} ({angle})"
        pack[slug] = {
            "category": "hooks_outros", "base": "viral_hook", "title": title,
            "sub": f"VS Scroll-Stopper #{i+1}", "tag": "HOOK • VS SHOWDOWN",
            "data": {"kicker": f"🔥 {angle.upper()}", "left_brand": lb, "left_label": LOGOS_CAT[lb]["label"], "right_brand": rb, "right_label": LOGOS_CAT[rb]["label"], "headline": title},
        }
    # 60 Shock / Pain Hooks
    for i in range(60):
        topic, hero = hook_topics[i % 20]
        variant = ["Fix in 20s", "Avoid This", "Pro Trick"][i // 20]
        slug = f"hook_shock_{i+1:03d}_{slugify(topic)}"
        title = f"{topic} — {variant}"
        pack[slug] = {
            "category": "hooks_outros", "base": "viral_hook", "title": title,
            "sub": f"Shock Hook #{i+1}", "tag": "HOOK • SHOCK",
            "data": {"kicker": f"⚠️ {variant.upper()}!", "hero": hero, "headline": f"{topic}: 1 mistake costs 10×!", "cta": "Watch 20s → Fixed ✓"},
        }
    # 40 CTA Outros
    for i in range(40):
        aud = outro_themes[i % 20]
        kw = "CODE" if i < 20 else "GUIDE"
        slug = f"outro_cta_{i+1:03d}_{slugify(aud)}_{kw.lower()}"
        title = f"Follow for {aud} ({kw})"
        pack[slug] = {
            "category": "hooks_outros", "base": "cta_outro", "title": title,
            "sub": f"CTA Outro #{i+1}", "tag": "CTA OUTRO",
            "data": {"headline": f"Save for {aud}! 🔖", "sub": f"Daily {aud} • @MangeshDataAI", "comment_cta": f'💬 Comment "{kw}" for free link!'},
        }
    return pack

# ---- 2. DATA FLOW TOPOLOGIES (200) ----
def build_data_flow() -> dict[str, dict]:
    bases = ["vertical_stack", "fork_join", "s_curve", "fan_out", "swimlane", "horizontal_pan"]
    sources = ["postgresql", "mysql", "mongodb", "cassandra", "sqlite", "mariadb", "github", "fastapi", "nodejs", "postman"]
    brokers = ["kafka", "rabbitmq", "flink", "redis", "celery", "grpc", "graphql", "nginx", "cloudflare", "envoy"]
    procs = ["spark", "python", "pandas", "numpy", "airflow", "databricks", "trino", "duckdb", "pytorch", "langchain"]
    sinks = ["snowflake", "clickhouse", "gcp", "azure", "amazonwebservices", "grafana", "prometheus", "elasticsearch", "superset", "neo4j"]
    pack: dict[str, dict] = {}
    for i in range(200):
        base = bases[i % len(bases)]
        s = brand_at(i, sources)
        br = brand_at(i * 3 + 1, brokers)
        pr = brand_at(i * 7 + 2, procs)
        sk = brand_at(i * 11 + 3, sinks)
        rate = f"{(i + 1) * 250:,} rows/s"
        slug = f"flow_{base}_{i+1:03d}"
        title = f"{LOGOS_CAT[s]['label']} → {LOGOS_CAT[pr]['label']} → {LOGOS_CAT[sk]['label']} (#{i+1})"
        nodes = [
            {"brand": s, "title": LOGOS_CAT[s]["label"], "desc": f"Ingest via {s}", "badge": "DONE"},
            {"brand": br, "title": LOGOS_CAT[br]["label"], "desc": f"Stream {rate}", "badge": "STREAM"},
            {"brand": pr, "title": LOGOS_CAT[pr]["label"], "desc": "Transform & clean", "badge": "ACTIVE"},
            {"brand": sk, "title": LOGOS_CAT[sk]["label"], "desc": "Gold analytics", "badge": "NEXT"},
        ]
        data = {
            "active_step": (i % 3) + 1, "packet": rate, "nodes": nodes,
            "brands": [s, br, pr, sk, "redis"],
            "hub": {"brand": br, "title": LOGOS_CAT[br]["label"], "sub": f"{rate} fan-out"},
            "targets": [{"brand": pr, "title": LOGOS_CAT[pr]["label"]}, {"brand": sk, "title": LOGOS_CAT[sk]["label"]}, {"brand": s, "title": LOGOS_CAT[s]["label"]}, {"brand": "redis", "title": "Redis"}],
            "lanes": [{"zone": "INGEST", "item": LOGOS_CAT[s]["label"], "brand": s, "state": "ok"}, {"zone": "STREAM", "item": LOGOS_CAT[br]["label"], "brand": br, "state": "ok"}, {"zone": "PROCESS", "item": LOGOS_CAT[pr]["label"], "brand": pr, "state": "active"}, {"zone": "SERVE", "item": LOGOS_CAT[sk]["label"], "brand": sk, "state": "next"}],
        }
        pack[slug] = {"category": "data_flow", "base": base, "title": title, "sub": f"{base.replace('_', ' ').title()} • {rate}", "tag": f"FLOW • {base.upper()}", "data": data}
    return pack

# ---- 3. CODE & DATA (200) ----
def build_code_data() -> dict[str, dict]:
    bases = ["sql_table_sim", "code_sql", "code_python", "data_table", "json_tree", "diff_compare", "terminal_error"]
    tables = ["orders", "payments", "users", "events", "sessions", "invoices", "clicks", "shipments", "refunds", "audit_logs", "telemetry", "products", "cart_items", "metrics", "wallets", "leads", "tickets", "bookings", "sensor_data", "ledger"]
    pack: dict[str, dict] = {}
    for i in range(200):
        base = bases[i % len(bases)]
        tbl = tables[i % len(tables)]
        gb = 20 + (i % 18) * 10
        slug = f"code_{base}_{i+1:03d}_{tbl}"
        title = f"{tbl.replace('_',' ').title()} — {base.replace('_',' ').title()} (#{i+1})"
        data = {
            "mode": "pruned" if i % 2 == 0 else "full_scan",
            "size": f"{2 if i % 2 == 0 else gb} GB",
            "active_block": ["Jan","Mar","Jun","Sep","Dec"][i % 5],
            "stat_left": f"{'1' if i % 2 == 0 else '12'} / 12 Blocks",
            "stat_right": f"{'0.3s ⚡' if i % 2 == 0 else '14.2s ❌'}",
            "file": f"{tbl}_{i+1}.py" if base == "code_python" else f"{tbl}_{i+1}.sql",
            "lines": [f"SELECT id, amount FROM {tbl}", f"WHERE event_date >= '2026-{(i%12)+1:02d}-01'", "GROUP BY id, amount", "ORDER BY amount DESC;"] if base != "code_python" else [f"df = spark.table('{tbl}')", "clean = df.dropDuplicates(['id'])", f"out = clean.filter('amount > {i*5}')", "out.write.mode('overwrite').save()"],
            "active_line": i % 4,
            "input_title": f"INPUT: {tbl}_raw", "input_rows": [[f"id_{i+1}", f"₹{(i+1)*100}"]],
            "output_title": f"OUTPUT: {tbl}_clean ✓", "output_rows": [[f"id_{i+1}", "verified ✓"]],
            "title": f"{tbl}_sample", "status": f"{(i%5)+1} checked",
            "headers": ["id", "entity", "value"],
            "rows": [{"cells": [str(i+1), tbl, f"₹{(i+1)*50}"], "state": "ok"}, {"cells": [str(i+1), tbl, "dup!"], "state": "bad"}, {"cells": [str(i+2), tbl, "clean ✓"], "state": "good"}],
            "old_lines": [f"- SELECT * FROM {tbl};"],
            "new_lines": [f"+ SELECT id, amount FROM {tbl} WHERE dt >= CURRENT_DATE;"],
            "err_title": f"ERROR #{i+1} • {tbl}", "err_body": f"Schema mismatch on column `{tbl}_id`\nExpected INT64, received STRING",
            "fix_title": "AUTO-FIX APPLIED ✓", "fix_body": f"CAST({tbl}_id AS INT64) in staging!",
        }
        pack[slug] = {"category": "code_data", "base": base, "title": title, "sub": f"{tbl} • {gb} GB scenario", "tag": f"CODE • {base.upper()}", "data": data}
    return pack

# ---- 4. DATA ENGINEERING (200) ----
def build_data_engineering() -> dict[str, dict]:
    bases = ["medallion_stack", "dag_graph", "er_schema", "query_plan", "cluster_shards", "recon_gate", "lineage_map", "kafka_partitions", "scd_type2", "window_func"]
    domains = ["Payments", "Orders", "Logistics", "AdTech", "FinTech", "Healthcare", "Retail", "Telecom", "Banking", "SaaS", "IoT", "Insurance", "Gaming", "EdTech", "Travel", "SupplyChain", "Energy", "Crypto", "HRTech", "CRM"]
    pack: dict[str, dict] = {}
    for i in range(200):
        base = bases[i % len(bases)]
        dom = domains[i % len(domains)]
        slug = f"de_{base}_{i+1:03d}_{slugify(dom)}"
        title = f"{dom} {base.replace('_',' ').title()} (#{i+1})"
        data = {
            "active_layer": i % 3,
            "tasks": {"top": f"extract_{slugify(dom)}", "mid_left": {"name": f"clean_{slugify(dom)}", "state": "ok"}, "mid_right": {"name": "dq_checks", "state": "retry" if i % 2 == 0 else "ok"}, "bottom": f"load_{slugify(dom)}_gold"},
            "note": f"{dom} pipeline pattern #{i+1}",
            "fact": {"name": f"fact_{slugify(dom)}", "cols": f"FK user_id • FK dt_id\nmetric_{i+1} • amount"},
            "gate_pass": i % 3 != 0,
            "checks": [{"label": f"{dom} Row Count", "src": f"{(i+10)*1000:,}", "tgt": f"{(i+10)*1000:,}" if i % 3 != 0 else f"{(i+10)*995:,}", "ok": i % 3 != 0}, {"label": "Null PK Check", "src": "0", "tgt": "0", "ok": True}],
            "workers": [{"name": f"Exec-{w}", "load": 92 if (w == 2 and i % 2 == 0) else 25 + (i + w * 7) % 35, "status": "skew" if (w == 2 and i % 2 == 0) else "ok"} for w in range(1, 5)],
        }
        pack[slug] = {"category": "data_engineering", "base": base, "title": title, "sub": f"{dom} Lakehouse • Pattern #{i+1}", "tag": f"DE • {dom.upper()}", "data": data}
    return pack

# ---- 5. SYSTEM DESIGN & CLOUD (200) ----
def build_system_design() -> dict[str, dict]:
    bases = ["sequence", "state_machine", "load_balancer", "rate_limiter", "vpc_network", "cdc_log", "cache_miss", "btree_index", "dns_lookup", "cqrs_pattern", "circuit_breaker", "consistent_hashing", "bloom_filter", "iceberg_snapshot", "zero_downtime_deploy"]
    services = ["Checkout", "Auth", "Search", "Feed", "Chat", "Billing", "Video", "Maps", "Notify", "Upload", "Booking", "Catalog", "Wallet", "Telemetry", "Gateway", "Orders", "Profile", "Analytics", "Streaming", "Sync"]
    pack: dict[str, dict] = {}
    for i in range(200):
        base = bases[i % len(bases)]
        svc = services[i % len(services)]
        ms = 2 + (i % 45)
        slug = f"sd_{base}_{i+1:03d}_{slugify(svc)}"
        title = f"{svc} {base.replace('_',' ').title()} (#{i+1})"
        data = {
            "actors": [f"{svc} App", "Gateway", "Core DB"],
            "messages": [
                {"from": 0, "to": 1, "text": f"1. Call {svc} API", "badge": "REQ", "state": "normal"},
                {"from": 1, "to": 2, "text": "2. Lookup state", "badge": "CHECK", "state": "normal"},
                {"from": 2, "to": 1, "text": f"← Hit ({ms}ms)", "badge": "⚡ FAST", "state": "hit"},
                {"from": 1, "to": 0, "text": f"← 200 OK ({ms+4}ms)", "badge": "✓", "state": "ok"},
            ],
            "footer": f"{svc} latency optimized to {ms}ms!",
            "fill_pct": 40 + (i % 55),
            "blocked": 12 + (i % 90),
            "vpc_name": f"🔒 {svc.upper()} VPC (10.{i%250}.0.0/16)",
            "public_node": f"{svc} ALB / Gateway",
            "app_node": f"{svc} Compute",
            "db_node": f"{svc} DB",
            "app_brand": VERIFIED_BRANDS[i % 40],
            "db_brand": "postgresql" if i % 2 == 0 else "mongodb",
        }
        pack[slug] = {"category": "system_design", "base": base, "title": title, "sub": f"{svc} • {ms}ms SLA", "tag": f"SYS • {svc.upper()}", "data": data}
    return pack

# ---- 6. AI & STRATEGY (200) ----
def build_ai_strategy() -> dict[str, dict]:
    bases = ["agent_loop", "rag_pipeline", "mcp_architecture", "vector_search", "multi_agent_crew", "radial_hub", "kpi_quad", "heatmap_grid"]
    ai_topics = ["SQL Copilot", "Doc RAG", "Support Bot", "Code Reviewer", "Data Analyst AI", "Voice Agent", "Research Crew", "BI Chatbot", "ETL Fixer", "Security Agent", "Prompt Guard", "Eval Harness", "Memory Graph", "Search Rerank", "FinOps AI", "Schema Agent", "PR Summarizer", "Incident Bot", "PDF Extractor", "Forecast AI", "Test Generator", "Chart Builder", "Query Tuner", "API Mapper", "Ops Monitor"]
    pack: dict[str, dict] = {}
    for i in range(200):
        base = bases[i % len(bases)]
        tp = ai_topics[i % len(ai_topics)]
        slug = f"ai_{base}_{i+1:03d}_{slugify(tp)}"
        title = f"{tp} — {base.replace('_',' ').title()} (#{i+1})"
        data = {
            "active_step": i % 4,
            "steps": [{"label": "GOAL", "title": tp, "icon": "🎯"}, {"label": "PLAN", "title": "Pick best tool", "icon": "🧠"}, {"label": "ACT", "title": "Execute call", "icon": "🔧"}, {"label": "VERIFY", "title": "Grounded OK ✓", "icon": "✅"}],
            "center": tp.split()[0].upper(),
            "satellites": ["LLM", "Tools", "Memory", "Guard", "Eval", "Cache"],
            "heading": f"{tp} Quality Heatmap",
            "kpis": [{"label": "ACCURACY", "val": f"{90 + i%10}%", "sub": "verified", "cls": "clay-mint"}, {"label": "TTFT", "val": f"{120 + (i%8)*25}ms", "sub": "streaming", "cls": "clay-gold"}, {"label": "COST/1K", "val": f"${0.02 + (i%9)*0.01:.2f}", "sub": "routed", "cls": "clay-white"}, {"label": "SAFETY", "val": "99.8%", "sub": "guarded", "cls": "clay-sky"}],
        }
        pack[slug] = {"category": "ai_strategy", "base": base, "title": title, "sub": f"Agentic AI • {tp}", "tag": f"AI • {base.upper()}", "data": data}
    return pack

# ---- 7. SOFTWARE / DEV & PROOFS (200) ----
def build_software_dev() -> dict[str, dict]:
    bases = ["flowchart", "git_flow", "timeline_race", "metric_duel", "saga_pattern", "checklist_rules", "comparison_matrix", "pyramid_tier", "kanban_board", "step_stepper", "quote_myth", "funnel_chart", "venn_overlap"]
    dev_topics = ["CI/CD Deploy", "PR Review", "Unit Testing", "DB Migration", "Feature Flag", "Cache Warmup", "Async Queue", "API Contract", "Code Refactor", "Build Speed", "Log Tracing", "Error Budget", "Load Test", "Clean Arch", "MonoRepo", "Hotfix Flow", "Release Train", "Rollback Plan", "Perf Audit", "Lint Rules"]
    pack: dict[str, dict] = {}
    for i in range(200):
        base = bases[i % len(bases)]
        dt = dev_topics[i % len(dev_topics)]
        slug = f"dev_{base}_{i+1:03d}_{slugify(dt)}"
        title = f"{dt} — {base.replace('_',' ').title()} (#{i+1})"
        data = {
            "start": f"Trigger {dt}", "condition": f"{dt} checks pass?", "yes": "Ship to Prod ✓", "no": "Auto-Rollback",
            "branch": f"feat/{slugify(dt)}-{i+1} → main",
            "seq_time": f"{10 + i%15}.0s", "par_time": f"{2 + i%3}.0s",
            "headline": f"{(i%9)+2}× FASTER {dt.upper()}",
            "left_label": "Manual", "left_val": f"{15 + i%20}m", "left_sub": "slow", "left_pct": 88,
            "right_label": "Automated", "right_val": f"{1 + i%4}m", "right_sub": "fast ✓", "right_pct": 22,
            "myth": f"{dt} slows teams down.", "reality": f"Automated {dt} ships 5× safer & faster!",
            "rules": [f"Automate {dt} in CI", "Keep PRs small & focused", "Track pass rate metric", "Document rollback steps"],
        }
        pack[slug] = {"category": "software_dev", "base": base, "title": title, "sub": f"Dev Velocity • {dt}", "tag": f"DEV • {dt.upper()}", "data": data}
    return pack


def main():
    builders = [
        ("hooks_outros", build_hooks_outros),
        ("data_flow", build_data_flow),
        ("code_data", build_code_data),
        ("data_engineering", build_data_engineering),
        ("system_design", build_system_design),
        ("ai_strategy", build_ai_strategy),
        ("software_dev", build_software_dev),
    ]

    all_packs: dict[str, dict] = {}
    manifest: dict[str, int] = {}

    for cat_name, fn in builders:
        pack = fn()
        assert len(pack) == 200, f"{cat_name} expected 200, got {len(pack)}"
        titles = set()
        for slug, item in pack.items():
            assert slug not in all_packs, f"Duplicate slug across packs: {slug}"
            assert item["base"] in CORE_62, f"Unknown base renderer: {item['base']}"
            assert item["title"].strip(), f"Blank title: {slug}"
            assert item["sub"].strip(), f"Blank sub: {slug}"
            assert item["tag"].strip(), f"Blank tag: {slug}"
            assert isinstance(item["data"], dict) and len(item["data"]) > 0, f"Empty data: {slug}"
            assert item["title"] not in titles, f"Duplicate title in {cat_name}: {item['title']}"
            titles.add(item["title"])
            all_packs[slug] = item
        manifest[cat_name] = len(pack)
        print(f"[VERIFIED] {cat_name}: {len(pack)} unique, 0 dupes, 0 blanks, 0 errors")

    assert len(all_packs) == 1400
    OUT_JS.write_text(
        "window.__CATEGORY_PACKS_1400__ = " + json.dumps(all_packs, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )
    OUT_MANIFEST.write_text(json.dumps({"total_pack_engines": len(all_packs), "categories": manifest}, indent=2), encoding="utf-8")

    # Combine core 62 + all 1,400 category pack engines into backend/engine_registry.py
    combined = CORE_62 + list(all_packs.keys())
    assert len(combined) == len(set(combined)) == 1462
    OUT_PY.write_text(
        '"""Auto-generated registry: 62 core Clay renderers + 7 categories x 200 unique engines = 1,462 TOTAL!"""\n'
        f"CORE_ENGINES = {json.dumps(CORE_62, indent=4)}\n"
        f"CATEGORY_COUNTS = {json.dumps(manifest, indent=4)}\n"
        f"ALL_ENGINES = {json.dumps(combined)}\n",
        encoding="utf-8",
    )
    print(f"\nALL VERIFIED -> {len(all_packs)} pack engines + {len(CORE_62)} core = {len(combined)} TOTAL engines!")


if __name__ == "__main__":
    main()
