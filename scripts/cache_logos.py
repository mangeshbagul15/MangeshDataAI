"""One-time script to download and locally cache official brand SVG logos."""
import json
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
LOGOS_DIR = BASE_DIR / "assets" / "logos"
LOGOS_DIR.mkdir(parents=True, exist_ok=True)

BRAND_SPECS = [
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
    ("dbt", "dbt", ["dbt", "transform", "medallion", "silver", "gold"], "#FFF2EC",
     "https://cdn.simpleicons.org/dbt/FF694B"),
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
    ("aws", "AWS", ["aws", "s3", "glue", "redshift", "lambda"], "#FFF6EB",
     "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/amazonwebservices/amazonwebservices-original-wordmark.svg"),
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
                    print(f"[SKIP] {key}: non-SVG response")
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
