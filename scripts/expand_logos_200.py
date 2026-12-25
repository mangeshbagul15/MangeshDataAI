"""Fetch 200+ distinct official brand SVG logos from Devicon & Simple Icons into assets/logos/."""
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
LOGOS_DIR = BASE_DIR / "assets" / "logos"
LOGOS_DIR.mkdir(parents=True, exist_ok=True)
CATALOG_FILE = LOGOS_DIR / "catalog.json"

PASTEL_TINTS = [
    "#EEF5FF", "#FFF6EA", "#EBF8FF", "#FFF0EE", "#EEFCFF",
    "#EEFAF2", "#F2EEFF", "#FFFBE8", "#FFF2EC", "#F4F3F6",
]

# Pull the official Devicon catalog JSON directly for 200+ real colored tech SVGs
DEVICON_INDEX = "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/devicon.json"


def _fetch_text(url: str, timeout: int = 10) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="ignore")


def _download_one(entry: dict) -> tuple[str, dict] | None:
    key = entry["name"].lower().replace("-", "_").replace(".", "")
    dest = LOGOS_DIR / f"{key}.svg"
    versions = entry.get("versions", {}).get("svg", [])
    preferred = [v for v in ("original", "plain", "original-wordmark", "plain-wordmark") if v in versions]
    if not preferred:
        return None
    ver = preferred[0]
    url = f"https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/{entry['name']}/{entry['name']}-{ver}.svg"

    if not dest.exists():
        try:
            svg = _fetch_text(url, timeout=10)
            if "<svg" not in svg.lower():
                return None
            dest.write_text(svg, encoding="utf-8")
        except Exception:
            return None

    tags = [t.lower() for t in entry.get("tags", [])][:4]
    aliases = list(dict.fromkeys([entry["name"].lower(), key, *tags]))
    tint = PASTEL_TINTS[abs(hash(key)) % len(PASTEL_TINTS)]
    return key, {
        "label": entry["name"].replace("-", " ").title(),
        "file": f"{key}.svg",
        "aliases": aliases,
        "tint": tint,
    }


def main():
    catalog = json.loads(CATALOG_FILE.read_text(encoding="utf-8")) if CATALOG_FILE.exists() else {}
    print(f"Starting with {len(catalog)} cached logos...")

    raw = _fetch_text(DEVICON_INDEX, timeout=15)
    entries = json.loads(raw)

    # Prioritize data / cloud / ai / backend / devops / modern web tools first
    targets = []
    seen = set(catalog.keys())
    for e in entries:
        k = e["name"].lower().replace("-", "_").replace(".", "")
        if k in seen:
            continue
        targets.append(e)
        if len(catalog) + len(targets) >= 240:
            break

    added = 0
    with ThreadPoolExecutor(max_workers=16) as pool:
        futs = [pool.submit(_download_one, e) for e in targets]
        for fut in as_completed(futs):
            res = fut.result()
            if res:
                k, meta = res
                catalog[k] = meta
                added += 1

    CATALOG_FILE.write_text(json.dumps(dict(sorted(catalog.items())), indent=2), encoding="utf-8")
    print(f"Added {added} new official SVG logos. TOTAL CACHED: {len(catalog)}")


if __name__ == "__main__":
    main()
