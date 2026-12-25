"""Generate engines/presets_200.js mapping 148 high-tech scenario engines on top of the 52 core Clay renderers -> 200 TOTAL!"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "engines" / "presets_200.js"
PY_OUT = Path(__file__).resolve().parent.parent / "backend" / "engine_registry.py"

CORE_52 = [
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
    # 10 New Core Structural Geometries (Phase 16 -> 62 core renderers!)
    "radial_hub", "comparison_matrix", "funnel_chart", "pyramid_tier", "kanban_board",
    "kpi_quad", "venn_overlap", "heatmap_grid", "step_stepper", "quote_myth",
]

# 138 distinct, modern, high-tech Scenario Presets (62 core + 138 presets = 200 TOTAL!)
PRESET_SPECS = [
    # GenAI & Agentic AI (25)
    ("rag_hybrid_rerank", "rag_pipeline", "Hybrid RAG + Reranker"),
    ("agent_memory_graph", "er_schema", "Agent Memory Graph"),
    ("mcp_tool_router", "mcp_architecture", "MCP Tool Router"),
    ("prompt_guardrail", "flowchart", "Prompt Guardrail Gate"),
    ("llm_eval_matrix", "recon_gate", "LLM Eval Quality Gate"),
    ("fine_tune_lora", "vertical_stack", "LoRA Fine-Tune Flow"),
    ("multimodal_pipeline", "fan_out", "Multimodal AI Pipeline"),
    ("token_stream_meter", "rate_limiter", "Token Stream Budget"),
    ("context_window_bar", "cluster_shards", "Context Window Fill"),
    ("semantic_cache", "cache_miss", "Semantic LLM Cache"),
    ("agent_handoff", "sequence", "Agent-to-Agent Handoff"),
    ("voice_to_sql", "code_sql", "Voice → SQL Agent"),
    ("embeddings_cluster", "vector_search", "Embeddings Cluster"),
    ("llm_router_cost", "metric_duel", "Smart LLM Cost Router"),
    ("hallucination_gate", "recon_gate", "Hallucination Check Gate"),
    ("graph_rag", "lineage_map", "GraphRAG Knowledge Flow"),
    ("browser_agent", "agent_loop", "Autonomous Browser Agent"),
    ("code_sandbox_exec", "code_python", "Sandboxed Code Exec"),
    ("reasoning_chain", "s_curve", "Chain-of-Thought Trace"),
    ("batch_inference", "timeline_race", "Batch vs Real-Time LLM"),
    ("prompt_versioning", "git_flow", "Prompt Git Versioning"),
    ("ai_copilot_flow", "multi_agent_crew", "AI Coding Copilot Crew"),
    ("rag_chunking_viz", "data_table", "Smart Chunking Strategy"),
    ("vector_hybrid_rrf", "fork_join", "BM25 + Vector RRF Merge"),
    ("model_ab_test", "zero_downtime_deploy", "LLM Model A/B Rollout"),

    # Modern Data Stack & Lakehouse (30)
    ("iceberg_compaction", "iceberg_snapshot", "Iceberg File Compaction"),
    ("delta_liquid_cluster", "sql_table_sim", "Delta Liquid Clustering"),
    ("cdc_debezium_flow", "cdc_log", "Debezium CDC Stream"),
    ("kafka_kraft_quorum", "kafka_partitions", "Kafka KRaft Quorum"),
    ("flink_watermarks", "swimlane", "Flink Watermark Window"),
    ("spark_aqe_tune", "cluster_shards", "Spark AQE Skew Fix"),
    ("dbt_slim_ci", "git_flow", "dbt Slim CI Pipeline"),
    ("duckdb_wasm_local", "metric_duel", "DuckDB Local Speed"),
    ("clickhouse_mergetree", "btree_index", "ClickHouse MergeTree"),
    ("snowflake_cortex", "agent_loop", "Snowflake Cortex AI"),
    ("bigquery_bi_engine", "query_plan", "BigQuery BI Engine"),
    ("databricks_unity", "lineage_map", "Unity Catalog Lineage"),
    ("trino_federated", "fan_out", "Trino Federated Query"),
    ("polars_vs_pandas", "timeline_race", "Polars vs Pandas Race"),
    ("arrow_zero_copy", "horizontal_pan", "Apache Arrow Zero-Copy"),
    ("parquet_row_groups", "sql_table_sim", "Parquet Row Groups"),
    ("z_order_layout", "sql_table_sim", "Z-Order Data Skipping"),
    ("schema_evolution", "diff_compare", "Safe Schema Evolution"),
    ("data_contract_check", "recon_gate", "Data Contract CI Gate"),
    ("great_expectations", "checklist_rules", "DQ Expectations Suite"),
    ("openlineage_graph", "dag_graph", "OpenLineage Graph"),
    ("feature_store_sync", "cqrs_pattern", "Feature Store Online/Off"),
    ("reverse_etl_flow", "s_curve", "Reverse ETL Sync"),
    ("semantic_layer_cube", "er_schema", "Semantic Layer Cube"),
    ("backfill_replay", "iceberg_snapshot", "Pipeline Backfill Replay"),
    ("late_arriving_data", "state_machine", "Late Arriving Events"),
    ("idempotent_upsert", "code_sql", "Idempotent MERGE SQL"),
    ("merge_into_scd2", "scd_type2", "MERGE INTO SCD Type 2"),
    ("cost_per_tb_audit", "metric_duel", "Cloud Cost / TB Audit"),
    ("finops_query_cap", "rate_limiter", "FinOps Query Guard"),

    # Distributed Systems & Scale (30)
    ("raft_consensus", "state_machine", "Raft Consensus Quorum"),
    ("cap_theorem_triad", "fork_join", "CAP Theorem Tradeoff"),
    ("event_sourcing", "cdc_log", "Event Sourcing Log"),
    ("outbox_pattern", "saga_pattern", "Transactional Outbox"),
    ("inbox_idempotency", "data_table", "Inbox Deduplication"),
    ("bulkhead_isolation", "cluster_shards", "Bulkhead Fault Isolation"),
    ("retry_backoff_jitter", "timeline_race", "Exponential Backoff"),
    ("dead_letter_replay", "state_machine", "DLQ Poison Replay"),
    ("sharding_geo_split", "fan_out", "Geo-Sharding Regions"),
    ("read_replica_lag", "sequence", "Read Replica Lag"),
    ("multi_region_active", "load_balancer", "Active-Active Regions"),
    ("cdn_edge_cache", "dns_lookup", "Global Edge CDN"),
    ("websocket_fanout", "fan_out", "WebSocket 1M Fan-Out"),
    ("grpc_stream_mux", "sequence", "gRPC Multiplex Stream"),
    ("api_gateway_chain", "swimlane", "API Gateway Pipeline"),
    ("service_mesh_mtls", "vpc_network", "Service Mesh mTLS"),
    ("write_ahead_log", "cdc_log", "Write-Ahead Log (WAL)"),
    ("lsm_tree_compact", "medallion_stack", "LSM Tree Compaction"),
    ("mvcc_snapshot", "iceberg_snapshot", "MVCC Isolation Level"),
    ("distributed_lock", "sequence", "Redlock Dist. Lock"),
    ("leader_election", "state_machine", "Leader Election Lease"),
    ("token_bucket_burst", "rate_limiter", "Token Bucket Burst"),
    ("leaky_bucket_smooth", "rate_limiter", "Leaky Bucket Smooth"),
    ("sliding_window_rl", "window_func", "Sliding Window Limit"),
    ("backpressure_queue", "kafka_partitions", "Backpressure Control"),
    ("two_phase_commit", "saga_pattern", "2PC vs Saga Pattern"),
    ("gossip_protocol", "consistent_hashing", "Gossip Cluster Sync"),
    ("crdt_merge", "diff_compare", "CRDT Conflict-Free"),
    ("consistent_hash_vnode", "consistent_hashing", "Virtual Nodes Ring"),
    ("cold_start_warmup", "timeline_race", "Serverless Cold Start"),

    # Cloud, Security & Zero-Trust (25)
    ("oauth2_pkce_flow", "sequence", "OAuth2 + PKCE Flow"),
    ("jwt_refresh_rotation", "state_machine", "JWT Refresh Rotation"),
    ("oidc_sso_bridge", "sequence", "OIDC Enterprise SSO"),
    ("zero_trust_mesh", "vpc_network", "Zero-Trust Architecture"),
    ("kms_envelope_enc", "vertical_stack", "KMS Envelope Encrypt"),
    ("secrets_vault_sync", "dag_graph", "Vault Secret Rotation"),
    ("waf_bot_shield", "flowchart", "WAF Bot Mitigation"),
    ("ddos_scrubbing", "load_balancer", "DDoS Scrubbing Center"),
    ("iam_least_priv", "checklist_rules", "IAM Least Privilege"),
    ("rbac_policy_eval", "flowchart", "RBAC Policy Engine"),
    ("private_link_vpc", "vpc_network", "AWS PrivateLink Flow"),
    ("nat_gateway_egress", "vpc_network", "NAT Gateway Egress"),
    ("k8s_hpa_autoscale", "cluster_shards", "K8s HPA Autoscaling"),
    ("k8s_pod_rollout", "zero_downtime_deploy", "K8s Rolling Update"),
    ("helm_chart_deploy", "git_flow", "Helm Release Pipeline"),
    ("terraform_state_lock", "saga_pattern", "Terraform State Lock"),
    ("gitops_argocd_sync", "git_flow", "ArgoCD GitOps Loop"),
    ("docker_multistage", "medallion_stack", "Docker Multi-Stage"),
    ("ebpf_packet_trace", "swimlane", "eBPF Kernel Observ."),
    ("sbom_supply_chain", "recon_gate", "SBOM Security Gate"),
    ("siem_threat_alert", "terminal_error", "SIEM Threat Detection"),
    ("dlp_pii_masking", "diff_compare", "DLP PII Auto-Mask"),
    ("audit_immutable_log", "cdc_log", "Immutable Audit Log"),
    ("multi_tenant_rls", "code_sql", "Postgres Multi-Tenant RLS"),
    ("disaster_recovery_rpo", "metric_duel", "RTO / RPO Drill Win"),

    # Observability, SRE & Performance (20)
    ("opentelemetry_trace", "horizontal_pan", "OpenTelemetry Tracing"),
    ("golden_signals_sre", "checklist_rules", "4 Golden Signals SRE"),
    ("slo_error_budget", "metric_duel", "SLO Error Budget"),
    ("p99_tail_latency", "cluster_shards", "P99 Tail Latency Fix"),
    ("flamegraph_cpu", "query_plan", "CPU Flamegraph Hotpath"),
    ("memory_leak_heap", "terminal_error", "Heap Leak Diagnosis"),
    ("gc_pause_spike", "timeline_race", "GC Stop-the-World"),
    ("chaos_monkey_test", "circuit_breaker", "Chaos Engineering Drill"),
    ("canary_metrics_gate", "zero_downtime_deploy", "Canary Metric Gate"),
    ("alert_fatigue_dedup", "data_table", "Alert Fatigue Dedup"),
    ("incident_war_room", "multi_agent_crew", "Incident War Room"),
    ("oncall_escalation", "state_machine", "On-Call Escalation"),
    ("synthetic_probe", "dns_lookup", "Global Synthetic Probe"),
    ("log_pipeline_otel", "s_curve", "Structured Log Flow"),
    ("cardinality_explosion", "bloom_filter", "Metric Cardinality"),
    ("db_connection_pool", "rate_limiter", "PgBouncer Conn Pool"),
    ("n_plus_one_query", "diff_compare", "Fix N+1 SQL Queries"),
    ("cache_stampede", "cache_miss", "Cache Stampede Lock"),
    ("thundering_herd", "load_balancer", "Thundering Herd Shield"),
    ("graceful_shutdown", "state_machine", "Zero-Drop Shutdown"),

    # Backend, Architecture & Dev Velocity (18)
    ("hexagonal_arch", "vpc_network", "Hexagonal Ports/Adapters"),
    ("clean_arch_onion", "medallion_stack", "Clean Arch Layers"),
    ("modular_monolith", "fork_join", "Modular Monolith"),
    ("strangler_fig_mig", "zero_downtime_deploy", "Strangler Fig Migration"),
    ("feature_flag_rollout", "flowchart", "Feature Flag Canary"),
    ("shadow_traffic_test", "fork_join", "Shadow Traffic Replay"),
    ("contract_testing", "recon_gate", "Pact Contract Tests"),
    ("trunk_based_dev", "git_flow", "Trunk-Based Dev Flow"),
    ("monorepo_cache", "metric_duel", "Monorepo Build Cache"),
    ("ci_parallel_matrix", "timeline_race", "Parallel CI Matrix"),
    ("edge_compute_worker", "dns_lookup", "Edge Worker Compute"),
    ("local_first_sync", "cdc_log", "Local-First Sync Engine"),
    ("offline_queue_sync", "state_machine", "Offline Queue Sync"),
    ("graphql_dataloader", "query_plan", "GraphQL DataLoader"),
    ("bff_aggregator", "fan_out", "BFF API Aggregator"),
    ("webhook_hmac_verify", "sequence", "HMAC Webhook Verify"),
    ("cron_distributed", "dag_graph", "Distributed Cron Lock"),
    ("multi_currency_ledger", "data_table", "Double-Entry Ledger"),
]

PRESET_SPECS = PRESET_SPECS[:138]
assert len(CORE_52) + len(PRESET_SPECS) == 200, f"Expected 200, got {len(CORE_52) + len(PRESET_SPECS)}"

presets_dict = {
    name: {
        "base": base,
        "title": title,
        "sub": f"{name.replace('_', ' ').title()} • Modern Architecture",
        "tag": name.replace("_", " ").upper(),
        "data": {
            "heading": title,
            "note": f"Step-by-step {title} visual flow",
            "center": title.split()[0].upper(),
            "myth": f"Old way of {title} is good enough.",
            "reality": f"Modern {title} delivers 10× scale & safety!",
        },
    }
    for name, base, title in PRESET_SPECS
}

OUT.write_text(
    "window.__PRESETS_200__ = " + json.dumps(presets_dict, indent=2, ensure_ascii=False) + ";\n",
    encoding="utf-8",
)

all_engines = CORE_52 + [name for name, _, _ in PRESET_SPECS]
PY_OUT.write_text(
    '"""Auto-generated registry of all 200 Progressive Clay Visual Engines."""\n'
    f"ALL_ENGINES = {json.dumps(all_engines, indent=4)}\n",
    encoding="utf-8",
)

print(f"Generated {len(PRESET_SPECS)} presets + {len(CORE_52)} core = {len(all_engines)} TOTAL engines!")
