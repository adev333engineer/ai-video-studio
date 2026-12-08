"""Advanced Subtitles Skill: creator templates, word-level bounce, keyword emphasis, smart wrapping & safe zones."""

from __future__ import annotations

from typing import Any

from ..core.models import SubtitleCue, SubtitleWord
from ..video.subtitles import SUBTITLE_PRESETS
from .base import BaseEditingSkill, SkillContext, SkillResult


class AdvancedSubtitlesSkill(BaseEditingSkill):
    skill_id = "advanced_subtitles"
    name = "Advanced Kinetic Subtitles"
    category = "subtitles"
    version = "1.0.0"
    description = (
        "Generates, optimizes, and styles high-retention subtitles with 9 creator templates (Hormozi Pop, Gaming Neon, "
        "MrBeast Impact, Iman Clean, TikTok Bold, Karaoke, YouTube Clean), automatic power-word emphasis, word-bounce "
        "ASS animations, smart line wrapping, and platform-aware safe zones."
    )
    adapted_from = ["francozanardi/pycaps", "AgriciDaniel/claude-shorts", "Jakeschincariol/master-skills"]
    capabilities = [
        "word_level_sync_and_reflow",
        "nine_creator_subtitle_templates",
        "spring_bounce_ass_animation",
        "automatic_keyword_emphasis",
        "safe_zone_auto_positioning",
        "srt_vtt_ass_export",
    ]
    default_params = {
        "preset": "hormozi_pop",
        "asset_id": None,
        "language": None,
        "model_size": "tiny",
        "max_words_per_cue": 4,
        "keyword_emphasis": True,
        "bounce_animation": True,
        "emphasis_color": None,
        "highlight_color": None,
        "burn_in": True,
        "export_formats": ["srt", "ass"],
    }

    def _reflow_cues(self, cues: list[SubtitleCue], max_words: int) -> list[SubtitleCue]:
        """Split overly long cues cleanly into punchy short-form blocks while preserving word timestamps."""
        out: list[SubtitleCue] = []
        limit = max(1, int(max_words))
        for cue in sorted(cues, key=lambda c: c.start):
            if cue.words:
                words = cue.words
            else:
                tokens = cue.text.strip().split()
                if not tokens:
                    continue
                step = (cue.end - cue.start) / len(tokens)
                words = [
                    SubtitleWord(
                        word=tok,
                        start=round(cue.start + i * step, 3),
                        end=round(cue.start + (i + 1) * step, 3),
                        probability=1.0,
                    )
                    for i, tok in enumerate(tokens)
                ]
            for i in range(0, len(words), limit):
                chunk = words[i : i + limit]
                out.append(
                    SubtitleCue(
                        start=chunk[0].start,
                        end=max(chunk[0].start + 0.15, chunk[-1].end),
                        text=" ".join(w.word for w in chunk),
                        words=chunk,
                    )
                )
        return out

    def execute(self, ctx: SkillContext, **params: Any) -> SkillResult:
        cfg = {**self.default_params, **params}
        ctrl = ctx.controller
        preset = str(cfg["preset"])
        if preset not in SUBTITLE_PRESETS:
            preset = "hormozi_pop"

        # Transcribe if timeline has no subtitles yet
        if not ctrl.project.subtitles:
            has_audio = any(a.has_audio for a in ctrl.project.assets.values())
            if has_audio:
                ctrl.generate_subtitles(
                    asset_id=cfg["asset_id"],
                    language=cfg["language"],
                    model_size=str(cfg["model_size"]),
                    preset=preset,  # type: ignore[arg-type]
                )

        # Intelligent safe-zone margin based on project orientation
        is_vertical = ctrl.project.settings.height > ctrl.project.settings.width
        is_square = ctrl.project.settings.width == ctrl.project.settings.height
        safe_margin = 340 if is_vertical else (110 if is_square else 64)
        max_words = int(cfg["max_words_per_cue"]) if is_vertical else max(5, int(cfg["max_words_per_cue"]))

        if ctrl.project.subtitles:
            reflowed = self._reflow_cues(ctrl.project.subtitles, max_words=max_words)
            ctrl.engine.set_subtitles(reflowed, replace=True, source="agent")

        style_overrides: dict[str, Any] = {
            "preset": preset,
            "margin_v": safe_margin,
            "max_words_per_line": min(max_words, 4 if is_vertical else 7),
            "burn_in": bool(cfg["burn_in"]),
            "keyword_emphasis": bool(cfg["keyword_emphasis"]),
            "bounce_animation": bool(cfg["bounce_animation"]),
        }
        if cfg.get("emphasis_color"):
            style_overrides["emphasis_color"] = cfg["emphasis_color"]
        if cfg.get("highlight_color"):
            style_overrides["highlight_color"] = cfg["highlight_color"]

        ctrl.update_subtitle_style(**style_overrides)

        exported_files: dict[str, str] = {}
        if ctrl.project.subtitles:
            for fmt in cfg.get("export_formats", []):
                res = ctrl.export_subtitles(format=fmt)
                exported_files[fmt] = res["path"]

        ctx.shared_state.setdefault("artifacts", {})["subtitle_files"] = exported_files
        return SkillResult(
            skill_id=self.skill_id,
            ok=True,
            summary=f"Styled {len(ctrl.project.subtitles)} subtitle cue(s) with preset '{preset}' (safe margin_v={safe_margin}px).",
            artifacts=exported_files,
            details={
                "preset": preset,
                "cue_count": len(ctrl.project.subtitles),
                "safe_margin_v": safe_margin,
                "exported_files": exported_files,
            },
        )
