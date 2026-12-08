"""Cinematic Editing Skill: beat-sync, film grading, anamorphic letterbox, speed ramping, bloom & Ken Burns."""

from __future__ import annotations

from typing import Any

from ..core.models import TimelineMarker
from ..motion.sfx import detect_audio_beats
from .base import BaseEditingSkill, SkillContext, SkillResult


class CinematicEditingSkill(BaseEditingSkill):
    skill_id = "cinematic_editing"
    name = "Cinematic Editing & Speed Ramping"
    category = "cinematic"
    version = "1.0.0"
    description = (
        "Transforms clips with blockbuster color grading, 2.39:1 anamorphic bars, musical beat-sync detection, "
        "3-stage speed ramping (fast -> slow-mo climax -> fast), bloom lighting, vignette, film grain, and smooth drifts."
    )
    adapted_from = ["myceldigital/remotion-claude-skill", "BusyBee3333/viral-video-edit-skills"]
    capabilities = [
        "cinematic_color_grading",
        "anamorphic_letterbox_bars",
        "speed_ramping_with_synced_audio",
        "musical_beat_detection_and_sync",
        "bloom_vignette_film_grain",
        "smooth_ken_burns_motion",
    ]
    default_params = {
        "color_preset": "cinematic_teal_orange",
        "letterbox": True,
        "add_vignette": True,
        "add_grain": True,
        "add_bloom": True,
        "apply_speed_ramp": True,
        "slowmo_speed": 0.55,
        "fast_speed": 1.35,
        "beat_sync_title": None,
        "transition_type": "fadeblack",
    }

    def execute(self, ctx: SkillContext, **params: Any) -> SkillResult:
        cfg = {**self.default_params, **params}
        ctrl = ctx.controller

        v1 = ctrl.engine.ensure_track("video", "v1")
        if not v1.clips:
            vids = [a for a in ctrl.project.assets.values() if a.media_type == "video"]
            if not vids:
                return SkillResult(self.skill_id, False, "No video clips to stylize.", error="No video clips")
            ctrl.add_clip(asset_id=vids[0].id, track_id="v1")
            v1 = ctrl.engine.get_track("v1")

        # 1. Detect musical beats on background audio or main video
        music_assets = [a for a in ctrl.project.assets.values() if a.media_type == "audio"]
        beat_source = music_assets[0].path if music_assets else None
        if not beat_source:
            voiced = [a for a in ctrl.project.assets.values() if a.has_audio]
            beat_source = voiced[0].path if voiced else None

        beat_info = detect_audio_beats(beat_source) if beat_source else {"bpm": 120.0, "beats": [], "beat_count": 0}
        for bt in beat_info.get("beats", [])[:25]:
            if bt <= ctrl.project.total_duration:
                ctrl.engine.add_marker(TimelineMarker(time=bt, label="Beat", marker_type="note", color="#A855F7"))

        # 2. Apply true 3-part speed ramp (fast -> slow-mo climax -> fast) on the first long video clip
        ramped_clips: list[str] = []
        if cfg["apply_speed_ramp"]:
            target = next((c for c in v1.clips if c.clip_type == "video" and c.duration >= 3.5), None)
            if target:
                t1 = round(target.timeline_start + target.duration * 0.30, 3)
                t2 = round(target.timeline_start + target.duration * 0.68, 3)
                sp1 = ctrl.split_clip(target.id, t1)
                mid_id = sp1["right_clip"]["id"]
                sp2 = ctrl.split_clip(mid_id, t2)
                tail_id = sp2["right_clip"]["id"]

                ctrl.set_clip_speed(target.id, float(cfg["fast_speed"]))
                ctrl.set_clip_speed(mid_id, float(cfg["slowmo_speed"]))
                ctrl.set_clip_speed(tail_id, float(cfg["fast_speed"]))
                # Re-pack cleanly so no gaps/overlaps appear after speed changes
                ctrl.merge_clips([c.id for c in ctrl.engine.get_track("v1").clips], gap=0.0)
                ramped_clips = [target.id, mid_id, tail_id]

        # 3. Apply cinematic grading, lighting bloom, anamorphic bars, grain, vignette & smooth camera motion
        styled_count = 0
        for idx, clip in enumerate(list(ctrl.engine.get_track("v1").clips)):
            if clip.clip_type not in ("video", "image"):
                continue
            ctrl.apply_color_grade(clip.id, preset=str(cfg["color_preset"]))
            if cfg["add_bloom"]:
                ctrl.apply_effect(clip.id, "bloom_glow", intensity=0.45)
            if cfg["add_vignette"]:
                ctrl.apply_effect(clip.id, "vignette", intensity=0.42)
            if cfg["add_grain"]:
                ctrl.apply_effect(clip.id, "grain", intensity=0.22)
            if cfg["letterbox"]:
                ctrl.apply_effect(clip.id, "cinematic_bars", intensity=0.45)
            if clip.animation.type == "none":
                ctrl.set_animation(clip.id, "zoom_in" if idx % 2 == 0 else "ken_burns", intensity=0.09)
            if idx > 0 and clip.transition_in.type == "none" and clip.id not in ramped_clips:
                ctrl.add_transition(clip.id, transition_type=str(cfg["transition_type"]), duration=0.55)
            styled_count += 1

        # 4. Optional beat-synced kinetic title
        if cfg.get("beat_sync_title"):
            ctrl.create_motion_graphic(
                graphic_type="beat_pulse_text",
                title=str(cfg["beat_sync_title"]),
                timeline_start=0.5,
                duration=min(3.5, max(1.5, ctrl.project.total_duration - 0.5)),
                position="center",
                accent_color="#38BDF8",
                params={"bpm": beat_info.get("bpm") or 120.0, "beats": beat_info.get("beats", [])[:16]},
            )

        ctx.shared_state["beat_info"] = beat_info
        return SkillResult(
            skill_id=self.skill_id,
            ok=True,
            summary=(
                f"Applied cinematic grade '{cfg['color_preset']}' to {styled_count} clip(s), "
                f"speed-ramped {len(ramped_clips)} segments, detected {beat_info.get('beat_count', 0)} beats ({beat_info.get('bpm', 0)} BPM)."
            ),
            details={"styled_clips": styled_count, "ramped_clips": ramped_clips, "beat_info": beat_info},
        )
