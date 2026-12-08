"""High-level programmatic automation API (StudioController) designed for Antigravity and scripts."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any, Callable

from ..ai.analyzer import (
    analyze_media_content,
    detect_highlights,
    detect_scenes,
    generate_edit_recommendations,
)
from ..ai.planner import NaturalLanguagePlanner
from ..ai.reframe import compute_smart_reframe_keyframes
from ..ai.transcriber import LocalTranscriber
from ..audio.processor import detect_silences, extract_waveform_peaks
from ..config import EXPORTS_DIR, PROJECTS_DIR, get_hardware_capabilities
from ..core.models import (
    AnimationSettings,
    ColorGrade,
    CropSettings,
    ExportProfile,
    MotionGraphicSpec,
    Project,
    SubtitleCue,
    SubtitlePreset,
    SubtitleStyle,
    TextOverlaySpec,
    TimelineMarker,
    TransformSettings,
    TransitionSpec,
    VisualEffect,
    create_default_project,
)
from ..core.project_manager import ProjectManager
from ..core.timeline_engine import TimelineEngine
from ..export.job_manager import ExportJob, JobManager
from ..export.profiles import ProfileManager
from ..motion.generators import MOTION_GRAPHIC_CATALOG, MotionGraphicsEngine
from ..motion.sfx import SFX_CATALOG, ProceduralSFXEngine, detect_audio_beats
from ..skills import SkillOrchestrator, create_default_registry
from ..telemetry.optimizer import TelemetryOptimizer
from ..templates.manager import TemplateManager
from ..video.graphics import generate_storyboard_sheet
from ..video.probe import (
    AUDIO_EXTS,
    IMAGE_EXTS,
    VIDEO_EXTS,
    extract_frame,
    probe_media,
    verify_export_integrity,
)
from ..video.renderer import RenderOptions, TimelineRenderer
from ..video.subtitles import export_ass, export_srt, export_vtt, get_subtitle_preset


class StudioController:
    """Unified, validated controller exposing every editing, AI, and export operation."""

    def __init__(
        self,
        project: Project | None = None,
        projects_dir: Path | None = None,
        exports_dir: Path | None = None,
        autosave_enabled: bool = True,
    ) -> None:
        self.projects_dir = projects_dir or PROJECTS_DIR
        self.exports_dir = exports_dir or EXPORTS_DIR
        self.exports_dir.mkdir(parents=True, exist_ok=True)
        self.project_manager = ProjectManager(self.projects_dir)
        self.profile_manager = ProfileManager(self.projects_dir / "_custom_profiles.json")
        self.renderer = TimelineRenderer()
        self.transcriber = LocalTranscriber(default_model="tiny")
        self.planner = NaturalLanguagePlanner()
        self.job_manager = JobManager(max_workers=2)
        self.motion_engine = MotionGraphicsEngine()
        self.sfx_engine = ProceduralSFXEngine()
        self.skill_registry = create_default_registry()
        self.skill_orchestrator = SkillOrchestrator(self.skill_registry)
        self.template_manager = TemplateManager()
        self.telemetry = TelemetryOptimizer()
        self.autosave_enabled = autosave_enabled
        self._change_count = 0

        self.engine = TimelineEngine(
            project=project or create_default_project(),
            on_change=self._on_timeline_change,
        )

    @property
    def project(self) -> Project:
        return self.engine.project

    def _on_timeline_change(self, project: Project, action: str) -> None:
        if action not in ("load_project",):
            try:
                self.telemetry.record_action(action, status="ok")
            except Exception:
                pass
        if not self.autosave_enabled or action in ("load_project",):
            return
        self._change_count += 1
        try:
            self.project_manager.save(project)
            if self._change_count % 3 == 0:
                self.project_manager.autosave(project)
        except Exception:
            pass

    def _thumb_dir(self) -> Path:
        d = self.project_manager.project_dir(self.project.id) / "thumbnails"
        d.mkdir(parents=True, exist_ok=True)
        return d

    # ------------------------------------------------------------------
    # Project & State Management
    # ------------------------------------------------------------------
    def new_project(
        self,
        name: str = "AI Video Studio Project",
        width: int = 1920,
        height: int = 1080,
        fps: float = 30.0,
        target_platform: str = "youtube",
    ) -> dict[str, Any]:
        proj = create_default_project(
            name=name,
            width=width,
            height=height,
            fps=fps,
            target_platform=target_platform,  # type: ignore[arg-type]
        )
        self.engine.load_project(proj, reset_history=True)
        path = self.project_manager.save(proj)
        self.project_manager.autosave(proj)
        return {"ok": True, "project_id": proj.id, "name": proj.name, "path": str(path)}

    def save_project(self, path: str | Path | None = None, create_autosave: bool = True) -> dict[str, Any]:
        saved = self.project_manager.save(self.project, Path(path) if path else None)
        autosave_path = self.project_manager.autosave(self.project) if create_autosave else None
        return {
            "ok": True,
            "project_id": self.project.id,
            "path": str(saved),
            "autosave_path": str(autosave_path) if autosave_path else None,
        }

    def load_project(self, project_id_or_path: str | Path) -> dict[str, Any]:
        proj = self.project_manager.load(project_id_or_path)
        self.engine.load_project(proj, reset_history=True)
        return {"ok": True, "project_id": proj.id, "name": proj.name, "total_duration": proj.total_duration}

    def recover_project(self, project_id: str) -> dict[str, Any]:
        proj, snap = self.project_manager.recover_latest(project_id)
        self.engine.load_project(proj, reset_history=True)
        return {
            "ok": True,
            "project_id": proj.id,
            "name": proj.name,
            "recovered_from": str(snap),
            "total_duration": proj.total_duration,
        }

    def list_projects(self) -> list[dict[str, Any]]:
        return self.project_manager.list_projects()

    def export_otio(self, output_path: str | Path | None = None) -> dict[str, Any]:
        out = self.project_manager.export_otio(self.project, Path(output_path) if output_path else None)
        return {"ok": True, "otio_path": str(out)}

    def update_project_settings(self, source: str = "agent", **kwargs: Any) -> dict[str, Any]:
        settings = self.engine.update_settings(source=source, **kwargs)
        return {"ok": True, "settings": settings.model_dump()}

    def undo(self, source: str = "agent") -> dict[str, Any]:
        return self.engine.undo(source=source)

    def redo(self, source: str = "agent") -> dict[str, Any]:
        return self.engine.redo(source=source)

    def inspect_timeline(self) -> dict[str, Any]:
        return self.engine.inspect_timeline()

    def get_full_project(self) -> dict[str, Any]:
        data = self.project.model_dump()
        data["history"] = self.engine.history_status
        return data

    def validate_timeline(self) -> dict[str, Any]:
        return self.engine.validate_timeline()

    def get_operation_log(self, limit: int = 50) -> list[dict[str, Any]]:
        return [e.model_dump() for e in self.project.operation_log[-limit:]]

    def get_hardware_info(self) -> dict[str, Any]:
        caps = get_hardware_capabilities()
        return {
            "ffmpeg_path": caps.ffmpeg_path,
            "ffprobe_path": caps.ffprobe_path,
            "nvenc_h264": caps.nvenc_h264,
            "nvenc_hevc": caps.nvenc_hevc,
            "cuda_whisper_available": caps.cuda_whisper_available,
            "cpu_count": caps.cpu_count,
        }

    # ------------------------------------------------------------------
    # Media Import & Smart Organization
    # ------------------------------------------------------------------
    def import_media(
        self,
        path: str | Path,
        add_to_timeline: bool = False,
        track_id: str | None = None,
        extract_waveform: bool = True,
        source: str = "agent",
    ) -> dict[str, Any]:
        asset = probe_media(path, thumbnail_dir=self._thumb_dir())
        if extract_waveform and (asset.has_audio or asset.media_type == "audio"):
            try:
                asset.waveform_peaks = extract_waveform_peaks(asset.path, num_buckets=160)
            except Exception:
                asset.waveform_peaks = []
        self.engine.register_asset(asset, source=source)

        clip_info = None
        if add_to_timeline:
            clip = self.engine.add_clip(asset_id=asset.id, track_id=track_id, source=source)
            clip_info = clip.model_dump()

        return {"ok": True, "asset": asset.model_dump(), "clip": clip_info}

    # Friendly alias matching user prompt examples
    import_video = import_media

    def import_folder(
        self,
        folder_path: str | Path,
        recursive: bool = False,
        auto_analyze: bool = False,
        source: str = "agent",
    ) -> dict[str, Any]:
        folder = Path(folder_path)
        if not folder.is_dir():
            raise FileNotFoundError(f"Folder not found: {folder}")
        supported = VIDEO_EXTS | AUDIO_EXTS | IMAGE_EXTS
        iterator = folder.rglob("*") if recursive else folder.glob("*")
        imported: list[dict[str, Any]] = []
        errors: list[dict[str, str]] = []

        for file in sorted(iterator):
            if not file.is_file() or file.suffix.lower() not in supported:
                continue
            try:
                res = self.import_media(file, add_to_timeline=False, source=source)
                aid = res["asset"]["id"]
                if auto_analyze:
                    self.analyze_asset(aid)
                imported.append(self.project.assets[aid].model_dump())
            except Exception as exc:
                errors.append({"file": str(file), "error": str(exc)})

        bins = self.organize_media()
        return {"ok": True, "imported_count": len(imported), "assets": imported, "bins": bins, "errors": errors}

    def remove_asset(self, asset_id: str, remove_clips: bool = False, source: str = "agent") -> dict[str, Any]:
        self.engine.remove_asset(asset_id, remove_clips=remove_clips, source=source)
        return {"ok": True, "removed_asset_id": asset_id}

    def organize_media(self) -> dict[str, list[dict[str, Any]]]:
        """Group imported assets into smart editorial bins by semantic category."""
        bins: dict[str, list[dict[str, Any]]] = {}
        for asset in self.project.assets.values():
            key = asset.category or asset.media_type
            bins.setdefault(key, []).append(
                {
                    "id": asset.id,
                    "name": asset.name,
                    "media_type": asset.media_type,
                    "duration": asset.duration,
                    "resolution": f"{asset.width}x{asset.height}" if asset.width else None,
                    "tags": asset.tags,
                }
            )
        return bins

    def extract_storyboard(
        self,
        asset_id_or_path: str,
        num_frames: int = 9,
        output_path: str | Path | None = None,
    ) -> dict[str, Any]:
        if asset_id_or_path in self.project.assets:
            asset = self.project.assets[asset_id_or_path]
            media_path = Path(asset.path)
            duration = asset.duration
            stem = asset.id
        else:
            media_path = Path(asset_id_or_path)
            probed = probe_media(media_path)
            duration = probed.duration
            stem = media_path.stem

        out = Path(output_path) if output_path else (self._thumb_dir() / f"storyboard_{stem}.png")
        saved = generate_storyboard_sheet(media_path, duration=duration, output_path=out, num_frames=num_frames)
        return {"ok": True, "storyboard_path": str(saved), "duration": duration}

    def extract_preview_frame(
        self,
        asset_id_or_path: str,
        timestamp: float,
        output_path: str | Path | None = None,
        width: int = 960,
    ) -> dict[str, Any]:
        if asset_id_or_path in self.project.assets:
            media_path = Path(self.project.assets[asset_id_or_path].path)
            stem = asset_id_or_path
        else:
            media_path = Path(asset_id_or_path)
            stem = media_path.stem
        out = Path(output_path) if output_path else (self._thumb_dir() / f"frame_{stem}_{int(timestamp*100)}.jpg")
        saved = extract_frame(media_path, timestamp=timestamp, output_path=out, width=width)
        return {"ok": True, "frame_path": str(saved), "timestamp": timestamp}

    # ------------------------------------------------------------------
    # Precision Timeline Editing
    # ------------------------------------------------------------------
    def add_track(self, name: str, track_type: str = "video", volume: float = 1.0, source: str = "agent") -> dict[str, Any]:
        tr = self.engine.add_track(name=name, track_type=track_type, volume=volume, source=source)  # type: ignore[arg-type]
        return tr.model_dump()

    def update_track(self, track_id: str, source: str = "agent", **kwargs: Any) -> dict[str, Any]:
        return self.engine.update_track(track_id, source=source, **kwargs).model_dump()

    def remove_track(self, track_id: str, source: str = "agent") -> dict[str, Any]:
        self.engine.remove_track(track_id, source=source)
        return {"ok": True, "removed_track_id": track_id}

    def add_clip(
        self,
        asset_id: str | None = None,
        track_id: str | None = None,
        timeline_start: float | None = None,
        source_start: float = 0.0,
        source_end: float | None = None,
        speed: float = 1.0,
        name: str | None = None,
        source: str = "agent",
    ) -> dict[str, Any]:
        clip = self.engine.add_clip(
            asset_id=asset_id,
            track_id=track_id,
            timeline_start=timeline_start,
            source_start=source_start,
            source_end=source_end,
            speed=speed,
            name=name,
            source=source,
        )
        return clip.model_dump()

    def update_clip(self, clip_id: str, source: str = "agent", **updates: Any) -> dict[str, Any]:
        return self.engine.update_clip(clip_id, source=source, **updates).model_dump()

    def trim_clip(
        self,
        clip_id: str,
        source_start: float | None = None,
        source_end: float | None = None,
        ripple: bool = False,
        source: str = "agent",
    ) -> dict[str, Any]:
        return self.engine.trim_clip(
            clip_id,
            source_start=source_start,
            source_end=source_end,
            ripple=ripple,
            source=source,
        ).model_dump()

    def cut_clip(
        self,
        clip_id: str,
        cut_start: float,
        cut_end: float,
        ripple: bool = True,
        source: str = "agent",
    ) -> dict[str, Any]:
        return self.engine.cut_clip(clip_id, cut_start=cut_start, cut_end=cut_end, ripple=ripple, source=source)

    def split_clip(self, clip_id: str, split_at_timeline: float, source: str = "agent") -> dict[str, Any]:
        left, right = self.engine.split_clip(clip_id, split_at_timeline=split_at_timeline, source=source)
        return {"ok": True, "left_clip": left.model_dump(), "right_clip": right.model_dump()}

    def merge_clips(
        self,
        clip_ids: list[str],
        gap: float = 0.0,
        transition_type: str = "none",
        transition_duration: float = 0.5,
        source: str = "agent",
    ) -> dict[str, Any]:
        tr = TransitionSpec(type=transition_type, duration=transition_duration)  # type: ignore[arg-type]
        merged = self.engine.merge_clips(clip_ids, gap=gap, transition=tr if transition_type != "none" else None, source=source)
        return {"ok": True, "clips": [c.model_dump() for c in merged]}

    def move_clip(
        self,
        clip_id: str,
        timeline_start: float,
        track_id: str | None = None,
        source: str = "agent",
    ) -> dict[str, Any]:
        return self.engine.move_clip(clip_id, timeline_start=timeline_start, track_id=track_id, source=source).model_dump()

    def delete_clip(self, clip_id: str, ripple: bool = False, source: str = "agent") -> dict[str, Any]:
        return self.engine.delete_clip(clip_id, ripple=ripple, source=source)

    def duplicate_clip(self, clip_id: str, timeline_start: float | None = None, source: str = "agent") -> dict[str, Any]:
        return self.engine.duplicate_clip(clip_id, timeline_start=timeline_start, source=source).model_dump()

    def reorder_clips(self, track_id: str, clip_ids: list[str], ripple_pack: bool = True, source: str = "agent") -> dict[str, Any]:
        clips = self.engine.reorder_track_clips(track_id, clip_ids, ripple_pack=ripple_pack, source=source)
        return {"ok": True, "clips": [c.model_dump() for c in clips]}

    def set_clip_speed(self, clip_id: str, speed: float, source: str = "agent") -> dict[str, Any]:
        return self.engine.update_clip(clip_id, source=source, speed=speed).model_dump()

    # ------------------------------------------------------------------
    # Color, Visual Effects, Transforms, Transitions & Graphics
    # ------------------------------------------------------------------
    def apply_color_grade(
        self,
        clip_id: str,
        brightness: float | None = None,
        contrast: float | None = None,
        saturation: float | None = None,
        gamma: float | None = None,
        hue: float | None = None,
        temperature: float | None = None,
        preset: str | None = None,
        source: str = "agent",
    ) -> dict[str, Any]:
        updates = {
            k: v
            for k, v in {
                "brightness": brightness,
                "contrast": contrast,
                "saturation": saturation,
                "gamma": gamma,
                "hue": hue,
                "temperature": temperature,
                "preset": preset,
            }.items()
            if v is not None
        }
        return self.engine.update_clip(clip_id, source=source, color_grade=updates).model_dump()

    def apply_effect(
        self,
        clip_id: str,
        effect_type: str,
        intensity: float = 0.5,
        params: dict[str, Any] | None = None,
        source: str = "agent",
    ) -> dict[str, Any]:
        fx = VisualEffect(type=effect_type, intensity=intensity, params=params or {})  # type: ignore[arg-type]
        return self.engine.add_effect(clip_id, fx, source=source).model_dump()

    def clear_effects(self, clip_id: str, source: str = "agent") -> dict[str, Any]:
        return self.engine.update_clip(clip_id, source=source, effects=[]).model_dump()

    def crop_video(
        self,
        clip_id: str,
        x: float = 0.0,
        y: float = 0.0,
        width: float = 1.0,
        height: float = 1.0,
        enabled: bool = True,
        source: str = "agent",
    ) -> dict[str, Any]:
        crop = CropSettings(enabled=enabled, x=x, y=y, width=width, height=height)
        return self.engine.update_clip(clip_id, source=source, crop=crop).model_dump()

    def set_transform(
        self,
        clip_id: str,
        scale: float | None = None,
        x: float | None = None,
        y: float | None = None,
        rotation: float | None = None,
        opacity: float | None = None,
        flip_h: bool | None = None,
        flip_v: bool | None = None,
        source: str = "agent",
    ) -> dict[str, Any]:
        updates = {
            k: v
            for k, v in {
                "scale": scale,
                "x": x,
                "y": y,
                "rotation": rotation,
                "opacity": opacity,
                "flip_h": flip_h,
                "flip_v": flip_v,
            }.items()
            if v is not None
        }
        return self.engine.update_clip(clip_id, source=source, transform=updates).model_dump()

    def set_animation(
        self,
        clip_id: str,
        animation_type: str,
        intensity: float = 0.15,
        keyframes: list[dict[str, float]] | None = None,
        source: str = "agent",
    ) -> dict[str, Any]:
        anim = AnimationSettings(
            type=animation_type,  # type: ignore[arg-type]
            intensity=intensity,
            keyframes=keyframes or [],
        )
        return self.engine.update_clip(clip_id, source=source, animation=anim).model_dump()

    def add_transition(
        self,
        clip_id: str,
        transition_type: str = "fade",
        duration: float = 0.5,
        edge: str = "in",
        source: str = "agent",
    ) -> dict[str, Any]:
        spec = TransitionSpec(type=transition_type, duration=duration)  # type: ignore[arg-type]
        if edge == "out":
            return self.engine.update_clip(clip_id, source=source, transition_out=spec).model_dump()
        return self.engine.update_clip(clip_id, source=source, transition_in=spec).model_dump()

    def add_text_overlay(
        self,
        text: str,
        timeline_start: float = 0.0,
        duration: float = 4.0,
        subtitle_text: str = "",
        style: str = "title",
        font_size: int = 64,
        color: str = "#FFFFFF",
        accent_color: str = "#6366F1",
        bg_color: str = "#0F172A",
        bg_opacity: float = 0.82,
        position: str = "center",
        x: float = 0.5,
        y: float = 0.5,
        track_id: str = "ov1",
        source: str = "agent",
    ) -> dict[str, Any]:
        spec = TextOverlaySpec(
            text=text,
            subtitle_text=subtitle_text,
            style=style,  # type: ignore[arg-type]
            font_size=font_size,
            color=color,
            accent_color=accent_color,
            bg_color=bg_color,
            bg_opacity=bg_opacity,
            position=position,  # type: ignore[arg-type]
            x=x,
            y=y,
        )
        clip = self.engine.add_text_overlay(spec, timeline_start=timeline_start, duration=duration, track_id=track_id, source=source)
        return clip.model_dump()

    def add_intro_outro(
        self,
        kind: str,
        title: str,
        subtitle: str = "",
        duration: float = 3.0,
        accent_color: str = "#6366F1",
        bg_color: str = "#0B1020",
        source: str = "agent",
    ) -> dict[str, Any]:
        clip = self.engine.add_intro_outro(
            kind=kind,
            title=title,
            subtitle=subtitle,
            duration=duration,
            accent_color=accent_color,
            bg_color=bg_color,
            source=source,
        )
        return clip.model_dump()

    # ------------------------------------------------------------------
    # Audio Operations
    # ------------------------------------------------------------------
    def adjust_audio(
        self,
        clip_id: str,
        volume: float | None = None,
        muted: bool | None = None,
        fade_in: float | None = None,
        fade_out: float | None = None,
        denoise: bool | None = None,
        denoise_strength: float | None = None,
        normalize: bool | None = None,
        target_lufs: float | None = None,
        sync_offset: float | None = None,
        duck_under_speech: bool | None = None,
        source: str = "agent",
    ) -> dict[str, Any]:
        updates = {
            k: v
            for k, v in {
                "volume": volume,
                "muted": muted,
                "fade_in": fade_in,
                "fade_out": fade_out,
                "denoise": denoise,
                "denoise_strength": denoise_strength,
                "normalize": normalize,
                "target_lufs": target_lufs,
                "sync_offset": sync_offset,
                "duck_under_speech": duck_under_speech,
            }.items()
            if v is not None
        }
        return self.engine.update_clip(clip_id, source=source, audio=updates).model_dump()

    def add_background_music(
        self,
        asset_id: str,
        timeline_start: float = 0.0,
        duration: float | None = None,
        volume: float = 0.25,
        fade_in: float = 1.0,
        fade_out: float = 1.5,
        duck_under_speech: bool = True,
        track_id: str = "a2",
        source: str = "agent",
    ) -> dict[str, Any]:
        asset = self.project.assets.get(asset_id)
        if asset is None:
            raise ValueError(f"Audio asset '{asset_id}' not found.")
        target_dur = duration or self.project.total_duration or asset.duration
        clip_end = min(asset.duration, max(0.5, target_dur))
        clip = self.engine.add_clip(
            asset_id=asset_id,
            track_id=track_id,
            timeline_start=timeline_start,
            source_start=0.0,
            source_end=clip_end,
            clip_type="audio",
            source=source,
        )
        updated = self.engine.update_clip(
            clip.id,
            source=source,
            audio={
                "volume": volume,
                "fade_in": min(fade_in, clip.duration * 0.4),
                "fade_out": min(fade_out, clip.duration * 0.4),
                "duck_under_speech": duck_under_speech,
            },
        )
        return updated.model_dump()

    def detect_silences_for_asset(
        self,
        asset_id: str,
        noise_db: float = -35.0,
        min_duration: float = 0.6,
        keep_padding: float = 0.12,
    ) -> dict[str, Any]:
        asset = self.project.assets.get(asset_id)
        if asset is None:
            raise ValueError(f"Asset '{asset_id}' not found.")
        intervals = detect_silences(asset.path, noise_db=noise_db, min_duration=min_duration, keep_padding=keep_padding)
        asset.analysis["silences"] = intervals
        return {"ok": True, "asset_id": asset_id, "count": len(intervals), "silences": intervals}

    def remove_silences(
        self,
        clip_id: str | None = None,
        noise_db: float = -35.0,
        min_duration: float = 0.6,
        keep_padding: float = 0.12,
        ripple: bool = True,
        source: str = "agent",
    ) -> dict[str, Any]:
        """Detect silence spans in target clip(s) on V1/A1 and excise them cleanly from the timeline."""
        if clip_id:
            _, c = self.engine.find_clip(clip_id)
            target_clips = [c]
        else:
            v1 = self.engine.ensure_track("video", "v1")
            target_clips = [c for c in v1.clips if c.asset_id and c.enabled]

        timeline_ranges: list[tuple[float, float]] = []
        for clip in target_clips:
            asset = self.project.assets.get(clip.asset_id or "")
            if not asset or not asset.has_audio:
                continue
            silences = detect_silences(asset.path, noise_db=noise_db, min_duration=min_duration, keep_padding=keep_padding)
            for s in silences:
                cs = max(clip.source_start, s["cut_start"])
                ce = min(clip.source_end, s["cut_end"])
                if ce - cs < 0.12:
                    continue
                tl_s = clip.timeline_start + (cs - clip.source_start) / clip.speed
                tl_e = clip.timeline_start + (ce - clip.source_start) / clip.speed
                timeline_ranges.append((round(tl_s, 4), round(tl_e, 4)))

        if not timeline_ranges:
            return {"ok": True, "removed_ranges": 0, "removed_seconds": 0.0, "message": "No qualifying silences found."}
        return self.engine.remove_time_ranges(timeline_ranges, ripple=ripple, shift_subtitles=True, source=source)

    # ------------------------------------------------------------------
    # AI: Transcription, Subtitles, Analysis, Highlights & Smart Reframe
    # ------------------------------------------------------------------
    def transcribe_media(
        self,
        asset_id: str,
        language: str | None = None,
        model_size: str = "tiny",
        apply_to_timeline: bool = True,
        subtitle_preset: SubtitlePreset | None = None,
        source: str = "agent",
    ) -> dict[str, Any]:
        asset = self.project.assets.get(asset_id)
        if asset is None:
            raise ValueError(f"Asset '{asset_id}' not found.")

        # Determine timeline offset if asset is already on timeline
        offset = 0.0
        for tr in self.project.tracks:
            for c in tr.clips:
                if c.asset_id == asset_id:
                    offset = c.timeline_start - c.source_start / c.speed
                    break

        res = self.transcriber.transcribe_file(
            asset.path,
            language=language,
            model_size=model_size,
            timeline_offset=max(0.0, offset),
        )
        cues: list[SubtitleCue] = res["cues"]
        asset.analysis["transcript"] = {
            "language": res["language"],
            "full_text": res["full_text"],
            "cue_count": len(cues),
            "device": res["device"],
        }

        if apply_to_timeline and cues:
            style = get_subtitle_preset(subtitle_preset) if subtitle_preset else None
            self.engine.set_subtitles(cues, style=style, replace=True, source=source)

        return {
            "ok": True,
            "asset_id": asset_id,
            "language": res["language"],
            "language_probability": res["language_probability"],
            "device": res["device"],
            "model": res["model"],
            "cue_count": len(cues),
            "full_text": res["full_text"],
            "cues": [c.model_dump() for c in cues],
        }

    def generate_subtitles(
        self,
        asset_id: str | None = None,
        language: str | None = None,
        model_size: str = "tiny",
        preset: SubtitlePreset = "tiktok_bold",
        source: str = "agent",
    ) -> dict[str, Any]:
        """Generate synchronized subtitles for a specific asset or the primary timeline clip."""
        target_asset_id = asset_id
        if not target_asset_id:
            v1 = self.engine.ensure_track("video", "v1")
            for c in v1.clips:
                if c.asset_id and self.project.assets.get(c.asset_id) and self.project.assets[c.asset_id].has_audio:
                    target_asset_id = c.asset_id
                    break
        if not target_asset_id:
            for a in self.project.assets.values():
                if a.has_audio:
                    target_asset_id = a.id
                    break
        if not target_asset_id:
            raise ValueError("No asset with audio found to transcribe.")
        return self.transcribe_media(
            asset_id=target_asset_id,
            language=language,
            model_size=model_size,
            apply_to_timeline=True,
            subtitle_preset=preset,
            source=source,
        )

    def add_subtitles(
        self,
        cues: list[dict[str, Any]],
        preset: SubtitlePreset | None = None,
        replace: bool = True,
        source: str = "agent",
    ) -> dict[str, Any]:
        parsed = [SubtitleCue.model_validate(c) for c in cues]
        style = get_subtitle_preset(preset) if preset else None
        saved = self.engine.set_subtitles(parsed, style=style, replace=replace, source=source)
        return {"ok": True, "cue_count": len(saved), "subtitles": [c.model_dump() for c in saved]}

    def update_subtitle_style(self, preset: SubtitlePreset | None = None, source: str = "agent", **kwargs: Any) -> dict[str, Any]:
        if preset and preset != "custom":
            base = get_subtitle_preset(preset).model_dump()
            base.update({k: v for k, v in kwargs.items() if v is not None})
            style = self.engine.update_subtitle_style(source=source, **base)
        else:
            style = self.engine.update_subtitle_style(source=source, **kwargs)
        return {"ok": True, "subtitle_style": style.model_dump()}

    def export_subtitles(self, format: str = "srt", output_path: str | Path | None = None) -> dict[str, Any]:
        fmt = format.lower()
        out = Path(output_path) if output_path else (self.exports_dir / f"{self.project.id}_subtitles.{fmt}")
        if fmt == "srt":
            saved = export_srt(self.project.subtitles, out)
        elif fmt == "vtt":
            saved = export_vtt(self.project.subtitles, out)
        elif fmt == "ass":
            saved = export_ass(
                self.project.subtitles,
                self.project.subtitle_style,
                self.project.settings.width,
                self.project.settings.height,
                out,
            )
        else:
            raise ValueError("Supported subtitle formats: srt, vtt, ass")
        return {"ok": True, "format": fmt, "path": str(saved), "cue_count": len(self.project.subtitles)}

    def detect_scenes_for_asset(self, asset_id: str, threshold: float = 26.0, add_markers: bool = True) -> dict[str, Any]:
        asset = self.project.assets.get(asset_id)
        if asset is None:
            raise ValueError(f"Asset '{asset_id}' not found.")
        scenes = detect_scenes(asset.path, threshold=threshold)
        asset.analysis["scenes"] = scenes
        if add_markers:
            self.engine.clear_markers("scene")
            for sc in scenes:
                self.engine.add_marker(
                    TimelineMarker(
                        time=sc["start"],
                        end_time=sc["end"],
                        label=f"Scene {sc['index'] + 1}",
                        marker_type="scene",
                        color="#38BDF8",
                    )
                )
        return {"ok": True, "asset_id": asset_id, "scene_count": len(scenes), "scenes": scenes}

    def analyze_asset(self, asset_id: str, add_markers: bool = True) -> dict[str, Any]:
        asset = self.project.assets.get(asset_id)
        if asset is None:
            raise ValueError(f"Asset '{asset_id}' not found.")
        analysis = analyze_media_content(asset)
        asset.analysis.update(analysis)
        asset.category = analysis.get("recommended_category", asset.category)
        asset.tags = analysis.get("tags", asset.tags)

        if add_markers:
            for sc in analysis.get("scenes", [])[:25]:
                self.engine.add_marker(
                    TimelineMarker(
                        time=sc["start"],
                        end_time=sc["end"],
                        label=f"Scene {sc['index'] + 1}",
                        marker_type="scene",
                        color="#38BDF8",
                    )
                )
            for hl in analysis.get("highlights", []):
                self.engine.add_marker(
                    TimelineMarker(
                        time=hl["start"],
                        end_time=hl["end"],
                        label=f"Highlight #{hl['rank']} ({hl['score']})",
                        marker_type="highlight",
                        score=hl["score"],
                        color="#FACC15",
                        metadata={"reason": hl["reason"], "asset_id": asset_id},
                    )
                )
        self.project_manager.save(self.project)
        return {"ok": True, "asset_id": asset_id, "category": asset.category, "tags": asset.tags, "analysis": analysis}

    def analyze_all_assets(self) -> dict[str, Any]:
        results = {}
        for aid in list(self.project.assets.keys()):
            results[aid] = self.analyze_asset(aid, add_markers=True)
        recs = self.recommend_edits()
        return {
            "ok": True,
            "analyzed_count": len(results),
            "bins": self.organize_media(),
            "recommendations": recs["recommendations"],
        }

    def generate_highlights(
        self,
        asset_id: str | None = None,
        clip_duration: float = 12.0,
        max_highlights: int = 4,
    ) -> dict[str, Any]:
        aid = asset_id
        if not aid:
            videos = [a for a in self.project.assets.values() if a.media_type == "video"]
            if not videos:
                raise ValueError("No video assets imported.")
            aid = videos[0].id
        asset = self.project.assets[aid]
        scenes = asset.analysis.get("scenes") or detect_scenes(asset.path)
        highlights = detect_highlights(
            asset.path,
            duration=asset.duration,
            clip_duration=clip_duration,
            max_highlights=max_highlights,
            transcript_cues=self.project.subtitles or None,
            scenes=scenes,
        )
        asset.analysis["highlights"] = highlights
        self.engine.clear_markers("highlight")
        for hl in highlights:
            self.engine.add_marker(
                TimelineMarker(
                    time=hl["start"],
                    end_time=hl["end"],
                    label=f"Highlight #{hl['rank']} ({hl['reason']})",
                    marker_type="highlight",
                    score=hl["score"],
                    color="#FACC15",
                    metadata={"asset_id": aid, "reason": hl["reason"]},
                )
            )
        return {"ok": True, "asset_id": aid, "highlights": highlights}

    def recommend_edits(self) -> dict[str, Any]:
        recs = generate_edit_recommendations(self.project)
        return {"ok": True, "count": len(recs), "recommendations": recs}

    def auto_reframe_clip(self, clip_id: str, sample_interval: float = 0.5, source: str = "agent") -> dict[str, Any]:
        """Compute OpenCV face/saliency tracking keyframes and attach smart_reframe animation to clip."""
        _, clip = self.engine.find_clip(clip_id)
        if not clip.asset_id or clip.asset_id not in self.project.assets:
            raise ValueError(f"Clip '{clip_id}' has no source video asset.")
        asset = self.project.assets[clip.asset_id]
        keyframes = compute_smart_reframe_keyframes(
            asset.path,
            source_start=clip.source_start,
            source_end=clip.source_end,
            sample_interval=sample_interval,
        )
        self.engine.update_clip(
            clip_id,
            source=source,
            animation=AnimationSettings(type="smart_reframe", intensity=0.5, keyframes=keyframes),
        )
        return {"ok": True, "clip_id": clip_id, "keyframe_count": len(keyframes), "keyframes": keyframes}

    def create_vertical_clip(
        self,
        asset_id: str | None = None,
        start: float = 0.0,
        end: float | None = None,
        profile_id: str = "tiktok_vertical",
        reframe_mode: str | None = None,
        burn_subtitles: bool = True,
        output_path: str | Path | None = None,
    ) -> dict[str, Any]:
        """Create and export a standalone 9:16 vertical clip (TikTok/Reels/Stories) from an asset or current timeline."""
        profile = self.profile_manager.get(profile_id)
        chosen_reframe = reframe_mode or profile.reframe_mode
        out = Path(output_path) if output_path else (self.exports_dir / f"{self.project.id}_{profile_id}_{int(start)}s.{profile.container}")

        if asset_id:
            asset = self.project.assets.get(asset_id)
            if not asset:
                raise ValueError(f"Asset '{asset_id}' not found.")
            clip_end = min(asset.duration, end if end is not None else min(asset.duration, start + 15.0))
            temp_proj = create_default_project(
                name=f"{asset.name} Vertical",
                width=profile.width,
                height=profile.height,
                fps=profile.fps,
                target_platform=profile.platform,
            )
            temp_proj.assets[asset.id] = asset.model_copy(deep=True)
            temp_eng = TimelineEngine(temp_proj)
            clip = temp_eng.add_clip(asset_id=asset.id, track_id="v1", source_start=start, source_end=clip_end)
            if chosen_reframe == "smart_reframe":
                kfs = compute_smart_reframe_keyframes(asset.path, source_start=start, source_end=clip_end)
                temp_eng.update_clip(clip.id, animation=AnimationSettings(type="smart_reframe", keyframes=kfs))
            # Carry matching subtitles shifted to 0
            if self.project.subtitles:
                matched = []
                for cue in self.project.subtitles:
                    if cue.end <= start or cue.start >= clip_end:
                        continue
                    ns = max(0.0, cue.start - start)
                    ne = min(clip_end - start, cue.end - start)
                    nwords = [
                        w.model_copy(update={"start": max(0.0, w.start - start), "end": min(clip_end - start, w.end - start)})
                        for w in cue.words
                        if w.end > start and w.start < clip_end
                    ]
                    matched.append(cue.model_copy(update={"start": ns, "end": ne, "words": nwords}))
                temp_proj.subtitles = matched
            temp_proj.subtitle_style = get_subtitle_preset(profile.subtitle_preset)
            target_project = temp_proj
            render_start, render_end = None, None
        else:
            target_project = copy.deepcopy(self.project)
            render_start = start
            render_end = end
            if chosen_reframe == "smart_reframe":
                for tr in target_project.tracks:
                    if tr.track_type == "video":
                        for c in tr.clips:
                            if c.asset_id and c.asset_id in target_project.assets and not c.animation.keyframes:
                                a = target_project.assets[c.asset_id]
                                if a.media_type == "video":
                                    kfs = compute_smart_reframe_keyframes(a.path, c.source_start, c.source_end)
                                    c.animation = AnimationSettings(type="smart_reframe", keyframes=kfs)

        opts = RenderOptions(
            output_path=out,
            width=profile.width,
            height=profile.height,
            fps=profile.fps,
            video_codec=profile.video_codec,
            audio_codec=profile.audio_codec,
            video_bitrate=profile.video_bitrate,
            audio_bitrate=profile.audio_bitrate,
            crf=profile.crf,
            preset=profile.preset,
            reframe_mode=chosen_reframe,  # type: ignore[arg-type]
            burn_subtitles=burn_subtitles,
            subtitle_style=get_subtitle_preset(profile.subtitle_preset),
            use_hw_accel=profile.use_hw_accel,
            start_time=render_start,
            end_time=render_end,
            master_normalize=True,
            target_lufs=profile.target_lufs,
        )
        res = self.renderer.render(target_project, opts)
        return {
            "ok": res.ok,
            "profile_id": profile_id,
            "reframe_mode": chosen_reframe,
            "output_path": res.output_path,
            "duration": res.duration,
            "render_seconds": res.render_seconds,
            "encoder_used": res.encoder_used,
            "integrity": res.integrity,
            "warnings": res.warnings,
            "error": res.error,
        }

    def generate_vertical_clips_from_highlights(
        self,
        asset_id: str | None = None,
        profile_ids: list[str] | None = None,
        max_clips: int = 2,
        clip_duration: float = 10.0,
    ) -> dict[str, Any]:
        profiles = profile_ids or ["tiktok_vertical"]
        hl_res = self.generate_highlights(asset_id=asset_id, clip_duration=clip_duration, max_highlights=max_clips)
        aid = hl_res["asset_id"]
        outputs: list[dict[str, Any]] = []
        for hl in hl_res["highlights"][:max_clips]:
            for pid in profiles:
                out_file = self.exports_dir / f"{self.project.id}_{pid}_hl{hl['rank']}.mp4"
                r = self.create_vertical_clip(
                    asset_id=aid,
                    start=hl["start"],
                    end=hl["end"],
                    profile_id=pid,
                    output_path=out_file,
                )
                r["highlight"] = hl
                outputs.append(r)
        return {"ok": all(o["ok"] for o in outputs), "created_count": len(outputs), "clips": outputs}

    def execute_instruction(self, instruction: str, dry_run: bool = False) -> dict[str, Any]:
        return self.planner.execute(instruction, self, dry_run=dry_run)

    # ------------------------------------------------------------------
    # Export, Profiles, Batch, Async Jobs & Integrity Verification
    # ------------------------------------------------------------------
    def list_export_profiles(self) -> list[dict[str, Any]]:
        return [p.model_dump() for p in self.profile_manager.list_profiles()]

    def create_custom_profile(self, profile_data: dict[str, Any]) -> dict[str, Any]:
        profile = ExportProfile.model_validate({**profile_data, "custom": True})
        saved = self.profile_manager.save_custom_profile(profile)
        return {"ok": True, "profile": saved.model_dump()}

    def delete_custom_profile(self, profile_id: str) -> dict[str, Any]:
        deleted = self.profile_manager.delete_custom_profile(profile_id)
        return {"ok": deleted, "profile_id": profile_id}

    def export_video(
        self,
        output_path: str | Path | None = None,
        profile_id: str | None = None,
        width: int | None = None,
        height: int | None = None,
        fps: float | None = None,
        video_codec: str | None = None,
        audio_codec: str | None = None,
        video_bitrate: str | None = None,
        audio_bitrate: str | None = None,
        crf: int | None = None,
        reframe_mode: str | None = None,
        burn_subtitles: bool | None = None,
        start_time: float | None = None,
        end_time: float | None = None,
        use_hw_accel: bool = True,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> dict[str, Any]:
        val = self.engine.validate_timeline()
        if not val["valid"]:
            return {"ok": False, "error": "; ".join(val["errors"]), "validation": val}

        profile = self.profile_manager.get(profile_id) if profile_id else None
        ext = profile.container if profile else "mp4"
        out = Path(output_path) if output_path else (
            self.exports_dir / f"{self.project.id}_{profile_id or 'custom'}.{ext}"
        )

        chosen_reframe = reframe_mode or (profile.reframe_mode if profile else self.project.settings.reframe_mode)
        proj_copy = copy.deepcopy(self.project)
        # Auto-compute smart_reframe keyframes if vertical/smart_reframe selected and missing
        eff_w = width or (profile.width if profile else proj_copy.settings.width)
        eff_h = height or (profile.height if profile else proj_copy.settings.height)
        if chosen_reframe == "smart_reframe" and eff_h > eff_w:
            for tr in proj_copy.tracks:
                if tr.track_type == "video":
                    for c in tr.clips:
                        if c.asset_id and c.asset_id in proj_copy.assets and not c.animation.keyframes:
                            a = proj_copy.assets[c.asset_id]
                            if a.media_type == "video":
                                kfs = compute_smart_reframe_keyframes(a.path, c.source_start, c.source_end)
                                c.animation = AnimationSettings(type="smart_reframe", keyframes=kfs)

        # Enforce mandatory subtitles for TikTok and Instagram Reels/Stories when none exist yet
        must_burn = (
            True
            if (profile and profile.platform in ("tiktok", "instagram") and burn_subtitles is None)
            else (burn_subtitles if burn_subtitles is not None else (profile.burn_subtitles if profile else proj_copy.subtitle_style.burn_in))
        )
        if must_burn and not proj_copy.subtitles:
            has_voiced = any(a.has_audio for a in proj_copy.assets.values())
            if has_voiced:
                try:
                    self.generate_subtitles(
                        preset=profile.subtitle_preset if profile else "tiktok_bold",
                        model_size="base",
                    )
                    proj_copy.subtitles = copy.deepcopy(self.project.subtitles)
                except Exception:
                    pass

        sub_style = (
            get_subtitle_preset(profile.subtitle_preset)
            if (profile and burn_subtitles is None and profile.burn_subtitles)
            else proj_copy.subtitle_style
        )
        opts = RenderOptions(
            output_path=out,
            width=eff_w,
            height=eff_h,
            fps=fps or (profile.fps if profile else proj_copy.settings.fps),
            video_codec=video_codec or (profile.video_codec if profile else "h264"),
            audio_codec=audio_codec or (profile.audio_codec if profile else "aac"),
            video_bitrate=video_bitrate if video_bitrate is not None else (profile.video_bitrate if profile else "12M"),
            audio_bitrate=audio_bitrate or (profile.audio_bitrate if profile else "192k"),
            crf=crf if crf is not None else (profile.crf if profile else 18),
            preset=profile.preset if profile else "medium",
            reframe_mode=chosen_reframe,  # type: ignore[arg-type]
            burn_subtitles=must_burn,
            subtitle_style=sub_style,
            use_hw_accel=use_hw_accel if profile is None else (use_hw_accel and profile.use_hw_accel),
            start_time=start_time,
            end_time=end_time,
            master_normalize=proj_copy.settings.master_normalize,
            target_lufs=profile.target_lufs if profile else proj_copy.settings.master_target_lufs,
            progress_callback=progress_callback,
        )
        res = self.renderer.render(proj_copy, opts)
        try:
            self.telemetry.record_render(
                encoder=res.encoder_used or "failed",
                duration=res.duration,
                render_seconds=res.render_seconds,
                width=eff_w,
                height=eff_h,
                ok=res.ok,
            )
        except Exception:
            pass
        self.engine._touch_and_log(
            "export_video",
            {"profile_id": profile_id, "output_path": res.output_path, "encoder": res.encoder_used},
            source="agent",
            status="ok" if res.ok else "error",
            message=f"Exported {Path(res.output_path).name} ({res.duration:.2f}s) via {res.encoder_used}" if res.ok else res.error,
        )
        return {
            "ok": res.ok,
            "output_path": res.output_path,
            "duration": res.duration,
            "render_seconds": res.render_seconds,
            "encoder_used": res.encoder_used,
            "integrity": res.integrity,
            "warnings": res.warnings,
            "error": res.error,
        }

    def export_multi_platform(
        self,
        profile_ids: list[str],
        output_dir: str | Path | None = None,
        base_name: str | None = None,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> dict[str, Any]:
        """Export multiple versions of the current project (e.g. YouTube + TikTok + Instagram Reels)."""
        out_root = Path(output_dir) if output_dir else self.exports_dir
        out_root.mkdir(parents=True, exist_ok=True)
        stem = base_name or self.project.id
        outputs: list[dict[str, Any]] = []
        total = max(1, len(profile_ids))

        for i, pid in enumerate(profile_ids):
            profile = self.profile_manager.get(pid)
            target = out_root / f"{stem}_{pid}.{profile.container}"

            def _sub_cb(pct: float, msg: str, idx: int = i) -> None:
                if progress_callback:
                    overall = ((idx + pct / 100.0) / total) * 100.0
                    progress_callback(round(overall, 1), f"[{pid}] {msg}")

            r = self.export_video(output_path=target, profile_id=pid, progress_callback=_sub_cb)
            r["profile_id"] = pid
            outputs.append(r)

        return {"ok": all(o["ok"] for o in outputs), "count": len(outputs), "exports": outputs}

    def submit_export_job(
        self,
        profile_ids: list[str] | None = None,
        export_kwargs: dict[str, Any] | None = None,
    ) -> ExportJob:
        if profile_ids and len(profile_ids) > 1:
            return self.job_manager.submit(
                job_type="multi_export",
                label=f"Multi-platform export ({', '.join(profile_ids)})",
                fn=lambda cb: self.export_multi_platform(profile_ids, progress_callback=cb),
            )
        kwargs = dict(export_kwargs or {})
        if profile_ids and len(profile_ids) == 1:
            kwargs.setdefault("profile_id", profile_ids[0])
        label = f"Export ({kwargs.get('profile_id') or 'custom'})"
        return self.job_manager.submit(
            job_type="export",
            label=label,
            fn=lambda cb: self.export_video(**kwargs, progress_callback=cb),
        )

    def batch_process_folder(
        self,
        folder_path: str | Path,
        profile_id: str = "tiktok_vertical",
        remove_silences: bool = True,
        add_subtitles: bool = False,
        color_preset: str = "vibrant",
        output_dir: str | Path | None = None,
    ) -> dict[str, Any]:
        """Batch-process every video in a folder independently with the same edit pipeline."""
        folder = Path(folder_path)
        if not folder.is_dir():
            raise FileNotFoundError(f"Batch folder not found: {folder}")
        out_root = Path(output_dir) if output_dir else (self.exports_dir / f"batch_{folder.name}")
        out_root.mkdir(parents=True, exist_ok=True)
        results: list[dict[str, Any]] = []

        for video_file in sorted(folder.iterdir()):
            if not video_file.is_file() or video_file.suffix.lower() not in VIDEO_EXTS:
                continue
            sub_ctrl = StudioController(projects_dir=self.projects_dir, exports_dir=out_root, autosave_enabled=False)
            sub_ctrl.new_project(name=video_file.stem)
            imp = sub_ctrl.import_media(video_file, add_to_timeline=True)
            clip_id = imp["clip"]["id"]
            if color_preset != "none":
                sub_ctrl.apply_color_grade(clip_id, preset=color_preset)
            sub_ctrl.adjust_audio(clip_id, denoise=True, normalize=True)
            if remove_silences:
                sub_ctrl.remove_silences()
            if add_subtitles and imp["asset"]["has_audio"]:
                sub_ctrl.generate_subtitles(asset_id=imp["asset"]["id"], preset="tiktok_bold")
            exp = sub_ctrl.export_video(output_path=out_root / f"{video_file.stem}_{profile_id}.mp4", profile_id=profile_id)
            results.append({"source": str(video_file), **exp})

        return {"ok": all(r["ok"] for r in results), "processed": len(results), "results": results}

    def verify_export(self, file_path: str | Path, **kwargs: Any) -> dict[str, Any]:
        return verify_export_integrity(file_path, **kwargs)

    def produce_full_package(
        self,
        folder_path: str | Path,
        project_name: str = "Autonomous Creator Package",
        youtube_profile: str = "youtube_1080p",
        vertical_profiles: list[str] | None = None,
        generate_captions: bool = True,
        remove_dead_air: bool = True,
        max_vertical_clips: int = 2,
    ) -> dict[str, Any]:
        """End-to-end autonomous pipeline: ingest -> analyze -> YouTube master -> TikTok/Instagram vertical shorts."""
        v_profiles = vertical_profiles or ["tiktok_vertical", "instagram_reels"]
        self.new_project(name=project_name, target_platform="youtube")
        ingest = self.import_folder(folder_path, auto_analyze=True)

        # Prefer primary voiced asset (gameplay / talking_head / longest duration)
        videos = sorted(
            [a for a in self.project.assets.values() if a.media_type == "video"],
            key=lambda a: (a.category in ("gameplay", "talking_head"), a.duration),
            reverse=True,
        )
        audios = [a for a in self.project.assets.values() if a.media_type == "audio"]
        if not videos:
            return {"ok": False, "error": "No video files found in folder."}

        # Assemble main timeline
        clip_ids: list[str] = []
        for idx, vid in enumerate(videos):
            c = self.add_clip(asset_id=vid.id, track_id="v1")
            cid = c["id"]
            clip_ids.append(cid)
            preset = "gaming_hdr" if vid.category == "gameplay" else "vibrant"
            self.apply_color_grade(cid, preset=preset)
            if vid.has_audio:
                self.adjust_audio(cid, denoise=True, normalize=True, target_lufs=-14.0)
            if idx > 0:
                self.add_transition(cid, transition_type="dissolve", duration=0.45)

        # Generate subtitles BEFORE removing silences so remove_silences shifts cues & word timestamps in exact sync
        sub_report: dict[str, Any] = {"skipped": True}
        if generate_captions and any(v.has_audio for v in videos):
            primary_voiced = next((v for v in videos if v.has_audio), videos[0])
            sub_report = self.generate_subtitles(asset_id=primary_voiced.id, preset="youtube_clean")

        silence_report = self.remove_silences() if remove_dead_air else {"removed_ranges": 0, "removed_seconds": 0.0}

        # Add intro & outro for YouTube
        self.add_intro_outro("intro", title=project_name, subtitle="Produced autonomously by AI Video Studio", duration=2.2)
        self.add_intro_outro("outro", title="¡Gracias por ver!", subtitle="Suscríbete para más contenido", duration=2.2)

        # Mix background music with automatic speech ducking if an audio asset exists
        if audios:
            self.add_background_music(audios[0].id, volume=0.22, duck_under_speech=True)

        self.save_project()
        yt_out = self.exports_dir / f"{self.project.id}_youtube.mp4"
        yt_res = self.export_video(output_path=yt_out, profile_id=youtube_profile, burn_subtitles=generate_captions)

        # Produce vertical highlights for TikTok & Instagram
        vertical_res = self.generate_vertical_clips_from_highlights(
            asset_id=videos[0].id,
            profile_ids=v_profiles,
            max_clips=max_vertical_clips,
            clip_duration=min(10.0, max(3.0, videos[0].duration * 0.45)),
        )

        return {
            "ok": yt_res["ok"] and vertical_res["ok"],
            "project_id": self.project.id,
            "ingested_assets": ingest["imported_count"],
            "bins": ingest["bins"],
            "silences_removed": silence_report,
            "subtitles": {k: v for k, v in sub_report.items() if k != "cues"},
            "youtube_export": yt_res,
            "vertical_exports": vertical_res,
            "recommendations": self.recommend_edits()["recommendations"],
        }

    # ------------------------------------------------------------------
    # Programmatic Motion Graphics, Procedural SFX & Beat Detection
    # ------------------------------------------------------------------
    def list_motion_graphics(self) -> list[dict[str, Any]]:
        return self.motion_engine.list_catalog()

    def list_sfx(self) -> list[dict[str, Any]]:
        return [{"type": k, **v} for k, v in SFX_CATALOG.items()]

    def detect_beats(self, asset_id: str | None = None, sensitivity: float = 0.65) -> dict[str, Any]:
        aid = asset_id
        if not aid:
            candidates = [a for a in self.project.assets.values() if a.media_type == "audio" or a.has_audio]
            if not candidates:
                raise ValueError("No asset with audio found for beat detection.")
            aid = candidates[0].id
        asset = self.project.assets[aid]
        res = detect_audio_beats(asset.path, sensitivity=sensitivity)
        asset.analysis["beats"] = res
        return {"asset_id": aid, **res}

    def add_sfx(
        self,
        sfx_type: str,
        timeline_start: float = 0.0,
        duration: float | None = None,
        volume: float = 0.75,
        intensity: float = 0.85,
        track_id: str = "a2",
        source: str = "agent",
    ) -> dict[str, Any]:
        sfx_dir = self.project_manager.project_dir(self.project.id) / "sfx"
        sfx_dir.mkdir(parents=True, exist_ok=True)
        out_wav = sfx_dir / f"sfx_{sfx_type}_{int(timeline_start * 1000)}.wav"
        self.sfx_engine.generate(sfx_type=sfx_type, output_path=out_wav, duration=duration, intensity=intensity)
        imp = self.import_media(out_wav, add_to_timeline=False, extract_waveform=True, source=source)
        aid = imp["asset"]["id"]
        self.project.assets[aid].category = "sfx"
        clip = self.engine.add_clip(
            asset_id=aid,
            track_id=track_id,
            timeline_start=max(0.0, timeline_start),
            source_start=0.0,
            source_end=imp["asset"]["duration"],
            clip_type="audio",
            name=f"SFX: {sfx_type}",
            source=source,
        )
        updated = self.engine.update_clip(
            clip.id,
            source=source,
            audio={"volume": volume, "duck_under_speech": False},
        )
        return {"ok": True, "sfx_type": sfx_type, "wav_path": str(out_wav), "clip": updated.model_dump()}

    def create_motion_graphic(
        self,
        graphic_type: str,
        title: str = "PERFECT TIMING",
        subtitle: str = "",
        timeline_start: float = 0.0,
        duration: float | None = None,
        primary_color: str = "#FFFFFF",
        accent_color: str = "#FACC15",
        bg_color: str = "#0B1020",
        font_size: int = 76,
        position: str = "center",
        x: float = 0.5,
        y: float = 0.5,
        intensity: float = 0.85,
        particles: bool = True,
        seed: int = 42,
        params: dict[str, Any] | None = None,
        track_id: str | None = None,
        sfx: str | None = None,
        sfx_volume: float = 0.72,
        source: str = "agent",
    ) -> dict[str, Any]:
        """Generate an animated RGBA Motion Graphic from code and insert it directly onto the timeline."""
        if graphic_type not in MOTION_GRAPHIC_CATALOG:
            raise ValueError(f"Unknown motion graphic type '{graphic_type}'.")
        eff_dur = float(duration or MOTION_GRAPHIC_CATALOG[graphic_type]["default_duration"])
        w = self.project.settings.width
        h = self.project.settings.height
        fps = min(self.project.settings.fps, 30.0) if (w * h > 1920 * 1080) else self.project.settings.fps

        mg_dir = self.project_manager.project_dir(self.project.id) / "motion_graphics"
        mg_dir.mkdir(parents=True, exist_ok=True)
        stamp = f"{graphic_type}_{int(timeline_start * 1000)}_{abs(hash(title)) % 10000}"
        mov_path = mg_dir / f"{stamp}.mov"
        prev_png = mg_dir / f"{stamp}_preview.png"

        rendered = self.motion_engine.render(
            graphic_type=graphic_type,
            output_path=mov_path,
            width=w,
            height=h,
            fps=fps,
            duration=eff_dur,
            title=title,
            subtitle=subtitle,
            primary_color=primary_color,
            accent_color=accent_color,
            bg_color=bg_color,
            font_size=font_size,
            position=position,
            x=x,
            y=y,
            intensity=intensity,
            particles=particles,
            seed=seed,
            params=params,
            preview_frame_path=prev_png,
        )

        spec = MotionGraphicSpec(
            graphic_type=graphic_type,  # type: ignore[arg-type]
            title=title,
            subtitle=subtitle,
            primary_color=primary_color,
            accent_color=accent_color,
            bg_color=bg_color,
            font_size=font_size,
            position=position,  # type: ignore[arg-type]
            x=x,
            y=y,
            intensity=intensity,
            particles=particles,
            seed=seed,
            params=params or {},
            rendered_path=rendered["rendered_path"],
            rendered_size=(w, h),
            preview_frame_path=rendered["preview_frame_path"],
        )

        target_track = track_id or ("ov1" if graphic_type not in ("cinematic_intro", "cinematic_outro") else "v1")
        clip = self.engine.add_clip(
            asset_id=None,
            track_id=target_track,
            timeline_start=max(0.0, timeline_start),
            source_start=0.0,
            source_end=eff_dur,
            name=f"MG: {title[:24] or graphic_type}",
            clip_type="motion_graphic",
            motion_graphic=spec,
            source=source,
        )

        sfx_res = None
        if sfx and sfx in SFX_CATALOG:
            sfx_res = self.add_sfx(sfx_type=sfx, timeline_start=timeline_start, volume=sfx_volume, source=source)

        return {
            "ok": True,
            "clip": clip.model_dump(),
            "rendered": rendered,
            "sfx": sfx_res,
        }

    def add_impact_moment(
        self,
        text: str = "PERFECT TIMING",
        subtitle_text: str = "",
        timeline_start: float = 0.0,
        duration: float = 2.2,
        clip_id: str | None = None,
        accent_color: str = "#FACC15",
        particles: bool = True,
        camera_shake: bool = True,
        impact_flash: bool = True,
        glitch: bool = False,
        sfx: str | None = "impact_boom",
        position: str = "center",
        source: str = "agent",
    ) -> dict[str, Any]:
        """One-call synchronized impact combo: animated title + particles + camera shake + flash + SFX."""
        mg_res = self.create_motion_graphic(
            graphic_type="impact_title",
            title=text,
            subtitle=subtitle_text,
            timeline_start=timeline_start,
            duration=duration,
            accent_color=accent_color,
            particles=particles,
            position=position,
            sfx=sfx,
            source=source,
        )

        # Locate overlapping main video clip if clip_id omitted
        target_cid = clip_id
        target_clip_start = 0.0
        if not target_cid:
            for tr in self.project.tracks:
                if tr.track_type == "video":
                    for c in tr.clips:
                        if c.clip_type == "video" and c.timeline_start <= timeline_start <= c.timeline_end:
                            target_cid = c.id
                            target_clip_start = c.timeline_start
                            break
        else:
            _, found_c = self.engine.find_clip(target_cid)
            target_clip_start = found_c.timeline_start

        vfx_applied: list[str] = []
        if target_cid:
            rel_t = max(0.0, round(timeline_start - target_clip_start, 3))
            if camera_shake:
                self.apply_effect(
                    target_cid,
                    "camera_shake",
                    intensity=0.72,
                    params={"start": rel_t, "end": round(rel_t + 0.42, 3), "freq": 52.0},
                    source=source,
                )
                vfx_applied.append("camera_shake")
            if impact_flash:
                self.apply_effect(
                    target_cid,
                    "impact_flash",
                    intensity=0.75,
                    params={"start": rel_t, "end": round(rel_t + 0.16, 3)},
                    source=source,
                )
                vfx_applied.append("impact_flash")
            if glitch:
                self.apply_effect(
                    target_cid,
                    "glitch",
                    intensity=0.6,
                    params={"start": rel_t, "end": round(rel_t + 0.28, 3)},
                    source=source,
                )
                vfx_applied.append("glitch")

        return {
            "ok": True,
            "motion_graphic": mg_res,
            "target_clip_id": target_cid,
            "vfx_applied": vfx_applied,
        }

    # ------------------------------------------------------------------
    # Specialized Skills & Multi-Skill Orchestration
    # ------------------------------------------------------------------
    def list_skills(self) -> list[dict[str, Any]]:
        return self.skill_registry.list_skills()

    def run_skill(self, skill_id: str, **params: Any) -> dict[str, Any]:
        return self.skill_orchestrator.run_skill(self, skill_id, params=params)

    def orchestrate_skills(
        self,
        goal: str = "",
        skill_ids: list[str] | None = None,
        params_by_skill: dict[str, dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        return self.skill_orchestrator.orchestrate(
            self,
            goal=goal,
            skill_ids=skill_ids,
            params_by_skill=params_by_skill,
        )

    # ------------------------------------------------------------------
    # Editable Templates & Presets
    # ------------------------------------------------------------------
    def list_templates(self, category: str | None = None) -> list[dict[str, Any]]:
        return self.template_manager.list_templates(category=category)

    def get_template(self, template_id: str) -> dict[str, Any]:
        return self.template_manager.get(template_id)

    def save_template(
        self,
        template_id: str,
        name: str,
        category: str,
        editable_params: dict[str, Any],
        description: str = "",
    ) -> dict[str, Any]:
        tpl = self.template_manager.save_template(template_id, name, category, editable_params, description)
        return {"ok": True, "template": tpl}

    def update_template(self, template_id: str, overrides: dict[str, Any]) -> dict[str, Any]:
        tpl = self.template_manager.update_template_params(template_id, overrides)
        return {"ok": True, "template": tpl}

    def delete_template(self, template_id: str) -> dict[str, Any]:
        return {"ok": self.template_manager.delete_template(template_id), "template_id": template_id}

    def apply_template(
        self,
        template_id: str,
        overrides: dict[str, Any] | None = None,
        target_clip_id: str | None = None,
        timeline_start: float = 0.0,
    ) -> dict[str, Any]:
        """Instantiate any editable template onto the timeline or project with optional live overrides."""
        tpl = self.template_manager.get(template_id)
        p = dict(tpl.get("editable_params", {}))
        if overrides:
            p.update(overrides)
        cat = tpl["category"]

        if cat == "subtitle_style":
            res = self.update_subtitle_style(**p)
            return {"ok": True, "template_id": template_id, "applied": res}

        if cat in ("motion_graphic", "intro_outro", "informational", "graphic_element"):
            if p.get("camera_shake") or p.get("impact_flash"):
                res = self.add_impact_moment(
                    text=str(p.get("title", "IMPACT")),
                    subtitle_text=str(p.get("subtitle", "")),
                    timeline_start=timeline_start,
                    duration=float(p.get("duration", 2.4)),
                    clip_id=target_clip_id,
                    accent_color=str(p.get("accent_color", "#FACC15")),
                    particles=bool(p.get("particles", True)),
                    camera_shake=bool(p.get("camera_shake", False)),
                    impact_flash=bool(p.get("impact_flash", False)),
                    sfx=p.get("sfx"),
                    position=str(p.get("position", "center")),
                )
            else:
                res = self.create_motion_graphic(
                    graphic_type=str(p.get("graphic_type", "impact_title")),
                    title=str(p.get("title", tpl["name"])),
                    subtitle=str(p.get("subtitle", "")),
                    timeline_start=timeline_start,
                    duration=float(p.get("duration", 3.0)),
                    primary_color=str(p.get("primary_color", "#FFFFFF")),
                    accent_color=str(p.get("accent_color", "#6366F1")),
                    bg_color=str(p.get("bg_color", "#0B1020")),
                    font_size=int(p.get("font_size", 76)),
                    position=str(p.get("position", "center")),
                    intensity=float(p.get("intensity", 0.85)),
                    particles=bool(p.get("particles", True)),
                    params=p.get("params", {}),
                    sfx=p.get("sfx"),
                )
            return {"ok": True, "template_id": template_id, "applied": res}

        if cat == "color_grade":
            cids = [target_clip_id] if target_clip_id else [c.id for c in self.engine.get_track("v1").clips if c.clip_type == "video"]
            for cid in cids:
                if cid:
                    self.apply_color_grade(cid, **p)
            return {"ok": True, "template_id": template_id, "clips_graded": cids}

        if cat == "transition":
            cids = [target_clip_id] if target_clip_id else [c.id for c in self.engine.get_track("v1").clips[1:]]
            for cid in cids:
                if cid:
                    self.add_transition(cid, transition_type=str(p.get("transition_type", "dissolve")), duration=float(p.get("duration", 0.4)))
            return {"ok": True, "template_id": template_id, "clips_updated": cids}

        if cat == "effect":
            cid = target_clip_id or next((c.id for c in self.engine.get_track("v1").clips if c.clip_type == "video"), None)
            if not cid:
                raise ValueError("No target video clip available for effect template.")
            dur = float(p.get("duration", 0.45))
            applied_fx = []
            for fx_name in ("camera_shake", "impact_flash", "glitch", "vignette", "grain", "bloom_glow", "cinematic_bars"):
                if fx_name in p:
                    self.apply_effect(cid, fx_name, intensity=float(p[fx_name]), params={"start": timeline_start, "end": timeline_start + dur})
                    applied_fx.append(fx_name)
            return {"ok": True, "template_id": template_id, "clip_id": cid, "effects": applied_fx}

        if cat == "gameplay_composition":
            res = self.run_skill("gameplay_editing", **p)
            return {"ok": res["ok"], "template_id": template_id, "applied": res}

        raise ValueError(f"Unsupported template category '{cat}'.")

    # ------------------------------------------------------------------
    # Autonomous Telemetry, Self-Improvement & Workflow Macros
    # ------------------------------------------------------------------
    def get_improvement_report(self) -> dict[str, Any]:
        return self.telemetry.generate_improvement_report()

    def save_workflow_macro(
        self,
        macro_id: str,
        name: str,
        steps: list[dict[str, Any]],
        description: str = "",
    ) -> dict[str, Any]:
        macro = self.telemetry.save_macro(macro_id, name, steps, description)
        return {"ok": True, "macro": macro}

    def run_workflow_macro(self, macro_id: str) -> dict[str, Any]:
        macros = {m["id"]: m for m in self.telemetry.list_macros()}
        if macro_id not in macros:
            raise KeyError(f"Macro '{macro_id}' not found.")
        macro = macros[macro_id]
        results = []
        for step in macro["steps"]:
            if "skill_id" in step:
                results.append(self.run_skill(step["skill_id"], **step.get("params", {})))
            elif "template_id" in step:
                results.append(self.apply_template(step["template_id"], **step.get("params", {})))
            elif "instruction" in step:
                results.append(self.execute_instruction(step["instruction"]))
        return {"ok": all(r.get("ok", True) for r in results), "macro_id": macro_id, "results": results}
