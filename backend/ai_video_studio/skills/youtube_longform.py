"""YouTube Long-Form Editing Skill: Cold Open hook, chapters, B-roll cutaways, ducked music, lower-thirds & CTA."""

from __future__ import annotations

from typing import Any

from ..ai.analyzer import analyze_media_content
from ..core.models import TimelineMarker
from .base import BaseEditingSkill, SkillContext, SkillResult


def _fmt_yt_chapter(sec: float) -> str:
    s = max(0, int(round(sec)))
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    return f"{h:d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


class YouTubeLongFormSkill(BaseEditingSkill):
    skill_id = "youtube_longform"
    name = "YouTube Long-Form Storytelling"
    category = "youtube"
    version = "1.0.0"
    description = (
        "Produces narrative YouTube videos with a Cold Open climax hook, animated studio intro, dead-air trimming, "
        "B-roll cutaways on V2, natural transitions, ambient music with -14 LUFS ducking, YouTube chapters, and CTA outro."
    )
    adapted_from = ["nateherkai/herk-edit-kit", "social-media-skills/video-editing-skill", "Jakeschincariol/master-skills"]
    capabilities = [
        "cold_open_climax_hook",
        "storytelling_chapter_organization",
        "automatic_youtube_timestamps",
        "broll_cutaway_insertion",
        "ambient_music_auto_ducking",
        "animated_lower_thirds_and_cta_outro",
    ]
    default_params = {
        "add_cold_open": True,
        "cold_open_duration": 3.0,
        "add_intro": True,
        "add_outro": True,
        "remove_dead_air": True,
        "insert_broll": True,
        "add_music_with_ducking": True,
        "music_volume": 0.20,
        "color_preset": "vibrant",
        "transition_type": "dissolve",
        "generate_subtitles": False,
    }

    def execute(self, ctx: SkillContext, **params: Any) -> SkillResult:
        cfg = {**self.default_params, **params}
        ctrl = ctx.controller

        # Ensure all assets are categorized
        for a in list(ctrl.project.assets.values()):
            if not a.analysis:
                a.analysis.update(analyze_media_content(a))
                a.category = a.analysis.get("recommended_category", a.category)

        videos = sorted(
            [a for a in ctrl.project.assets.values() if a.media_type == "video"],
            key=lambda a: (a.category != "broll", a.duration),
            reverse=True,
        )
        if not videos:
            return SkillResult(self.skill_id, False, "No video assets imported.", error="No video assets")

        main_videos = [v for v in videos if v.category != "broll"] or [videos[0]]
        broll_videos = [v for v in videos if v.id not in {m.id for m in main_videos}]
        music_assets = [a for a in ctrl.project.assets.values() if a.media_type == "audio"]

        v1 = ctrl.engine.ensure_track("video", "v1")
        chapters: list[dict[str, Any]] = []
        cursor = 0.0

        # Clear V1 if building fresh YouTube structure when empty
        if not v1.clips:
            # 1. Cold Open Hook (pull peak 3s teaser from best highlight!)
            if cfg["add_cold_open"]:
                primary = main_videos[0]
                hls = primary.analysis.get("highlights", [])
                hl_start = float(hls[0]["start"]) if hls else 0.0
                hook_dur = min(float(cfg["cold_open_duration"]), max(1.5, primary.duration * 0.25))
                hook_clip = ctrl.add_clip(
                    asset_id=primary.id,
                    track_id="v1",
                    timeline_start=cursor,
                    source_start=hl_start,
                    source_end=min(primary.duration, hl_start + hook_dur),
                    name="Cold Open Hook",
                )
                ctrl.apply_color_grade(hook_clip["id"], preset=str(cfg["color_preset"]))
                ctrl.add_sfx("riser", timeline_start=max(0.0, hook_dur - 1.2), volume=0.45)
                chapters.append({"time": cursor, "timestamp": _fmt_yt_chapter(cursor), "title": "Adelanto / Hook"})
                cursor += hook_clip["duration"]

            # 2. Animated Intro
            if cfg["add_intro"]:
                intro_mg = ctrl.create_motion_graphic(
                    graphic_type="cinematic_intro",
                    title=ctrl.project.name,
                    subtitle="Producción YouTube · AI Video Studio",
                    timeline_start=cursor,
                    duration=2.4,
                    track_id="v1",
                    sfx="whoosh",
                )
                chapters.append({"time": cursor, "timestamp": _fmt_yt_chapter(cursor), "title": "Intro"})
                cursor += float(intro_mg["clip"]["duration"])

            # 3. Main narrative clips + lower-thirds + natural transitions
            for idx, vid in enumerate(main_videos, start=1):
                c = ctrl.add_clip(asset_id=vid.id, track_id="v1", timeline_start=cursor, name=vid.name)
                ctrl.apply_color_grade(c["id"], preset=str(cfg["color_preset"]))
                if vid.has_audio:
                    ctrl.adjust_audio(c["id"], denoise=True, normalize=True, target_lufs=-14.0)
                if cursor > 0.1:
                    ctrl.add_transition(c["id"], transition_type=str(cfg["transition_type"]), duration=0.45)
                chap_title = f"Capítulo {idx}: {vid.name.rsplit('.', 1)[0]}"
                chapters.append({"time": cursor, "timestamp": _fmt_yt_chapter(cursor), "title": chap_title})
                ctrl.create_motion_graphic(
                    graphic_type="animated_lower_third",
                    title=chap_title,
                    subtitle=f"{_fmt_yt_chapter(cursor)} · {vid.category}",
                    timeline_start=cursor + 0.4,
                    duration=min(3.0, max(1.2, c["duration"] * 0.4)),
                    track_id="ov1",
                )
                cursor += c["duration"]

            # 4. B-Roll cutaway on V2
            if cfg["insert_broll"] and broll_videos and cursor > 4.0:
                br = broll_videos[0]
                br_start = round(cursor * 0.48, 2)
                br_dur = min(br.duration, 3.0)
                br_clip = ctrl.add_clip(
                    asset_id=br.id,
                    track_id="v2",
                    timeline_start=br_start,
                    source_start=0.0,
                    source_end=br_dur,
                    name=f"B-Roll: {br.name}",
                )
                ctrl.adjust_audio(br_clip["id"], muted=True)
                ctrl.set_transform(br_clip["id"], scale=0.42, x=320, y=-180)

            # 5. Cinematic CTA Outro
            if cfg["add_outro"]:
                chapters.append({"time": cursor, "timestamp": _fmt_yt_chapter(cursor), "title": "Cierre y Suscripción"})
                ctrl.create_motion_graphic(
                    graphic_type="cinematic_outro",
                    title="¡Gracias por ver!",
                    subtitle="SUSCRÍBETE PARA MÁS CONTENIDO",
                    timeline_start=cursor,
                    duration=2.6,
                    track_id="v1",
                    sfx="victory_chime",
                )

        if cfg["remove_dead_air"]:
            ctrl.remove_silences(noise_db=-36.0, min_duration=0.8)

        if cfg["add_music_with_ducking"] and music_assets:
            a2 = ctrl.engine.ensure_track("audio", "a2")
            if not a2.clips:
                ctrl.add_background_music(
                    asset_id=music_assets[0].id,
                    volume=float(cfg["music_volume"]),
                    duck_under_speech=True,
                )

        if cfg["generate_subtitles"]:
            try:
                ctrl.generate_subtitles(preset="youtube_clean", model_size="tiny")
            except Exception:
                pass

        # Save chapter markers on timeline + YouTube copy-paste block
        ctrl.engine.clear_markers("chapter")
        for ch in chapters:
            ctrl.engine.add_marker(
                TimelineMarker(time=ch["time"], label=ch["title"], marker_type="chapter", color="#6366F1")
            )
        yt_chapters_text = "\n".join(f"{ch['timestamp']} {ch['title']}" for ch in chapters)
        ctrl.project.metadata["youtube_chapters"] = chapters
        ctrl.project.metadata["youtube_chapters_text"] = yt_chapters_text

        ctx.shared_state["youtube_chapters"] = chapters
        return SkillResult(
            skill_id=self.skill_id,
            ok=True,
            summary=f"Structured YouTube long-form edit ({ctrl.project.total_duration:.1f}s) with {len(chapters)} chapters.",
            details={"chapters": chapters, "youtube_description_chapters": yt_chapters_text},
        )
