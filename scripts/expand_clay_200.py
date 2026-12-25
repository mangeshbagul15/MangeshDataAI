"""Generate 200 distinct, high-tech Clay sprite catalog entries across 10 modern domains."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets" / "clay" / "catalog.json"

DOMAINS = {
    "ai_agents": ("🤖", [
        ("llm_core", "LLM Core", "🧠"), ("agent_planner", "Agent Planner", "🧭"),
        ("tool_router", "Tool Router", "🔀"), ("mcp_bridge", "MCP Bridge", "🔌"),
        ("rag_retriever", "RAG Retriever", "📚"), ("embedding_vec", "Embedding Vector", "🧬"),
        ("prompt_guard", "Prompt Guard", "🛡️"), ("token_meter", "Token Meter", "🧮"),
        ("context_win", "Context Window", "🪟"), ("lora_adapter", "LoRA Adapter", "🎛️"),
        ("eval_judge", "Eval Judge", "⚖️"), ("memory_graph", "Memory Graph", "🕸️"),
        ("voice_synth", "Voice Synth", "🎙️"), ("vision_ocr", "Vision OCR", "👁️"),
        ("code_sandbox", "Code Sandbox", "🧪"), ("hallucination_flag", "Hallucination Flag", "🚩"),
        ("reranker", "Reranker", "📈"), ("semantic_cache", "Semantic Cache", "⚡"),
        ("multimodal_hub", "Multimodal Hub", "🎞️"), ("fine_tune_gpu", "Fine-Tune GPU", "🚀"),
    ]),
    "data_eng": ("🗄️", [
        ("cdc_wal", "CDC WAL Log", "📜"), ("lakehouse_table", "Lakehouse Table", "🧊"),
        ("medallion_bronze", "Bronze Slab", "🥉"), ("medallion_silver", "Silver Slab", "🥈"),
        ("medallion_gold", "Gold Slab", "🥇"), ("parquet_block", "Parquet Block", "📦"),
        ("arrow_stream", "Arrow Zero-Copy", "🏹"), ("partition_grid", "Partition Grid", "▦"),
        ("compaction_press", "Compaction Press", "🗜️"), ("schema_registry", "Schema Registry", "📋"),
        ("data_contract", "Data Contract", "🤝"), ("lineage_node", "Lineage Node", "🔗"),
        ("recon_gate", "Recon Gate", "🚧"), ("dq_checksum", "DQ Checksum", "✅"),
        ("scd_history", "SCD Type 2", "🕰️"), ("backfill_replay", "Backfill Replay", "⏪"),
        ("watermark_wave", "Watermark Wave", "🌊"), ("shuffle_bolt", "Shuffle Stage", "🔁"),
        ("skew_alert", "Data Skew", "🔥"), ("semantic_cube", "Semantic Cube", "🧊"),
    ]),
    "distributed": ("🌐", [
        ("hash_ring", "Hash Ring", "⭕"), ("raft_leader", "Raft Leader", "👑"),
        ("quorum_vote", "Quorum Vote", "🗳️"), ("gossip_node", "Gossip Mesh", "💬"),
        ("circuit_open", "Circuit Breaker", "🔌"), ("bulkhead_wall", "Bulkhead Wall", "🧱"),
        ("outbox_relay", "Outbox Relay", "📤"), ("inbox_dedup", "Inbox Dedup", "📥"),
        ("dlq_bin", "Dead Letter Queue", "🪦"), ("event_bus", "Event Bus", "🚌"),
        ("backpressure", "Backpressure Valve", "🎛️"), ("saga_undo", "Saga Rollback", "↩️"),
        ("bloom_bits", "Bloom Filter", "🔬"), ("lsm_compactor", "LSM Tree", "🌲"),
        ("wal_journal", "WAL Journal", "📓"), ("mvcc_snap", "MVCC Snapshot", "📸"),
        ("shard_split", "Shard Split", "🪓"), ("replica_sync", "Replica Lag", "🔄"),
        ("dist_lock", "Distributed Lock", "🔒"), ("crdt_merge", "CRDT Merge", "🧬"),
    ]),
    "cloud_infra": ("☁️", [
        ("vpc_boundary", "VPC Boundary", "🛡️"), ("public_subnet", "Public Subnet", "🌍"),
        ("private_subnet", "Private Subnet", "🔐"), ("nat_gateway", "NAT Gateway", "🚪"),
        ("private_link", "Private Link", "🔗"), ("edge_cdn", "Edge CDN", "⚡"),
        ("k8s_pod", "K8s Pod", "🐳"), ("hpa_scaler", "HPA Autoscaler", "📊"),
        ("helm_pack", "Helm Chart", "⛵"), ("tf_state", "Terraform State", "🏗️"),
        ("serverless_fn", "Serverless Fn", "λ"), ("cold_start", "Cold Start", "❄️"),
        ("warm_pool", "Warm Pool", "♨️"), ("blob_bucket", "Object Bucket", "🪣"),
        ("spot_node", "Spot Instance", "💸"), ("multi_region", "Multi-Region", "🗺️"),
        ("dr_failover", "DR Failover", "🛟"), ("finops_cap", "FinOps Budget", "💰"),
        ("gpu_cluster", "GPU Cluster", "🖥️"), ("iac_drift", "IaC Drift", "⚠️"),
    ]),
    "security": ("🔒", [
        ("zero_trust", "Zero Trust", "🛡️"), ("mtls_cert", "mTLS Cert", "📜"),
        ("oauth_pkce", "OAuth2 PKCE", "🔑"), ("jwt_token", "JWT Token", "🎟️"),
        ("kms_vault", "KMS Vault", "🔐"), ("secret_rotate", "Secret Rotation", "🔄"),
        ("waf_shield", "WAF Shield", "🧱"), ("ddos_filter", "DDoS Scrubber", "🌪️"),
        ("rbac_matrix", "RBAC Matrix", "👥"), ("rls_policy", "Row-Level Sec", "🧱"),
        ("pii_mask", "PII Masking", "🎭"), ("dlp_scan", "DLP Scanner", "🔎"),
        ("sbom_audit", "SBOM Audit", "📦"), ("hmac_sign", "HMAC Signature", "✍️"),
        ("sso_bridge", "OIDC SSO", "🌉"), ("audit_trail", "Audit Log", "🧾"),
        ("threat_radar", "SIEM Radar", "📡"), ("key_exchange", "TLS Handshake", "🤝"),
        ("least_priv", "Least Privilege", "🎯"), ("vuln_patch", "CVE Patch", "🩹"),
    ]),
    "observability": ("📡", [
        ("otel_span", "OTel Trace Span", "🧵"), ("p99_spike", "P99 Latency", "📈"),
        ("slo_gauge", "SLO Gauge", "🎯"), ("error_budget", "Error Budget", "⏳"),
        ("golden_sig", "Golden Signals", "✨"), ("flamegraph", "Flamegraph", "🔥"),
        ("heap_leak", "Heap Leak", "💧"), ("gc_pause", "GC Pause", "⏸️"),
        ("chaos_bolt", "Chaos Test", "🐒"), ("canary_gate", "Canary Gate", "🐤"),
        ("alert_dedup", "Alert Dedup", "🔕"), ("incident_room", "War Room", "🚨"),
        ("oncall_pager", "On-Call Pager", "📟"), ("uptime_probe", "Synthetic Probe", "🩺"),
        ("log_drain", "Log Pipeline", "🚰"), ("metric_card", "Cardinality Alert", "💥"),
        ("conn_pool", "Connection Pool", "🏊"), ("n_plus_one", "N+1 Query", "🐢"),
        ("stampede", "Cache Stampede", "🐃"), ("graceful_stop", "Graceful Shutdown", "🛑"),
    ]),
    "apis_dev": ("⚙️", [
        ("rest_endpoint", "REST Endpoint", "🔌"), ("graphql_node", "GraphQL Schema", "◈"),
        ("grpc_stream", "gRPC Stream", "⚡"), ("websocket_hub", "WebSocket Hub", "🔁"),
        ("webhook_bell", "Webhook Trigger", "🔔"), ("rate_bucket", "Token Bucket", "🪣"),
        ("leaky_bucket", "Leaky Bucket", "💧"), ("sliding_win", "Sliding Window", "🪟"),
        ("api_gateway", "API Gateway", "🏛️"), ("bff_layer", "BFF Aggregator", "🧩"),
        ("dataloader", "DataLoader Batch", "📦"), ("idemp_key", "Idempotency Key", "🔑"),
        ("pagination", "Cursor Page", "📄"), ("etag_cache", "ETag Cache", "🏷️"),
        ("openapi_doc", "OpenAPI Spec", "📘"), ("sdk_gen", "SDK Generator", "🛠️"),
        ("mock_server", "Mock Server", "🎭"), ("retry_jitter", "Retry + Jitter", "🎲"),
        ("json_schema", "JSON Schema", "{}"), ("proto_bin", "Protobuf Wire", "🗜️"),
    ]),
    "analytics_bi": ("📊", [
        ("kpi_card", "KPI Metric", "📈"), ("funnel_drop", "Funnel Drop", "🔻"),
        ("cohort_grid", "Cohort Grid", "▦"), ("ab_test", "A/B Split", "⚖️"),
        ("revenue_bar", "Revenue Bar", "💵"), ("churn_flag", "Churn Alert", "📉"),
        ("ltv_cac", "LTV / CAC", "💹"), ("sql_pivot", "SQL Pivot", "🔄"),
        ("window_rank", "Window RANK()", "🏅"), ("forecast_arc", "Forecast Curve", "🔮"),
        ("anomaly_dot", "Anomaly Dot", "🔴"), ("heat_matrix", "Heatmap", "🟨"),
        ("sla_timer", "SLA Timer", "⏰"), ("exec_board", "Exec Board", "🧑‍💼"),
        ("self_serve", "Self-Serve BI", "🧭"), ("metrics_repo", "Metrics Layer", "📐"),
        ("drill_down", "Drill Down", "🔍"), ("north_star", "North Star KPI", "⭐"),
        ("attr_model", "Attribution", "🧩"), ("real_time_ticker", "Live Ticker", "⏱️"),
    ]),
    "devops_cicd": ("🚀", [
        ("git_branch", "Git Branch", "🌿"), ("pr_review", "PR Review", "👀"),
        ("ci_matrix", "CI Matrix", "🧩"), ("unit_suite", "Unit Tests", "🧪"),
        ("contract_chk", "Contract Test", "📜"), ("docker_layer", "Docker Layer", "🥞"),
        ("blue_green", "Blue-Green", "🔵"), ("shadow_run", "Shadow Traffic", "👤"),
        ("feature_flag", "Feature Flag", "🚩"), ("argocd_sync", "GitOps Sync", "🔄"),
        ("monorepo_hit", "Build Cache", "⚡"), ("trunk_dev", "Trunk Dev", "🌳"),
        ("release_tag", "Release Tag", "🏷️"), ("rollback_btn", "Instant Rollback", "↩️"),
        ("lint_broom", "Linter Check", "🧹"), ("bench_mark", "Perf Benchmark", "🏁"),
        ("mig_script", "DB Migration", "🪜"), ("env_config", "Env Config", "⚙️"),
        ("artifact_reg", "Artifact Reg", "🗄️"), ("green_check", "Deploy Pass", "✅"),
    ]),
    "creator_hook": ("🎬", [
        ("viral_fire", "Viral Fire", "🔥"), ("stop_sign", "Stop Scroll", "🛑"),
        ("vs_bolt", "VS Thunder", "⚔️"), ("shock_stat", "Shock Stat", "🤯"),
        ("timer_30s", "30s Timer", "⏱️"), ("secret_hack", "Pro Hack", "💡"),
        ("mistake_x", "Big Mistake", "❌"), ("winner_cup", "Winner Trophy", "🏆"),
        ("arrow_focus", "Spotlight Arrow", "🎯"), ("cursor_tap", "Tap Cursor", "👆"),
        ("zoom_lens", "Zoom Lens", "🔍"), ("bookmark_cta", "Save CTA", "🔖"),
        ("follow_plus", "Follow Plus", "➕"), ("comment_bubble", "Comment CTA", "💬"),
        ("share_wing", "Share Rocket", "📤"), ("money_bill", "Cloud Bill", "💸"),
        ("speed_boost", "Speed Boost", "🏎️"), ("rocket_up", "Growth Rocket", "🚀"),
        ("sparkle_ai", "AI Sparkle", "✨"), ("crown_pro", "Pro Badge", "👑"),
    ]),
}


def main():
    catalog = {}
    for domain, (_, items) in DOMAINS.items():
        for key, label, emoji in items:
            tags = [key.replace("_", " "), domain.replace("_", " "), *key.split("_"), label.lower()]
            catalog[key] = {
                "label": label,
                "emoji": emoji,
                "domain": domain,
                "tags": list(dict.fromkeys(tags)),
            }
    OUT.write_text(json.dumps(catalog, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(catalog)} distinct high-tech Clay sprite tags -> {OUT}")


if __name__ == "__main__":
    main()
