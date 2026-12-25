"""One-time script to download and locally cache official brand SVG logos."""
import json
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
LOGOS_DIR = BASE_DIR / "assets" / "logos"
LOGOS_DIR.mkdir(parents=True, exist_ok=True)

BRAND_SPECS = [
    # Existing Data / Cloud / AI
    ("postgresql", "PostgreSQL", ["postgres", "pg", "oltp", "rdbms"], "#EEF5FF",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/postgresql/postgresql-original.svg"),
    ("kafka", "Apache Kafka", ["kafka", "streaming", "event", "cdc", "broker"], "#F7F5F2",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/apachekafka/apachekafka-original.svg"),
    ("spark", "Apache Spark", ["spark", "pyspark", "etl", "batch"], "#FFF6EA",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/apachespark/apachespark-original.svg"),
    ("snowflake", "Snowflake", ["snowflake", "dwh", "warehouse", "olap"], "#EBF8FF",
     "https://cdn.simpleicons.org/snowflake/29B5E8"),
    ("redis", "Redis", ["redis", "cache", "in-memory"], "#FFF0EE",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/redis/redis-original.svg"),
    ("airflow", "Apache Airflow", ["airflow", "dag", "orchestrator", "scheduler"], "#EEFCFF",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/apacheairflow/apacheairflow-original.svg"),
    ("databricks", "Databricks", ["databricks", "delta", "lakehouse", "unity"], "#FFF1EE",
     "https://cdn.simpleicons.org/databricks/FF3621"),
    ("python", "Python", ["python", "py", "pandas", "script"], "#EEF6FF",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/python/python-original.svg"),
    ("duckdb", "DuckDB", ["duckdb", "parquet", "local"], "#FFFBE6",
     "https://cdn.simpleicons.org/duckdb/FFF000"),
    ("clickhouse", "ClickHouse", ["clickhouse", "analytics"], "#FFFBE8",
     "https://cdn.simpleicons.org/clickhouse/FFCC01"),
    ("mongodb", "MongoDB", ["mongodb", "mongo", "nosql", "json"], "#EEFAF2",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/mongodb/mongodb-original.svg"),
    ("docker", "Docker", ["docker", "container"], "#EDF6FF",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/docker/docker-original.svg"),
    ("kubernetes", "Kubernetes", ["kubernetes", "k8s", "cluster"], "#EDF3FF",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/kubernetes/kubernetes-plain.svg"),
    ("gcp", "Google Cloud", ["gcp", "bigquery", "cloud", "gcs"], "#EDF5FF",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/googlecloud/googlecloud-original.svg"),
    ("gemini", "Google Gemini", ["gemini", "ai", "llm", "aistudio"], "#F2EEFF",
     "https://cdn.simpleicons.org/googlegemini/8E75B2"),
    ("github", "GitHub", ["github", "git", "cicd", "actions"], "#F4F3F6",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/github/github-original.svg"),
    ("flink", "Apache Flink", ["flink", "stream"], "#FFF0F4",
     "https://cdn.simpleicons.org/apacheflink/E6526F"),
    ("mysql", "MySQL", ["mysql", "sql", "database", "table"], "#EEF6FC",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/mysql/mysql-original.svg"),

    # Phase 5: AI / ML
    ("openai", "OpenAI", ["openai", "gpt", "chatgpt"], "#F2F4F3",
     "https://cdn.simpleicons.org/openai/111827"),
    ("anthropic", "Anthropic", ["anthropic", "claude"], "#FAF3EB",
     "https://cdn.simpleicons.org/anthropic/D97757"),
    ("huggingface", "Hugging Face", ["huggingface", "hf", "transformers"], "#FFFBE8",
     "https://cdn.simpleicons.org/huggingface/FFD21E"),
    ("pytorch", "PyTorch", ["pytorch", "torch", "deep learning"], "#FFF2EE",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/pytorch/pytorch-original.svg"),
    ("tensorflow", "TensorFlow", ["tensorflow", "tf", "ml"], "#FFF6EB",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/tensorflow/tensorflow-original.svg"),
    ("langchain", "LangChain", ["langchain", "agent", "rag"], "#EEFBF5",
     "https://cdn.simpleicons.org/langchain/1C3C3C"),
    ("jupyter", "Jupyter", ["jupyter", "notebook"], "#FFF4EE",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/jupyter/jupyter-original.svg"),

    # Phase 5: Data / Observability / BI
    ("grafana", "Grafana", ["grafana", "monitoring", "metrics"], "#FFF5EB",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/grafana/grafana-original.svg"),
    ("prometheus", "Prometheus", ["prometheus", "alerts", "observability"], "#FFF1EE",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/prometheus/prometheus-original.svg"),
    ("elasticsearch", "Elasticsearch", ["elasticsearch", "elastic", "search"], "#EEFAF9",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/elasticsearch/elasticsearch-original.svg"),
    ("superset", "Apache Superset", ["superset", "bi", "dashboard"], "#EEFCFF",
     "https://cdn.simpleicons.org/apachesuperset/20A7C9"),
    ("trino", "Trino", ["trino", "presto", "federated"], "#F6EEFF",
     "https://cdn.simpleicons.org/trino/DD00A1"),
    ("pandas", "Pandas", ["pandas", "dataframe"], "#EEF2FF",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/pandas/pandas-original.svg"),
    ("numpy", "NumPy", ["numpy", "array", "matrix"], "#EEF6FF",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/numpy/numpy-original.svg"),

    # Phase 5: Backend / DevOps / Frontend
    ("terraform", "Terraform", ["terraform", "iac", "infra"], "#F3EFFF",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/terraform/terraform-original.svg"),
    ("nginx", "NGINX", ["nginx", "proxy", "gateway"], "#EEFAF2",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/nginx/nginx-original.svg"),
    ("fastapi", "FastAPI", ["fastapi", "api", "uvicorn"], "#EEFAF6",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/fastapi/fastapi-original.svg"),
    ("nodejs", "Node.js", ["nodejs", "node", "js"], "#EFFAF0",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/nodejs/nodejs-original.svg"),
    ("react", "React", ["react", "jsx", "frontend"], "#EDF9FF",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/react/react-original.svg"),
    ("typescript", "TypeScript", ["typescript", "ts"], "#EDF4FF",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/typescript/typescript-original.svg"),
    ("linux", "Linux", ["linux", "ubuntu", "bash", "shell"], "#F8F6EE",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/linux/linux-original.svg"),
    ("gitlab", "GitLab", ["gitlab", "ci"], "#FFF2EE",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/gitlab/gitlab-original.svg"),
    ("postman", "Postman", ["postman", "rest"], "#FFF3EE",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/postman/postman-original.svg"),
]


def main():
    catalog = {}
    ok_count = 0
    for key, label, aliases, tint, url in BRAND_SPECS:
        dest = LOGOS_DIR / f"{key}.svg"
        if not dest.exists():
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=12) as resp:
                    data = resp.read().decode("utf-8", errors="ignore")
                if "<svg" in data.lower():
                    dest.write_text(data, encoding="utf-8")
                    print(f"[OK] {key}.svg")
                    ok_count += 1
                else:
                    print(f"[SKIP] {key}: non-SVG")
                    continue
            except Exception as e:
                print(f"[WARN] {key}: {e}")
                continue
        else:
            ok_count += 1

        catalog[key] = {
            "label": label,
            "file": f"{key}.svg",
            "aliases": aliases,
            "tint": tint,
        }

    (LOGOS_DIR / "catalog.json").write_text(json.dumps(catalog, indent=2), encoding="utf-8")
    print(f"Cached {ok_count}/{len(BRAND_SPECS)} logos -> {LOGOS_DIR / 'catalog.json'}")


if __name__ == "__main__":
    main()
