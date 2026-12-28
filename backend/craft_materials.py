"""6 Tactile 3D Craft Material Presets for Blender 5.3 & MangeshDataAI.

Shared between headless Blender Python (`bpy`) shaders and `stage.js` UI styling.
"""
from __future__ import annotations

CRAFT_MATERIALS: dict[str, dict] = {
    "clay": {
        "label": "Soft Studio Clay",
        "emoji": "🧱",
        "roughness": 0.62,
        "subsurface": 0.18,
        "coat": 0.08,
        "sheen": 0.0,
        "bump_scale": 26.0,
        "bump_strength": 0.08,
        "bg": (0.045, 0.065, 0.095),
        "accent": "#5CE6BC",
    },
    "clay_plasticine": {
        "label": "Clay Plasticine",
        "emoji": "🫶",
        "roughness": 0.56,
        "subsurface": 0.28,
        "coat": 0.14,
        "sheen": 0.0,
        "bump_scale": 34.0,
        "bump_strength": 0.14,
        "bg": (0.055, 0.065, 0.10),
        "accent": "#FFD84D",
    },
    "toy_vinyl": {
        "label": "Toy Vinyl (Glossy Designer)",
        "emoji": "✨",
        "roughness": 0.22,
        "subsurface": 0.08,
        "coat": 0.92,
        "sheen": 0.0,
        "bump_scale": 60.0,
        "bump_strength": 0.015,
        "bg": (0.035, 0.042, 0.075),
        "accent": "#38BDF8",
    },
    "felt_wool": {
        "label": "Felt Wool (Needle-Felted)",
        "emoji": "🧶",
        "roughness": 0.95,
        "subsurface": 0.05,
        "coat": 0.0,
        "sheen": 0.85,
        "bump_scale": 95.0,
        "bump_strength": 0.28,
        "bg": (0.075, 0.070, 0.085),
        "accent": "#F9A8D4",
    },
    "wood_montessori": {
        "label": "Wood Montessori (Natural)",
        "emoji": "🪵",
        "roughness": 0.58,
        "subsurface": 0.0,
        "coat": 0.18,
        "sheen": 0.0,
        "bump_scale": 14.0,
        "bump_strength": 0.10,
        "bg": (0.075, 0.062, 0.052),
        "accent": "#FBBF24",
    },
    "papercraft": {
        "label": "Papercraft (Folded Cardstock)",
        "emoji": "📄",
        "roughness": 0.86,
        "subsurface": 0.06,
        "coat": 0.0,
        "sheen": 0.15,
        "bump_scale": 48.0,
        "bump_strength": 0.05,
        "bg": (0.060, 0.072, 0.095),
        "accent": "#A78BFA",
    },
}

DEFAULT_CRAFT_MATERIAL = "clay_plasticine"


def get_material_spec(key: str | None) -> dict:
    return CRAFT_MATERIALS.get(key or "", CRAFT_MATERIALS[DEFAULT_CRAFT_MATERIAL])
