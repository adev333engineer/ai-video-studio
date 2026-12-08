"""Gameplay Editing Skill: narrative gameplay assembly, climax detection, HUD/impact MG, VFX & SFX sync."""

from __future__ import annotations

from typing import Any

from ..ai.analyzer import analyze_media_content, detect_highlights
from ..core.models import TimelineMarker
from .base import BaseEditingSkill, SkillContext, SkillResult


class GameplayEditingSkill(BaseEditingSkill):
    skill_id = "gameplay_editing"
    name = "Gameplay Editing Pro"
    category = "gameplay"
    version = "1.0.0"
    description = (
        "Builds narrative gameplay edits (Hook -> Buildup -> Climax -> Victory Payoff) with dead-air removal, "
        "dynamic zooms, camera shake, impact flashes, esports HUD/killfeed motion graphics, and synced SFX."
    )
    adapted_from = ["BusyBee3333/viral-video-edit-skills", "WyattBlue/auto-editor", "MakeMyClip/editor"]
    capabilities = [
        "gameplay_moment_classification",
        "narrative_arc_assembly",
        "dead_air_removal",
        "dynamic_zoom_and_camera_shake",
        "gameplay_hud_and_killfeed_motion_graphics",
        "synchronized_impact_sfx",
        "animated_intro_outro",
    ]
    default_params = {
        "asset_id": None,
        "max_moments": 3,
        "moment_duration": 8.0,
        "color_preset": "gaming_hdr",
        "remove_dead_air": True,
        "add_impact_title": True,
        "impact_text": "PERFECT TIMING",
        "add_kill_notification": True,
        "add_victory_banner": True,
        "add_sfx": True,
        "add_intro_outro": False,
        "transition_type": "slideleft",
    }

    def execute(self, ctx: SkillContext, **params: Any) -> SkillResult:
        cfg = {**self.default_params, **params}
        ctrl = ctx.controller

        # Resolve target gameplay asset
        aid = cfg["asset_id"]
        if not aid:
            videos = sorted(
                [a for a in ctrl.project.assets.values() if a.media_type == "video"],
                key=lambda a: (a.category == "gameplay", a.duration),
                reverse=True,
            )
            if not videos:
                return SkillResult(self.skill_id, False, "No video asset available in project.", error="No video assets")
            aid = videos[0].id

        asset = ctrl.project.assets[aid]
        if not asset.analysis.get("highlights"):
            analysis = analyze_media_content(asset, highlight_duration=float(cfg["moment_duration"]))
            asset.analysis.update(analysis)
            asset.category = "gameplay"

        highlights = asset.analysis.get("highlights") or detect_highlights(
            asset.path,
            duration=asset.duration,
            clip_duration=min(float(cfg["moment_duration"]), max(3.0, asset.duration * 0.45)),
            max_highlights=int(cfg["max_moments"]),
        )
        if not highlights:
            highlights = [{"rank": 1, "start": 0.0, "end": asset.duration, "score": 0.7, "audio_peak": 0.6, "motion_peak": 0.6, "reason": "full clip"}]

        # Sort selected moments chronologically to preserve match narrative continuity!
        selected = sorted(highlights[: int(cfg["max_moments"])], key=lambda h: h["start"])
        classified: list[dict[str, Any]] = []
        v1 = ctrl.engine.ensure_track("video", "v1")

        # Assemble narrative sequence on V1 if V1 is empty or rebuild requested
        assembled_clips: list[dict[str, Any]] = []
        if not v1.clips or cfg.get("rebuild_timeline", False):
            if cfg.get("rebuild_timeline", False):
                for existing in list(v1.clips):
                    ctrl.delete_clip(existing.id, ripple=False, source="agent")
            cursor = 0.0
            for idx, hl in enumerate(selected):
                role = (
                    "climax_play"
                    if hl["score"] == max(x["score"] for x in selected)
                    else ("victory_payoff" if idx == len(selected) - 1 else "tension_buildup")
                )
                clip = ctrl.add_clip(
                    asset_id=aid,
                    track_id="v1",
                    timeline_start=cursor,
                    source_start=float(hl["start"]),
                    source_end=float(hl["end"]),
                    name=f"{asset.name} [{role}]",
                )
                cid = clip["id"]
                ctrl.apply_color_grade(cid, preset=str(cfg["color_preset"]))
                if asset.has_audio:
                    ctrl.adjust_audio(cid, denoise=False, normalize=False, fade_in=0.1, fade_out=0.15)
                if idx > 0:
                    ctrl.add_transition(cid, transition_type=str(cfg["transition_type"]), duration=0.35)
                    if cfg["add_sfx"]:
                        ctrl.add_sfx("whoosh", timeline_start=max(0.0, cursor - 0.15), volume=0.55)
                if role == "climax_play":
                    ctrl.set_animation(cid, "punch_in", intensity=0.10)
                classified.append({**hl, "role": role, "clip_id": cid, "timeline_start": cursor, "timeline_end": cursor + clip["duration"]})
                assembled_clips.append(clip)
                cursor += clip["duration"]
        else:
            # Enhance existing clips on V1 without destroying user's exact cuts
            for idx, c in enumerate(v1.clips):
                if c.clip_type != "video":
                    continue
                ctrl.apply_color_grade(c.id, preset=str(cfg["color_preset"]))
                if idx > 0 and c.transition_in.type == "none":
                    ctrl.add_transition(c.id, transition_type=str(cfg["transition_type"]), duration=0.35)
                    if cfg["add_sfx"]:
                        ctrl.add_sfx("whoosh", timeline_start=max(0.0, c.timeline_start - 0.15), volume=0.5)
                role = "climax_play" if idx == 0 else ("victory_payoff" if idx == len(v1.clips) - 1 else "action")
                classified.append({"role": role, "clip_id": c.id, "timeline_start": c.timeline_start, "timeline_end": c.timeline_end, "score": 0.85})
                assembled_clips.append(c.model_dump())

        if cfg["remove_dead_air"] and asset.has_audio:
            sil_res = ctrl.remove_silences(noise_db=-36.0, min_duration=0.85)
        else:
            sil_res = {"removed_ranges": 0, "removed_seconds": 0.0}

        # Sync Motion Graphics + Impact VFX + SFX onto key narrative moments
        mg_created: list[dict[str, Any]] = []
        v1_now = [c for c in ctrl.engine.get_track("v1").clips if c.clip_type == "video"]
        if v1_now:
            climax_clip = v1_now[0]
            climax_t = round(climax_clip.timeline_start + min(1.0, climax_clip.duration * 0.25), 3)

            if cfg["add_impact_title"]:
                imp_res = ctrl.add_impact_moment(
                    text=str(cfg["impact_text"]),
                    subtitle_text="JUGADA DESTACADA",
                    timeline_start=climax_t,
                    duration=min(2.2, max(1.0, climax_clip.duration * 0.55)),
                    clip_id=climax_clip.id,
                    accent_color="#FACC15",
                    particles=True,
                    camera_shake=True,
                    impact_flash=True,
                    sfx="impact_boom" if cfg["add_sfx"] else None,
                )
                mg_created.append(imp_res)

            if cfg["add_kill_notification"]:
                kf_t = round(climax_clip.timeline_start + min(0.4, climax_clip.duration * 0.1), 3)
                kf = ctrl.create_motion_graphic(
                    graphic_type="kill_notification",
                    title=str(cfg.get("kill_title", "ELIMINACIÓN CLUTCH")),
                    subtitle=str(cfg.get("kill_subtitle", "HEADSHOT · +100")),
                    timeline_start=kf_t,
                    duration=min(2.6, climax_clip.duration),
                    position="top_right",
                    accent_color="#F97316",
                    sfx="hitmarker" if cfg["add_sfx"] else None,
                )
                mg_created.append(kf)

            if cfg["add_victory_banner"] and ctrl.project.total_duration > 3.0:
                last_c = v1_now[-1]
                vb_dur = min(2.8, max(1.2, last_c.duration * 0.45))
                vb_t = round(max(0.0, last_c.timeline_end - vb_dur), 3)
                vb = ctrl.create_motion_graphic(
                    graphic_type="victory_banner",
                    title=str(cfg.get("victory_title", "¡VICTORIA!")),
                    subtitle=str(cfg.get("victory_subtitle", "GG · AI VIDEO STUDIO")),
                    timeline_start=vb_t,
                    duration=vb_dur,
                    position="top",
                    accent_color="#FACC15",
                    particles=True,
                    sfx="victory_chime" if cfg["add_sfx"] else None,
                )
                mg_created.append(vb)

        if cfg["add_intro_outro"]:
            ctrl.create_motion_graphic(
                graphic_type="cinematic_intro",
                title=ctrl.project.name,
                subtitle="GAMEPLAY HIGHLIGHTS",
                timeline_start=0.0,
                duration=2.4,
                track_id="ov1",
                sfx="whoosh" if cfg["add_sfx"] else None,
            )

        # Record narrative markers
        for item in classified:
            ctrl.engine.add_marker(
                TimelineMarker(
                    time=item["timeline_start"],
                    end_time=item["timeline_end"],
                    label=f"Gameplay: {item['role']}",
                    marker_type="highlight",
                    score=float(item.get("score", 0.8)),
                    color="#F97316",
                )
            )

        ctx.shared_state["gameplay_narrative"] = classified
        ctx.shared_state.setdefault("artifacts", {})["gameplay_motion_graphics"] = len(mg_created)

        return SkillResult(
            skill_id=self.skill_id,
            ok=True,
            summary=(
                f"Assembled narrative gameplay edit ({len(v1_now)} video segments, {len(mg_created)} animated motion graphics, "
                f"{sil_res.get('removed_seconds', 0):.1f}s dead air trimmed)."
            ),
            details={
                "asset_id": aid,
                "narrative_segments": classified,
                "silences_removed": sil_res,
                "motion_graphics_added": len(mg_created),
                "total_duration": ctrl.project.total_duration,
            },
        )
