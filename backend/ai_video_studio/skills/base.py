"""Base skill contract, dynamic SkillRegistry, and intelligent multi-skill SkillOrchestrator."""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ..automation.sdk import StudioController


@dataclass
class SkillContext:
    """Shared execution context allowing multiple skills to collaborate over one timeline."""

    controller: StudioController
    shared_state: dict[str, Any] = field(default_factory=dict)


@dataclass
class SkillResult:
    skill_id: str
    ok: bool
    summary: str
    elapsed_sec: float = 0.0
    artifacts: dict[str, Any] = field(default_factory=dict)
    details: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "skill_id": self.skill_id,
            "ok": self.ok,
            "summary": self.summary,
            "elapsed_sec": self.elapsed_sec,
            "artifacts": self.artifacts,
            "details": self.details,
            "warnings": self.warnings,
            "error": self.error,
        }


class BaseEditingSkill(ABC):
    """Abstract base class for every executable editing skill inside AI Video Studio."""

    skill_id: str = "base"
    name: str = "Base Skill"
    category: str = "general"
    version: str = "1.0.0"
    description: str = ""
    adapted_from: list[str] = []
    capabilities: list[str] = []
    default_params: dict[str, Any] = {}

    def describe(self) -> dict[str, Any]:
        return {
            "id": self.skill_id,
            "name": self.name,
            "category": self.category,
            "version": self.version,
            "description": self.description,
            "adapted_from": list(self.adapted_from),
            "capabilities": list(self.capabilities),
            "default_params": dict(self.default_params),
        }

    @abstractmethod
    def execute(self, ctx: SkillContext, **params: Any) -> SkillResult:
        """Execute the skill directly on ctx.controller."""


class SkillRegistry:
    """Dynamic plugin registry for registering, discovering, and invoking editing skills."""

    def __init__(self) -> None:
        self._skills: dict[str, BaseEditingSkill] = {}

    def register(self, skill: BaseEditingSkill) -> None:
        self._skills[skill.skill_id] = skill

    def unregister(self, skill_id: str) -> bool:
        return self._skills.pop(skill_id, None) is not None

    def get(self, skill_id: str) -> BaseEditingSkill:
        if skill_id not in self._skills:
            raise KeyError(f"Skill '{skill_id}' is not registered. Available: {list(self._skills.keys())}")
        return self._skills[skill_id]

    def list_skills(self) -> list[dict[str, Any]]:
        return [s.describe() for s in self._skills.values()]


class SkillOrchestrator:
    """Routes goals automatically to the right combination of skills and chains shared state."""

    def __init__(self, registry: SkillRegistry) -> None:
        self.registry = registry

    def select_skills_for_goal(self, goal: str, project_assets: list[dict[str, Any]] | None = None) -> list[str]:
        low = goal.lower()
        chosen: list[str] = []

        if any(k in low for k in ("gameplay", "partida", "juego", "clutch", "kill", "boss", "versus", "l4d2")):
            chosen.append("gameplay_editing")
        if any(k in low for k in ("youtube", "largo", "long", "tutorial", "documental", "capítul", "capitul", "b-roll", "storytelling")):
            chosen.append("youtube_longform")
        if any(k in low for k in ("cinemat", "película", "pelicula", "slow", "speed ramp", "cámara lenta", "beat", "ritmo", "color grading", "anamorf")):
            chosen.append("cinematic_editing")
        if any(k in low for k in ("viral", "tiktok", "reel", "short", "vertical", "9:16", "clips cortos")):
            chosen.append("viral_clips")
        if any(k in low for k in ("subtítul", "subtitul", "caption", "hormozi", "karaoke", "transcri")):
            chosen.append("advanced_subtitles")

        # Mandatory rule: TikTok/Reels/Viral Clips ALWAYS include advanced_subtitles
        if "viral_clips" in chosen and "advanced_subtitles" not in chosen:
            chosen.append("advanced_subtitles")

        if not chosen:
            # Infer from imported assets if prompt is generic
            cats = {a.get("category") for a in (project_assets or [])}
            if "gameplay" in cats:
                chosen = ["gameplay_editing", "advanced_subtitles"]
            else:
                chosen = ["youtube_longform", "advanced_subtitles"]

        return [sid for sid in chosen if sid in {s["id"] for s in self.registry.list_skills()}]

    def run_skill(self, controller: StudioController, skill_id: str, params: dict[str, Any] | None = None, shared_state: dict[str, Any] | None = None) -> dict[str, Any]:
        skill = self.registry.get(skill_id)
        ctx = SkillContext(controller=controller, shared_state=shared_state if shared_state is not None else {})
        t0 = time.perf_counter()
        try:
            res = skill.execute(ctx, **(params or {}))
            res.elapsed_sec = round(time.perf_counter() - t0, 3)
        except Exception as exc:
            res = SkillResult(
                skill_id=skill_id,
                ok=False,
                summary=f"Skill '{skill_id}' failed: {exc}",
                elapsed_sec=round(time.perf_counter() - t0, 3),
                error=str(exc),
            )
        controller.telemetry.record_skill_run(skill_id, res.elapsed_sec, res.ok, res.summary)
        return res.to_dict()

    def orchestrate(
        self,
        controller: StudioController,
        goal: str = "",
        skill_ids: list[str] | None = None,
        params_by_skill: dict[str, dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        assets_info = [a.model_dump() for a in controller.project.assets.values()]
        selected = skill_ids or self.select_skills_for_goal(goal, assets_info)
        shared: dict[str, Any] = {"goal": goal}
        results: list[dict[str, Any]] = []

        for sid in selected:
            sp = dict((params_by_skill or {}).get(sid, {}))
            res = self.run_skill(controller, sid, params=sp, shared_state=shared)
            results.append(res)

        return {
            "ok": all(r["ok"] for r in results),
            "goal": goal,
            "skills_executed": selected,
            "results": results,
            "shared_artifacts": shared.get("artifacts", {}),
        }
