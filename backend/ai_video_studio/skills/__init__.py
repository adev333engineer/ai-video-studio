"""Specialized Editing Skills ecosystem, Registry, and Multi-Skill Orchestrator."""

from .advanced_subtitles import AdvancedSubtitlesSkill
from .base import BaseEditingSkill, SkillContext, SkillOrchestrator, SkillRegistry, SkillResult
from .cinematic_editing import CinematicEditingSkill
from .gameplay_editing import GameplayEditingSkill
from .viral_clips import ViralClipsSkill
from .youtube_longform import YouTubeLongFormSkill


def create_default_registry() -> SkillRegistry:
    reg = SkillRegistry()
    reg.register(GameplayEditingSkill())
    reg.register(ViralClipsSkill())
    reg.register(YouTubeLongFormSkill())
    reg.register(CinematicEditingSkill())
    reg.register(AdvancedSubtitlesSkill())
    return reg


__all__ = [
    "AdvancedSubtitlesSkill",
    "BaseEditingSkill",
    "CinematicEditingSkill",
    "GameplayEditingSkill",
    "SkillContext",
    "SkillOrchestrator",
    "SkillRegistry",
    "SkillResult",
    "ViralClipsSkill",
    "YouTubeLongFormSkill",
    "create_default_registry",
]
