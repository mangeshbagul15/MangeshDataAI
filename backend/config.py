import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv(env_path: Path) -> None:
    if not env_path.exists():
        return
    for raw in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


_load_dotenv(BASE_DIR / ".env")
ASSETS_DIR = BASE_DIR / "assets"
CLAY_DIR = ASSETS_DIR / "clay"
LOGOS_DIR = ASSETS_DIR / "logos"
CAPTURES_DIR = ASSETS_DIR / "captures"
ENGINES_DIR = BASE_DIR / "engines"
UI_DIR = BASE_DIR / "studio_ui"
DATA_DIR = BASE_DIR / "data"
PROJECTS_DIR = BASE_DIR / "projects"
OUTPUTS_DIR = BASE_DIR / "outputs"
HISTORY_FILE = DATA_DIR / "history.json"

for _d in (CLAY_DIR, LOGOS_DIR, CAPTURES_DIR, DATA_DIR, PROJECTS_DIR, OUTPUTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

MOOD_PALETTES = {
    "ocean_teal": {
        "name": "Ocean Teal",
        "bg": "linear-gradient(165deg, #0D3344 0%, #146B78 52%, #24A982 100%)",
        "accent": "#5CE6BC",
        "accent_text": "#092B20",
        "sub_text": "#B9F4E5",
        "highlight": "#FFD84D",
        "highlight_text": "#231D08",
    },
    "cyber_lavender": {
        "name": "Cyber Lavender",
        "bg": "linear-gradient(165deg, #271E52 0%, #4E3CB3 48%, #288CE0 100%)",
        "accent": "#A494FF",
        "accent_text": "#FFFFFF",
        "sub_text": "#C9DCFF",
        "highlight": "#FFD84D",
        "highlight_text": "#231D08",
    },
    "sunset_coral": {
        "name": "Sunset Coral",
        "bg": "linear-gradient(165deg, #2B1A4E 0%, #59338F 48%, #E06B58 100%)",
        "accent": "#FF8E72",
        "accent_text": "#FFFFFF",
        "sub_text": "#FFE1D6",
        "highlight": "#FFD84D",
        "highlight_text": "#231D08",
    },
    "amber_slate": {
        "name": "Amber Slate",
        "bg": "linear-gradient(165deg, #1E1B3A 0%, #3E3378 52%, #C97D32 100%)",
        "accent": "#FFE066",
        "accent_text": "#241D06",
        "sub_text": "#FFE6C2",
        "highlight": "#5CE6BC",
        "highlight_text": "#092B20",
    },
    "forest_mint": {
        "name": "Forest Mint",
        "bg": "linear-gradient(165deg, #122E2B 0%, #1F6053 52%, #43B581 100%)",
        "accent": "#7EF5CE",
        "accent_text": "#0A2D22",
        "sub_text": "#C9FBE9",
        "highlight": "#FFD84D",
        "highlight_text": "#231D08",
    },
    "midnight_berry": {
        "name": "Midnight Berry",
        "bg": "linear-gradient(165deg, #241436 0%, #5E2868 50%, #C94D7A 100%)",
        "accent": "#FF9EC4",
        "accent_text": "#2E0F1D",
        "sub_text": "#FFD6E7",
        "highlight": "#FFD84D",
        "highlight_text": "#231D08",
    },
}

DEFAULT_VOICE = "hi-IN-MadhurNeural"
AVAILABLE_VOICES = [
    {"id": "hi-IN-MadhurNeural", "label": "hi-IN-MadhurNeural (Hindi M)"},
    {"id": "hi-IN-SwaraNeural", "label": "hi-IN-SwaraNeural (Hindi F)"},
    {"id": "en-IN-PrabhatNeural", "label": "en-IN-PrabhatNeural (Indian EN M)"},
    {"id": "en-IN-NeerjaNeural", "label": "en-IN-NeerjaNeural (Indian EN F)"},
]

FLOW_LAYOUTS = ["fork_join", "s_curve", "vertical_stack"]
