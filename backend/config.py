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
    "royal_indigo": {
        "name": "Royal Indigo",
        "bg": "linear-gradient(165deg, #161942 0%, #2C3688 50%, #5E60CE 100%)",
        "accent": "#90E0EF",
        "accent_text": "#0C2136",
        "sub_text": "#CDE8FF",
        "highlight": "#FFD84D",
        "highlight_text": "#231D08",
    },
    "emerald_dusk": {
        "name": "Emerald Dusk",
        "bg": "linear-gradient(165deg, #0B2524 0%, #14544E 50%, #2A9D8F 100%)",
        "accent": "#A8F9E2",
        "accent_text": "#082924",
        "sub_text": "#C8F7EB",
        "highlight": "#FFD84D",
        "highlight_text": "#231D08",
    },
    "warm_espresso": {
        "name": "Warm Espresso",
        "bg": "linear-gradient(165deg, #281B18 0%, #5C3A2E 50%, #C47B48 100%)",
        "accent": "#FFD6A5",
        "accent_text": "#2E1A10",
        "sub_text": "#FFE8CC",
        "highlight": "#7CF5D0",
        "highlight_text": "#0A2D22",
    },
    "arctic_sky": {
        "name": "Arctic Sky",
        "bg": "linear-gradient(165deg, #0E2942 0%, #1F5B8C 50%, #3CA0D9 100%)",
        "accent": "#A8E6FF",
        "accent_text": "#0A273D",
        "sub_text": "#D4F2FF",
        "highlight": "#FFD84D",
        "highlight_text": "#231D08",
    },
    "neon_tokyo": {"name": "Neon Tokyo", "bg": "linear-gradient(165deg, #140B2D 0%, #431B6B 50%, #FF4D8D 100%)", "accent": "#7CF5D0", "accent_text": "#092B20", "sub_text": "#FFD6E7", "highlight": "#FFD84D", "highlight_text": "#231D08"},
    "quantum_violet": {"name": "Quantum Violet", "bg": "linear-gradient(165deg, #1A123B 0%, #522E92 50%, #8A5CFF 100%)", "accent": "#FFD84D", "accent_text": "#231D08", "sub_text": "#E3D4FF", "highlight": "#5CE6BC", "highlight_text": "#092B20"},
    "solar_flare": {"name": "Solar Flare", "bg": "linear-gradient(165deg, #2D1418 0%, #8F2D2E 50%, #F58F3C 100%)", "accent": "#FFE066", "accent_text": "#241D06", "sub_text": "#FFE5CC", "highlight": "#7CF5D0", "highlight_text": "#092B20"},
    "obsidian_mint": {"name": "Obsidian Mint", "bg": "linear-gradient(165deg, #0D161B 0%, #193A3F 50%, #2EC4B6 100%)", "accent": "#7CF5D0", "accent_text": "#092B20", "sub_text": "#CCF7F0", "highlight": "#FFD84D", "highlight_text": "#231D08"},
    "velvet_rose": {"name": "Velvet Rose", "bg": "linear-gradient(165deg, #261224 0%, #6B2856 50%, #D96B8C 100%)", "accent": "#FFE0B5", "accent_text": "#2E1A10", "sub_text": "#FFE0EB", "highlight": "#FFD84D", "highlight_text": "#231D08"},
    "glacier_cyan": {"name": "Glacier Cyan", "bg": "linear-gradient(165deg, #0B2233 0%, #165B7A 50%, #3ED1E0 100%)", "accent": "#FFFFFF", "accent_text": "#0B293B", "sub_text": "#D4F9FF", "highlight": "#FFD84D", "highlight_text": "#231D08"},
    "graphite_gold": {"name": "Graphite Gold", "bg": "linear-gradient(165deg, #16181F 0%, #2C303D 55%, #8F6D26 100%)", "accent": "#FFD84D", "accent_text": "#231D08", "sub_text": "#FFF0C2", "highlight": "#5CE6BC", "highlight_text": "#092B20"},
    "cobalt_pulse": {"name": "Cobalt Pulse", "bg": "linear-gradient(165deg, #0B193D 0%, #1D4ED8 52%, #38BDF8 100%)", "accent": "#FFD84D", "accent_text": "#231D08", "sub_text": "#D6EFFF", "highlight": "#5CE6BC", "highlight_text": "#092B20"},
    "aurora_borealis": {"name": "Aurora Borealis", "bg": "linear-gradient(165deg, #0C1F33 0%, #1B5E63 48%, #7C5CFF 100%)", "accent": "#7CF5D0", "accent_text": "#092B20", "sub_text": "#DCFCE7", "highlight": "#FFD84D", "highlight_text": "#231D08"},
    "titanium_blue": {"name": "Titanium Blue", "bg": "linear-gradient(165deg, #141B29 0%, #2C415E 52%, #5E8BB8 100%)", "accent": "#A8E6FF", "accent_text": "#0C2136", "sub_text": "#DCEBFF", "highlight": "#FFD84D", "highlight_text": "#231D08"},
    "crimson_slate": {"name": "Crimson Slate", "bg": "linear-gradient(165deg, #1D1420 0%, #571F33 50%, #C73E4D 100%)", "accent": "#FFD84D", "accent_text": "#231D08", "sub_text": "#FFD6DC", "highlight": "#7CF5D0", "highlight_text": "#092B20"},
    "jade_horizon": {"name": "Jade Horizon", "bg": "linear-gradient(165deg, #0F261F 0%, #1F634B 50%, #52C99A 100%)", "accent": "#FFE066", "accent_text": "#241D06", "sub_text": "#D4FBE9", "highlight": "#FFD84D", "highlight_text": "#231D08"},
    "cosmic_plum": {"name": "Cosmic Plum", "bg": "linear-gradient(165deg, #1C102B 0%, #4C2468 50%, #9E4C9A 100%)", "accent": "#FFD6A5", "accent_text": "#2B180E", "sub_text": "#F2DBFF", "highlight": "#5CE6BC", "highlight_text": "#092B20"},
    "copper_night": {"name": "Copper Night", "bg": "linear-gradient(165deg, #1C1414 0%, #4E2D24 52%, #B86B43 100%)", "accent": "#FFE0B5", "accent_text": "#2B180E", "sub_text": "#FFE8D4", "highlight": "#7CF5D0", "highlight_text": "#092B20"},
    "electric_teal": {"name": "Electric Teal", "bg": "linear-gradient(165deg, #092229 0%, #0E6973 50%, #14B8A6 100%)", "accent": "#FFD84D", "accent_text": "#231D08", "sub_text": "#CCFBF1", "highlight": "#FF9E8A", "highlight_text": "#2B100A"},

    # 10 Pure Dark / OLED Black Clay Palettes (Phase 17 -> 35 TOTAL!)
    "oled_obsidian": {"name": "OLED Obsidian", "mode": "dark", "bg": "linear-gradient(165deg, #050608 0%, #0D0F14 55%, #151821 100%)", "accent": "#7CF5D0", "accent_text": "#092B20", "sub_text": "#C8D0E0", "highlight": "#FFD84D", "highlight_text": "#231D08"},
    "midnight_carbon": {"name": "Midnight Carbon", "mode": "dark", "bg": "radial-gradient(circle at 50% 35%, #171A24 0%, #08090D 68%, #030305 100%)", "accent": "#FFD84D", "accent_text": "#231D08", "sub_text": "#D0D7E6", "highlight": "#5CE6BC", "highlight_text": "#092B20"},
    "stealth_graphite": {"name": "Stealth Graphite", "mode": "dark", "bg": "linear-gradient(165deg, #0E0F12 0%, #181B22 55%, #232732 100%)", "accent": "#A494FF", "accent_text": "#FFFFFF", "sub_text": "#CDD2DE", "highlight": "#FFD84D", "highlight_text": "#231D08"},
    "cyber_void": {"name": "Cyber Void", "mode": "dark", "bg": "linear-gradient(165deg, #04070A 0%, #0A141A 58%, #0F2027 100%)", "accent": "#38BDF8", "accent_text": "#062033", "sub_text": "#C2EAFF", "highlight": "#7CF5D0", "highlight_text": "#092B20"},
    "noir_emerald": {"name": "Noir Emerald", "mode": "dark", "bg": "linear-gradient(165deg, #050807 0%, #0B1612 58%, #10241D 100%)", "accent": "#5CE6BC", "accent_text": "#072A1F", "sub_text": "#C6F5E4", "highlight": "#FFD84D", "highlight_text": "#231D08"},
    "dark_titanium": {"name": "Dark Titanium", "mode": "dark", "bg": "linear-gradient(165deg, #0A0B0F 0%, #14171F 56%, #1F2430 100%)", "accent": "#E2E8F0", "accent_text": "#0F172A", "sub_text": "#CBD5E1", "highlight": "#FFD84D", "highlight_text": "#231D08"},
    "black_gold": {"name": "Black Gold", "mode": "dark", "bg": "linear-gradient(165deg, #070604 0%, #14110A 58%, #241D0F 100%)", "accent": "#FFD84D", "accent_text": "#231D08", "sub_text": "#F5E6B8", "highlight": "#5CE6BC", "highlight_text": "#092B20"},
    "crimson_noir": {"name": "Crimson Noir", "mode": "dark", "bg": "linear-gradient(165deg, #090507 0%, #1A0B10 58%, #2A1019 100%)", "accent": "#FF7A66", "accent_text": "#FFFFFF", "sub_text": "#FFD2CC", "highlight": "#FFD84D", "highlight_text": "#231D08"},
    "indigo_black": {"name": "Indigo Black", "mode": "dark", "bg": "linear-gradient(165deg, #05050A 0%, #0E0E1F 58%, #181733 100%)", "accent": "#A494FF", "accent_text": "#FFFFFF", "sub_text": "#DAD4FF", "highlight": "#7CF5D0", "highlight_text": "#092B20"},
    "slate_zero": {"name": "Slate Zero", "mode": "dark", "bg": "linear-gradient(165deg, #020305 0%, #0A0D12 58%, #121720 100%)", "accent": "#7CF5D0", "accent_text": "#092B20", "sub_text": "#CBD5E1", "highlight": "#FF9E8A", "highlight_text": "#2B100A"},
}

