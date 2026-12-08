"""Reusable, editable JSON template and preset system for AI Video Studio."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..config import WORKSPACE_ROOT

STUDIO_HUB_DIR = WORKSPACE_ROOT / "AI Video Studio"
TEMPLATES_DIR = STUDIO_HUB_DIR / "templates"
PRESETS_DIR = STUDIO_HUB_DIR / "presets"

BUILTIN_TEMPLATES: list[dict[str, Any]] = [
    # Subtitle Styles
    {
        "id": "sub_hormozi_viral",
        "name": "Hormozi Pop (TikTok/Reels)",
        "category": "subtitle_style",
        "description": "Uppercase bold captions with spring pop animation and green/yellow power-word highlight.",
        "editable_params": {
            "preset": "hormozi_pop",
            "font_size": 76,
            "primary_color": "#FFFFFF",
            "highlight_color": "#FACC15",
            "emphasis_color": "#22C55E",
            "margin_v": 340,
            "max_words_per_line": 3,
            "uppercase": True,
            "bounce_animation": True,
            "keyword_emphasis": True,
        },
        "builtin": True,
    },
    {
        "id": "sub_gaming_neon",
        "name": "Gaming Neon Kinetic",
        "category": "subtitle_style",
        "description": "Electric cyan & orange bold captions tailored for FPS and gameplay shorts.",
        "editable_params": {
            "preset": "gaming_neon",
            "font_size": 72,
            "primary_color": "#F8FAFC",
            "highlight_color": "#38BDF8",
            "emphasis_color": "#F97316",
            "margin_v": 340,
            "max_words_per_line": 3,
            "uppercase": True,
            "bounce_animation": True,
        },
        "builtin": True,
    },
    {
        "id": "sub_iman_clean",
        "name": "Minimal Creator Clean",
        "category": "subtitle_style",
        "description": "Clean soft-shadow subtitles with smooth fade-in/out for storytelling and documentaries.",
        "editable_params": {
            "preset": "iman_clean",
            "font_size": 52,
            "primary_color": "#F8FAFC",
            "highlight_color": "#E2E8F0",
            "emphasis_color": "#A5B4FC",
            "margin_v": 240,
            "max_words_per_line": 5,
            "uppercase": False,
            "bounce_animation": False,
        },
        "builtin": True,
    },
    # Motion Graphics
    {
        "id": "mg_perfect_timing",
        "name": "PERFECT TIMING Impact Slam",
        "category": "motion_graphic",
        "description": "Spring slam impact title with radial shockwave, spark burst, camera shake, flash & boom SFX.",
        "editable_params": {
            "graphic_type": "impact_title",
            "title": "PERFECT TIMING",
            "subtitle": "¡JUGADA MAESTRA!",
            "primary_color": "#FFFFFF",
            "accent_color": "#FACC15",
            "bg_color": "#0B1020",
            "font_size": 82,
            "duration": 2.4,
            "position": "center",
            "particles": True,
            "intensity": 0.9,
            "sfx": "impact_boom",
            "camera_shake": True,
            "impact_flash": True,
        },
        "builtin": True,
    },
    {
        "id": "mg_esports_killfeed",
        "name": "Esports Kill Notification",
        "category": "motion_graphic",
        "description": "Sliding FPS kill notification with weapon badge and hitmarker SFX.",
        "editable_params": {
            "graphic_type": "kill_notification",
            "title": "DEATH CHARGE · ELIMINACIÓN",
            "subtitle": "CHARGER · INSTA-KILL",
            "accent_color": "#F97316",
            "duration": 2.8,
            "position": "top_right",
            "sfx": "hitmarker",
            "params": {"badge": "KO", "weapon": "CHARGER · PUENTE"},
        },
        "builtin": True,
    },
    {
        "id": "mg_victory_crest",
        "name": "Victory Crest Banner",
        "category": "motion_graphic",
        "description": "Glowing gold victory banner with rising embers and victory chime.",
        "editable_params": {
            "graphic_type": "victory_banner",
            "title": "¡VICTORIA!",
            "subtitle": "TEAM WIPE · MODO VERSUS",
            "accent_color": "#FACC15",
            "duration": 3.2,
            "position": "top",
            "particles": True,
            "sfx": "victory_chime",
        },
        "builtin": True,
    },
    {
        "id": "mg_stats_ranking",
        "name": "Animated Stats Ranking Card",
        "category": "informational",
        "description": "Spring-animated bar chart for reviews, comparisons, and YouTube explainers.",
        "editable_params": {
            "graphic_type": "stat_bar_chart",
            "title": "RESUMEN DE PARTIDA",
            "accent_color": "#38BDF8",
            "duration": 4.0,
            "position": "center",
            "params": {
                "unit": "%",
                "items": [
                    {"label": "Precisión", "value": 92},
                    {"label": "Impacto", "value": 98},
                    {"label": "Trabajo en equipo", "value": 95},
                ],
            },
        },
        "builtin": True,
    },
    # Intros & Outros
    {
        "id": "intro_cinematic_studio",
        "name": "Cinematic Multi-Layer Intro",
        "category": "intro_outro",
        "description": "Animated full-screen studio intro with bokeh particles and expanding luminous bar.",
        "editable_params": {
            "graphic_type": "cinematic_intro",
            "title": "AI VIDEO STUDIO",
            "subtitle": "Edición Profesional Autónoma",
            "accent_color": "#6366F1",
            "bg_color": "#090D16",
            "duration": 3.0,
            "sfx": "whoosh",
        },
        "builtin": True,
    },
    {
        "id": "outro_subscribe_cta",
        "name": "Cinematic Subscribe CTA Outro",
        "category": "intro_outro",
        "description": "Animated outro with pulsing CTA button and rising particles.",
        "editable_params": {
            "graphic_type": "cinematic_outro",
            "title": "¡Gracias por ver!",
            "subtitle": "SUSCRÍBETE Y ACTIVA LA CAMPANITA",
            "accent_color": "#FACC15",
            "bg_color": "#090D16",
            "duration": 3.2,
            "sfx": "victory_chime",
        },
        "builtin": True,
    },
    # Color Grades
    {
        "id": "color_gaming_vivid",
        "name": "Gaming Vivid HDR",
        "category": "color_grade",
        "description": "Punchy clarity and saturation boost ideal for dark maps and competitive gameplay.",
        "editable_params": {"preset": "gaming_hdr", "contrast": 1.08, "saturation": 1.15, "brightness": 0.02},
        "builtin": True,
    },
    {
        "id": "color_blockbuster_teal_orange",
        "name": "Blockbuster Teal & Orange",
        "category": "color_grade",
        "description": "Warm cinematic highlights with cool atmospheric shadows.",
        "editable_params": {"preset": "cinematic_teal_orange", "contrast": 1.04, "saturation": 1.05},
        "builtin": True,
    },
    # Transitions & Effects
    {
        "id": "trans_fast_gaming",
        "name": "Fast Gaming Whip Slide",
        "category": "transition",
        "description": "High-energy 0.35s directional slide transition with whoosh SFX.",
        "editable_params": {"transition_type": "slideleft", "duration": 0.35, "sfx": "whoosh"},
        "builtin": True,
    },
    {
        "id": "fx_impact_combo",
        "name": "Impact Camera Shake + Flash + Glitch",
        "category": "effect",
        "description": "Synchronized 0.45s camera shake, exposure flash, and chromatic glitch burst.",
        "editable_params": {"camera_shake": 0.75, "impact_flash": 0.7, "glitch": 0.55, "duration": 0.45},
        "builtin": True,
    },
    # Gameplay Composition
    {
        "id": "comp_gameplay_clutch",
        "name": "Gameplay Clutch Narrative Pack",
        "category": "gameplay_composition",
        "description": "Full gaming narrative formula: Gaming HDR + Impact Title + Killfeed + Victory Banner + SFX + Neon Captions.",
        "editable_params": {
            "color_preset": "gaming_hdr",
            "subtitle_preset": "gaming_neon",
            "transition_type": "slideleft",
            "add_impact_title": True,
            "add_kill_notification": True,
            "add_victory_banner": True,
            "add_sfx": True,
        },
        "builtin": True,
    },
]


class TemplateManager:
    """Persists, queries, clones, and customizes reusable studio templates and presets."""

    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = base_dir or TEMPLATES_DIR
        self.base_dir.mkdir(parents=True, exist_ok=True)
        PRESETS_DIR.mkdir(parents=True, exist_ok=True)
        self.custom_file = self.base_dir / "custom_templates.json"
        self._ensure_builtin_catalog_file()

    def _ensure_builtin_catalog_file(self) -> None:
        builtin_file = PRESETS_DIR / "builtin_presets.json"
        if not builtin_file.exists():
            builtin_file.write_text(json.dumps(BUILTIN_TEMPLATES, indent=2, ensure_ascii=False), encoding="utf-8")

    def _load_custom(self) -> list[dict[str, Any]]:
        if not self.custom_file.exists():
            return []
        try:
            return json.loads(self.custom_file.read_text(encoding="utf-8"))
        except Exception:
            return []

    def _save_custom(self, items: list[dict[str, Any]]) -> None:
        self.custom_file.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")

    def list_templates(self, category: str | None = None) -> list[dict[str, Any]]:
        by_id: dict[str, dict[str, Any]] = {t["id"]: dict(t) for t in BUILTIN_TEMPLATES}
        for custom in self._load_custom():
            by_id[custom["id"]] = custom
        items = list(by_id.values())
        if category:
            items = [t for t in items if t.get("category") == category]
        return items

    def get(self, template_id: str) -> dict[str, Any]:
        for t in self.list_templates():
            if t["id"] == template_id:
                return json.loads(json.dumps(t))
        raise KeyError(f"Template '{template_id}' not found.")

    def save_template(
        self,
        template_id: str,
        name: str,
        category: str,
        editable_params: dict[str, Any],
        description: str = "",
    ) -> dict[str, Any]:
        customs = [t for t in self._load_custom() if t["id"] != template_id]
        entry = {
            "id": template_id,
            "name": name,
            "category": category,
            "description": description,
            "editable_params": editable_params,
            "builtin": False,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        customs.append(entry)
        self._save_custom(customs)
        return entry

    def update_template_params(self, template_id: str, overrides: dict[str, Any]) -> dict[str, Any]:
        tpl = self.get(template_id)
        merged = dict(tpl.get("editable_params", {}))
        merged.update(overrides)
        return self.save_template(
            template_id=tpl["id"],
            name=tpl["name"],
            category=tpl["category"],
            editable_params=merged,
            description=tpl.get("description", ""),
        )

    def delete_template(self, template_id: str) -> bool:
        customs = self._load_custom()
        remaining = [t for t in customs if t["id"] != template_id]
        if len(remaining) == len(customs):
            return False
        self._save_custom(remaining)
        return True
