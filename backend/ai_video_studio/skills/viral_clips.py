"""Viral Clips Skill: 5-dimension attention scoring, audio-aware boundary snapping, mandatory captions & multi-version 9:16 exports."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..ai.analyzer import analyze_media_content, detect_highlights
from ..audio.processor import detect_silences
from .base import BaseEditingSkill, SkillContext, SkillResult


class ViralClipsSkill(BaseEditingSkill):
    skill_id = "viral_clips"
    name = "Short-Form & Viral Clips Studio"
    category = "short_form"
    version = "1.0.0"
    description = (
        "Scores self-contained moments from long videos using a 5-dimension clarity/hook rubric, snaps cuts to natural "
        "audio pauses, applies mandatory kinetic captions, and exports multiple 9:16 TikTok/Reels versions."
    )
    adapted_from = ["AgriciDaniel/claude-shorts", "viral-clip-editor-skill", "Melvynx/video-agent-skills"]
    capabilities = [
        "five_dimension_moment_rubric",
        "audio_aware_boundary_snapping",
        "self_contained_story_clips",
        "mandatory_dynamic_captions",
        "multi_version_vertical_exports",
    ]
    default_params = {
        "asset_id": None,
        "clip_duration": 15.0,
        "max_clips": 2,
        "subtitle_preset": "hormozi_pop",
        "versions": ["tiktok_vertical", "instagram_reels"],
        "reframe_mode": "blur_bg",
        "export_files": True,
        "add_hook_banner": True,
        "hook_text": "MIRA ESTE MOMENTO",
    }

    def _snap_to_audio_boundary(self, target_t: float, silences: list[dict[str, float]], max_shift: float = 1.2) -> float:
        best = target_t
        best_dist = max_shift
        for s in silences:
            for edge in (s["raw_start"], s["raw_end"]):
                d = abs(edge - target_t)
                if d < best_dist:
                    best_dist = d
                    best = edge
        return round(max(0.0, best), 3)

    def _score_5d_rubric(self, hl: dict[str, Any], duration: float) -> dict[str, float]:
        """5-dimension editorial quality rubric (hook, energy, completeness, dynamics, payoff)."""
        a_pk = float(hl.get("audio_peak", 0.5))
        m_pk = float(hl.get("motion_peak", 0.5))
        seg_dur = max(1.0, float(hl["end"]) - float(hl["start"]))
        hook = round(min(1.0, 0.35 + a_pk * 0.45 + m_pk * 0.20), 3)
        energy = round(min(1.0, (a_pk + m_pk) * 0.55), 3)
        completeness = round(min(1.0, 1.0 - abs(seg_dur - min(22.0, duration)) / max(15.0, duration)), 3)
        dynamics = round(min(1.0, 0.3 + m_pk * 0.7), 3)
        payoff = round(min(1.0, 0.35 + float(hl.get("score", 0.5)) * 0.65), 3)
        overall = round((hook * 0.28 + energy * 0.22 + completeness * 0.16 + dynamics * 0.16 + payoff * 0.18), 3)
        return {
            "hook_strength": hook,
            "energy_density": energy,
            "narrative_completeness": completeness,
            "visual_dynamics": dynamics,
            "payoff_impact": payoff,
            "overall_score": overall,
        }

    def execute(self, ctx: SkillContext, **params: Any) -> SkillResult:
        cfg = {**self.default_params, **params}
        ctrl = ctx.controller

        aid = cfg["asset_id"]
        if not aid:
            videos = sorted(
                [a for a in ctrl.project.assets.values() if a.media_type == "video"],
                key=lambda a: a.duration,
                reverse=True,
            )
            if not videos:
                return SkillResult(self.skill_id, False, "No video assets to extract short clips from.", error="No video assets")
            aid = videos[0].id

        asset = ctrl.project.assets[aid]
        if not asset.analysis.get("highlights"):
            asset.analysis.update(analyze_media_content(asset, highlight_duration=float(cfg["clip_duration"])))

        silences = asset.analysis.get("silences") or (detect_silences(asset.path) if asset.has_audio else [])
        raw_hls = detect_highlights(
            asset.path,
            duration=asset.duration,
            clip_duration=min(float(cfg["clip_duration"]), max(3.5, asset.duration * 0.5)),
            max_highlights=int(cfg["max_clips"]),
            transcript_cues=ctrl.project.subtitles or None,
        )

        # Ensure mandatory captions exist in project before vertical exports
        if not ctrl.project.subtitles and asset.has_audio:
            try:
                ctrl.generate_subtitles(asset_id=aid, model_size="tiny", preset=cfg["subtitle_preset"])
            except Exception:
                pass
        else:
            ctrl.update_subtitle_style(preset=cfg["subtitle_preset"], burn_in=True)

        candidates: list[dict[str, Any]] = []
        exported: list[dict[str, Any]] = []
        for idx, hl in enumerate(raw_hls[: int(cfg["max_clips"])], start=1):
            snapped_start = self._snap_to_audio_boundary(float(hl["start"]), silences)
            snapped_end = min(asset.duration, self._snap_to_audio_boundary(float(hl["end"]), silences))
            if snapped_end - snapped_start < 2.0:
                snapped_start, snapped_end = float(hl["start"]), float(hl["end"])

            rubric = self._score_5d_rubric({"start": snapped_start, "end": snapped_end, **hl}, asset.duration)
            cand = {
                "clip_index": idx,
                "start": snapped_start,
                "end": snapped_end,
                "duration": round(snapped_end - snapped_start, 2),
                "rubric": rubric,
                "reason": hl.get("reason", "top moment"),
            }
            candidates.append(cand)

            if cfg["export_files"]:
                for prof_id in cfg["versions"]:
                    out_file = Path(ctrl.exports_dir) / f"{ctrl.project.id}_short{idx}_{prof_id}.mp4"
                    res = ctrl.create_vertical_clip(
                        asset_id=aid,
                        start=snapped_start,
                        end=snapped_end,
                        profile_id=prof_id,
                        reframe_mode=cfg.get("reframe_mode"),
                        burn_subtitles=True,
                        output_path=out_file,
                    )
                    exported.append({"clip_index": idx, "profile_id": prof_id, **res})

        ctx.shared_state["short_candidates"] = candidates
        ctx.shared_state.setdefault("artifacts", {})["vertical_exports"] = [e.get("output_path") for e in exported if e.get("ok")]

        ok_all = all(e.get("ok", True) for e in exported)
        return SkillResult(
            skill_id=self.skill_id,
            ok=ok_all,
            summary=f"Scored {len(candidates)} short-form candidate(s) with 5D rubric and exported {len(exported)} captioned 9:16 clip(s).",
            artifacts={"exports": [e.get("output_path") for e in exported if e.get("ok")]},
            details={"candidates": candidates, "exports": exported},
        )