DEFAULT_VOICE = "auto:hindi"
AVAILABLE_VOICES = [
    {"id": "auto:hindi", "label": "🤖 Auto Hindi Router (Gemini → Sarvam v3 → ElevenLabs → Edge)"},
    {"id": "gemini:Puck", "label": "✨ Gemini Hindi Mentor (Puck • M)"},
    {"id": "gemini:Charon", "label": "✨ Gemini Hindi Senior Dev (Charon • M)"},
    {"id": "gemini:Fenrir", "label": "✨ Gemini Hindi Deep (Fenrir • M)"},
    {"id": "gemini:Aoede", "label": "✨ Gemini Hindi Clear (Aoede • F)"},
    {"id": "sarvam:shubh", "label": "🇮🇳 Sarvam Hindi Mentor (Shubh • Bulbul v3 M)"},
    {"id": "sarvam:aditya", "label": "🇮🇳 Sarvam Hindi Clear (Aditya • Bulbul v3 M)"},
    {"id": "sarvam:amit", "label": "🇮🇳 Sarvam Hindi Tech (Amit • Bulbul v3 M)"},
    {"id": "sarvam:priya", "label": "🇮🇳 Sarvam Hindi Clear (Priya • Bulbul v3 F)"},
    {"id": "sarvam:kavya", "label": "🇮🇳 Sarvam Hindi Warm (Kavya • Bulbul v3 F)"},
    {"id": "elevenlabs:pNInz6obpgDQGcFmaJgB", "label": "🎙 ElevenLabs Hindi (Adam • M)"},
    {"id": "elevenlabs:ErXwobaYiN019PkySvjV", "label": "🎙 ElevenLabs Hindi (Antoni • M)"},
    {"id": "elevenlabs:EXAVITQu4vr4xnSDxMaL", "label": "🎙 ElevenLabs Hindi (Sarah • F)"},
    {"id": "hi-IN-MadhurNeural", "label": "🔊 Edge Hindi (Madhur • Studio EQ Unlimited M)"},
    {"id": "hi-IN-SwaraNeural", "label": "🔊 Edge Hindi (Swara • Studio EQ Unlimited F)"},
]

FLOW_LAYOUTS = ["fork_join", "s_curve", "vertical_stack"]

DEFAULT_RESOLUTION = "1080p"
EXPORT_RESOLUTIONS = {
    "4k": {"label": "4K (2160×3840)", "width": 2160, "height": 3840, "scale_factor": 2},
    "1440p": {"label": "2K / 1440p (1440×2560)", "width": 1440, "height": 2560, "scale_factor": 1},
    "1080p": {"label": "1080p FHD (1080×1920)", "width": 1080, "height": 1920, "scale_factor": 1},
    "720p": {"label": "720p HD (720×1280)", "width": 720, "height": 1280, "scale_factor": 1},
    "480p": {"label": "480p SD (480×854)", "width": 480, "height": 854, "scale_factor": 1},
}

DEFAULT_FPS = 15
EXPORT_FPS_OPTIONS = [10, 15, 30, 60]
