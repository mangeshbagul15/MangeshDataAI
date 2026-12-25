# MangeshDataAI — ClayReel Studio

Local **Vertical 9:16 Tech / Data Engineering / System Design Reel Maker** in **100% Claymorphism (Clay) style**.

## Features (Phase 1)
- **Dark Clay Director's Studio UI** (Option 3): Asset Library, Live 9:16 Stage (`seekToFrame(t)`), Inspector, and Multi-Track Timeline (`Audio`, `Layouts`, `Karaoke`).
- **Storyboard-First `beat_plan.json`**: Synchronized voice + visual beats with word triggers.
- **Anti-Repetition (`data/history.json`)**: Automatically rotates Mood Palettes and Flow Topologies across consecutive reels.
- **Edge-TTS (`hi-IN-MadhurNeural`)**: Hindi/Hinglish voiceover `.mp3` + word-level Karaoke timestamps.
- **Duration Modes**: `Manual` (15s–90s slider) or `AI Decide`.
- **Official Brand SVG Logos** (`assets/logos/`): Crisp local SVGs (PostgreSQL, Kafka, Spark, Snowflake, Redis, Airflow, dbt, Gemini, Python, AWS, Docker, etc.) inside 3D Clay tiles.
- **Progressive Clay Visual Engines**:
  - `vertical_stack`, `fork_join`, `s_curve`
  - `sql_table_sim` (Full Scan vs Partition Pruning)
  - `code_sql` / `code_python` + `data_table` (Sample Data → Code → Output)
  - `metric_duel` (Before vs After)
  - `portal_walkthrough` (Real official site screenshots/clips inside a 3D Clay Browser Frame with zoom & cursor guides)
- **100% Local Render**: Playwright Chromium `seekToFrame(t)` @ `1080×1920`, 30fps → FFmpeg `.mp4`.

## Quick Start
```powershell
python scripts/cache_logos.py   # One-time official SVG logo cache
python run.py                   # Opens http://localhost:8000
```

## Optional LLM Script Generation
Set any one environment variable before running `run.py` to enable AI script & storyboard generation (pre-written scripts work with zero API calls):
- `GEMINI_API_KEY`
- `GROQ_API_KEY`
- `OPENROUTER_API_KEY`
