"""Deterministic multi-track timeline engine with undo/redo, validation, and inspection."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from .models import (
    AnimationSettings,
    AudioClipSettings,
    Clip,
    ClipType,
    ColorGrade,
    CropSettings,
    MediaAsset,
    MotionGraphicSpec,
    OperationLogEntry,
    Project,
    ProjectSettings,
    SubtitleCue,
    SubtitleStyle,
    TextOverlaySpec,
    TimelineMarker,
    Track,
    TrackType,
    TransformSettings,
    TransitionSpec,
    VisualEffect,
    create_default_project,
)


class TimelineValidationError(ValueError):
    """Raised when an edit or pre-render validation fails."""


class TimelineEngine:
    """Stateful NLE timeline controller with full snapshot history and event hooks."""

    def __init__(
        self,
        project: Project | None = None,
        max_history: int = 100,
        on_change: Callable[[Project, str], None] | None = None,
    ) -> None:
        self.project: Project = project or create_default_project()
        self._undo_stack: list[str] = []
        self._redo_stack: list[str] = []
        self._max_history = max_history
        self._listeners: list[Callable[[Project, str], None]] = []
        if on_change:
            self._listeners.append(on_change)

    def add_listener(self, fn: Callable[[Project, str], None]) -> None:
        if fn not in self._listeners:
            self._listeners.append(fn)

    def _snapshot(self) -> None:
        self._undo_stack.append(self.project.model_dump_json())
        if len(self._undo_stack) > self._max_history:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def _touch_and_log(
        self,
        action: str,
        params: dict[str, Any] | None = None,
        source: str = "agent",
        message: str = "",
        status: str = "ok",
    ) -> None:
        self.project.updated_at = datetime.now(timezone.utc).isoformat()
        entry = OperationLogEntry(
            source=source,  # type: ignore[arg-type]
            action=action,
            params=params or {},
            status=status,  # type: ignore[arg-type]
            message=message,
        )
        self.project.operation_log.append(entry)
        if len(self.project.operation_log) > 500:
            self.project.operation_log = self.project.operation_log[-500:]
        for listener in self._listeners:
            try:
                listener(self.project, action)
            except Exception:
                pass

    def load_project(self, project: Project, reset_history: bool = True) -> Project:
        if reset_history:
            self._undo_stack.clear()
            self._redo_stack.clear()
        self.project = project
        self._touch_and_log("load_project", {"project_id": project.id}, source="system", message=f"Loaded {project.name}")
        return self.project

    def undo(self, source: str = "agent") -> dict[str, Any]:
        if not self._undo_stack:
            return {"ok": False, "message": "Nothing to undo.", "undo_available": 0, "redo_available": len(self._redo_stack)}
        self._redo_stack.append(self.project.model_dump_json())
        prev_json = self._undo_stack.pop()
        self.project = Project.model_validate_json(prev_json)
        self._touch_and_log("undo", source=source, message="Reverted last edit")
        return {
            "ok": True,
            "message": "Undo completed.",
            "undo_available": len(self._undo_stack),
            "redo_available": len(self._redo_stack),
        }

    def redo(self, source: str = "agent") -> dict[str, Any]:
        if not self._redo_stack:
            return {"ok": False, "message": "Nothing to redo.", "undo_available": len(self._undo_stack), "redo_available": 0}
        self._undo_stack.append(self.project.model_dump_json())
        next_json = self._redo_stack.pop()
        self.project = Project.model_validate_json(next_json)
        self._touch_and_log("redo", source=source, message="Re-applied edit")
        return {
            "ok": True,
            "message": "Redo completed.",
            "undo_available": len(self._undo_stack),
            "redo_available": len(self._redo_stack),
        }

    @property
    def history_status(self) -> dict[str, int]:
        return {"undo_count": len(self._undo_stack), "redo_count": len(self._redo_stack)}

    # ------------------------------------------------------------------
    # Settings & Assets
    # ------------------------------------------------------------------
    def update_settings(self, source: str = "agent", **kwargs: Any) -> ProjectSettings:
        self._snapshot()
        data = self.project.settings.model_dump()
        data.update({k: v for k, v in kwargs.items() if v is not None})
        self.project.settings = ProjectSettings.model_validate(data)
        self._touch_and_log("update_settings", kwargs, source=source, message="Updated project canvas/settings")
        return self.project.settings

    def register_asset(self, asset: MediaAsset, source: str = "agent") -> MediaAsset:
        self._snapshot()
        self.project.assets[asset.id] = asset
        self._touch_and_log(
            "register_asset",
            {"asset_id": asset.id, "name": asset.name, "media_type": asset.media_type},
            source=source,
            message=f"Imported {asset.name} ({asset.duration:.2f}s)",
        )
        return asset

    def remove_asset(self, asset_id: str, remove_clips: bool = False, source: str = "agent") -> bool:
        if asset_id not in self.project.assets:
            raise TimelineValidationError(f"Asset '{asset_id}' not found.")
        self._snapshot()
        if remove_clips:
            for tr in self.project.tracks:
                tr.clips = [c for c in tr.clips if c.asset_id != asset_id]
        else:
            used = any(c.asset_id == asset_id for tr in self.project.tracks for c in tr.clips)
            if used:
                raise TimelineValidationError(
                    f"Asset '{asset_id}' is referenced by timeline clips. Pass remove_clips=True to force removal."
                )
        del self.project.assets[asset_id]
        self._touch_and_log("remove_asset", {"asset_id": asset_id}, source=source)
        return True

    # ------------------------------------------------------------------
    # Tracks
    # ------------------------------------------------------------------
    def get_track(self, track_id: str) -> Track:
        for tr in self.project.tracks:
            if tr.id == track_id:
                return tr
        raise TimelineValidationError(f"Track '{track_id}' not found.")

    def ensure_track(self, track_type: TrackType, preferred_id: str | None = None) -> Track:
        if preferred_id:
            for tr in self.project.tracks:
                if tr.id == preferred_id:
                    return tr
        for tr in self.project.tracks:
            if tr.track_type == track_type:
                return tr
        return self.add_track(name=f"{track_type.title()} Track", track_type=track_type)

    def add_track(self, name: str, track_type: TrackType, volume: float = 1.0, source: str = "agent") -> Track:
        self._snapshot()
        idx = len(self.project.tracks)
        track = Track(name=name, track_type=track_type, index=idx, volume=volume)
        self.project.tracks.append(track)
        self._touch_and_log("add_track", {"track_id": track.id, "name": name, "type": track_type}, source=source)
        return track

    def update_track(self, track_id: str, source: str = "agent", **kwargs: Any) -> Track:
        track = self.get_track(track_id)
        self._snapshot()
        for key in ("name", "volume", "muted", "solo", "locked", "visible"):
            if key in kwargs and kwargs[key] is not None:
                setattr(track, key, kwargs[key])
        self._touch_and_log("update_track", {"track_id": track_id, **kwargs}, source=source)
        return track

    def remove_track(self, track_id: str, source: str = "agent") -> bool:
        track = self.get_track(track_id)
        if track.locked:
            raise TimelineValidationError(f"Track '{track_id}' is locked.")
        self._snapshot()
        self.project.tracks = [t for t in self.project.tracks if t.id != track_id]
        for i, t in enumerate(self.project.tracks):
            t.index = i
        self._touch_and_log("remove_track", {"track_id": track_id}, source=source)
        return True

    # ------------------------------------------------------------------
    # Clip Lookup & Helpers
    # ------------------------------------------------------------------
    def find_clip(self, clip_id: str) -> tuple[Track, Clip]:
        for tr in self.project.tracks:
            for clip in tr.clips:
                if clip.id == clip_id:
                    return tr, clip
        raise TimelineValidationError(f"Clip '{clip_id}' not found on timeline.")

    def _sort_track(self, track: Track) -> None:
        track.clips.sort(key=lambda c: (c.timeline_start, c.id))

    def _track_end(self, track: Track) -> float:
        if not track.clips:
            return 0.0
        return round(max(c.timeline_end for c in track.clips), 4)

    # ------------------------------------------------------------------
    # Core Clip Operations
    # ------------------------------------------------------------------
    def add_clip(
        self,
        asset_id: str | None = None,
        track_id: str | None = None,
        timeline_start: float | None = None,
        source_start: float = 0.0,
        source_end: float | None = None,
        speed: float = 1.0,
        name: str | None = None,
        clip_type: ClipType | None = None,
        text_overlay: TextOverlaySpec | None = None,
        motion_graphic: MotionGraphicSpec | None = None,
        source: str = "agent",
    ) -> Clip:
        asset: MediaAsset | None = None
        if asset_id is not None:
            if asset_id not in self.project.assets:
                raise TimelineValidationError(f"Asset '{asset_id}' does not exist in project.")
            asset = self.project.assets[asset_id]

        inferred_type: ClipType
        if clip_type:
            inferred_type = clip_type
        elif motion_graphic is not None:
            inferred_type = "motion_graphic"
        elif text_overlay is not None:
            inferred_type = "text"
        elif asset is not None:
            inferred_type = asset.media_type  # type: ignore[assignment]
        else:
            raise TimelineValidationError("Either asset_id, text_overlay, or motion_graphic must be provided.")

        if track_id:
            track = self.get_track(track_id)
        else:
            if inferred_type == "audio":
                track = self.ensure_track("audio", "a1")
            elif inferred_type in ("text", "intro", "outro", "motion_graphic"):
                track = self.ensure_track("overlay", "ov1")
            else:
                track = self.ensure_track("video", "v1")

        if track.locked:
            raise TimelineValidationError(f"Track '{track.id}' is locked.")

        if asset is not None:
            max_dur = asset.duration if asset.duration > 0 else 5.0
            resolved_end = source_end if source_end is not None else max_dur
            if asset.media_type != "image" and resolved_end > max_dur + 0.05:
                resolved_end = max_dur
        else:
            resolved_end = source_end if source_end is not None else 4.0

        if source_start < 0 or resolved_end <= source_start:
            raise TimelineValidationError(
                f"Invalid source range [{source_start}, {resolved_end}]."
            )

        start_pos = self._track_end(track) if timeline_start is None else round(max(0.0, timeline_start), 4)
        self._snapshot()
        clip = Clip(
            asset_id=asset_id,
            track_id=track.id,
            name=name or (asset.name if asset else (motion_graphic.title[:28] if motion_graphic else (text_overlay.text[:28] if text_overlay else "Clip"))),
            clip_type=inferred_type,
            timeline_start=start_pos,
            source_start=round(source_start, 4),
            source_end=round(resolved_end, 4),
            speed=speed,
            text_overlay=text_overlay,
            motion_graphic=motion_graphic,
        )
        track.clips.append(clip)
        self._sort_track(track)
        self._touch_and_log(
            "add_clip",
            {"clip_id": clip.id, "track_id": track.id, "start": clip.timeline_start, "duration": clip.duration},
            source=source,
            message=f"Added clip '{clip.name}' on {track.name} at {clip.timeline_start:.2f}s",
        )
        return clip

    def update_clip(self, clip_id: str, source: str = "agent", **updates: Any) -> Clip:
        track, clip = self.find_clip(clip_id)
        if track.locked or clip.locked:
            raise TimelineValidationError(f"Clip '{clip_id}' or its track is locked.")
        self._snapshot()

        if "track_id" in updates and updates["track_id"] and updates["track_id"] != track.id:
            new_track = self.get_track(updates["track_id"])
            if new_track.locked:
                raise TimelineValidationError(f"Target track '{new_track.id}' is locked.")
            track.clips = [c for c in track.clips if c.id != clip.id]
            clip.track_id = new_track.id
            new_track.clips.append(clip)
            track = new_track

        simple_fields = ("name", "timeline_start", "source_start", "source_end", "speed", "locked", "enabled", "notes", "speed_ramp")
        for f in simple_fields:
            if f in updates and updates[f] is not None:
                setattr(clip, f, updates[f])

        nested_map = {
            "transform": TransformSettings,
            "crop": CropSettings,
            "color_grade": ColorGrade,
            "animation": AnimationSettings,
            "transition_in": TransitionSpec,
            "transition_out": TransitionSpec,
            "audio": AudioClipSettings,
            "text_overlay": TextOverlaySpec,
            "motion_graphic": MotionGraphicSpec,
        }
        for key, model_cls in nested_map.items():
            if key in updates and updates[key] is not None:
                val = updates[key]
                if isinstance(val, dict):
                    existing = getattr(clip, key)
                    merged = existing.model_dump() if existing is not None else {}
                    merged.update(val)
                    setattr(clip, key, model_cls.model_validate(merged))
                else:
                    setattr(clip, key, val)

        if "effects" in updates and updates["effects"] is not None:
            clip.effects = [
                e if isinstance(e, VisualEffect) else VisualEffect.model_validate(e)
                for e in updates["effects"]
            ]

        if clip.source_end <= clip.source_start:
            raise TimelineValidationError("source_end must remain greater than source_start.")

        self._sort_track(track)
        self._touch_and_log("update_clip", {"clip_id": clip.id, "fields": list(updates.keys())}, source=source)
        return clip

    def trim_clip(
        self,
        clip_id: str,
        source_start: float | None = None,
        source_end: float | None = None,
        ripple: bool = False,
        source: str = "agent",
    ) -> Clip:
        track, clip = self.find_clip(clip_id)
        if track.locked or clip.locked:
            raise TimelineValidationError(f"Clip '{clip_id}' is locked.")
        old_end = clip.timeline_end
        new_s = clip.source_start if source_start is None else round(max(0.0, source_start), 4)
        new_e = clip.source_end if source_end is None else round(source_end, 4)
        if clip.asset_id and clip.asset_id in self.project.assets:
            asset = self.project.assets[clip.asset_id]
            if asset.media_type != "image" and new_e > asset.duration + 0.05:
                new_e = asset.duration
        if new_e <= new_s:
            raise TimelineValidationError(f"Invalid trim range [{new_s}, {new_e}].")
        self._snapshot()
        clip.source_start = new_s
        clip.source_end = new_e
        if ripple:
            delta = clip.timeline_end - old_end
            for other in track.clips:
                if other.id != clip.id and other.timeline_start >= old_end - 1e-3:
                    other.timeline_start = round(max(0.0, other.timeline_start + delta), 4)
        self._sort_track(track)
        self._touch_and_log(
            "trim_clip",
            {"clip_id": clip.id, "source_start": new_s, "source_end": new_e, "ripple": ripple},
            source=source,
            message=f"Trimmed '{clip.name}' to [{new_s:.2f}s, {new_e:.2f}s]",
        )
        return clip

    def split_clip(self, clip_id: str, split_at_timeline: float, source: str = "agent") -> tuple[Clip, Clip]:
        track, clip = self.find_clip(clip_id)
        if track.locked or clip.locked:
            raise TimelineValidationError(f"Clip '{clip_id}' is locked.")
        if not (clip.timeline_start + 0.05 < split_at_timeline < clip.timeline_end - 0.05):
            raise TimelineValidationError(
                f"split_at_timeline ({split_at_timeline:.3f}s) must lie strictly inside clip range "
                f"[{clip.timeline_start:.3f}s, {clip.timeline_end:.3f}s]."
            )
        self._snapshot()
        rel_timeline = split_at_timeline - clip.timeline_start
        split_source = round(clip.source_start + rel_timeline * clip.speed, 4)

        right_data = clip.model_dump(exclude={"id", "duration", "timeline_end"})
        right_data["name"] = f"{clip.name} (part 2)"
        right_data["timeline_start"] = round(split_at_timeline, 4)
        right_data["source_start"] = split_source
        right_data["transition_in"] = TransitionSpec().model_dump()
        right_clip = Clip.model_validate(right_data)

        clip.source_end = split_source
        clip.transition_out = TransitionSpec()
        track.clips.append(right_clip)
        self._sort_track(track)
        self._touch_and_log(
            "split_clip",
            {"clip_id": clip.id, "new_clip_id": right_clip.id, "split_at": split_at_timeline},
            source=source,
            message=f"Split '{clip.name}' at {split_at_timeline:.2f}s",
        )
        return clip, right_clip

    def cut_clip(
        self,
        clip_id: str,
        cut_start: float,
        cut_end: float,
        ripple: bool = True,
        source: str = "agent",
    ) -> dict[str, Any]:
        """Remove a [cut_start, cut_end] timeline range from inside a clip (optionally ripple-closing)."""
        track, clip = self.find_clip(clip_id)
        if cut_end <= cut_start:
            raise TimelineValidationError("cut_end must be greater than cut_start.")
        if cut_end <= clip.timeline_start or cut_start >= clip.timeline_end:
            raise TimelineValidationError("Cut range does not intersect clip.")
        cs = max(cut_start, clip.timeline_start)
        ce = min(cut_end, clip.timeline_end)
        removed_dur = ce - cs

        self._snapshot()
        # Whole clip removed
        if cs <= clip.timeline_start + 0.02 and ce >= clip.timeline_end - 0.02:
            track.clips = [c for c in track.clips if c.id != clip.id]
            result_ids: list[str] = []
        # Cut from start
        elif cs <= clip.timeline_start + 0.02:
            clip.source_start = round(clip.source_start + removed_dur * clip.speed, 4)
            if not ripple:
                clip.timeline_start = round(ce, 4)
            result_ids = [clip.id]
        # Cut from end
        elif ce >= clip.timeline_end - 0.02:
            clip.source_end = round(clip.source_end - removed_dur * clip.speed, 4)
            result_ids = [clip.id]
        # Cut from middle -> two segments
        else:
            left_src_end = round(clip.source_start + (cs - clip.timeline_start) * clip.speed, 4)
            right_src_start = round(clip.source_start + (ce - clip.timeline_start) * clip.speed, 4)
            right_data = clip.model_dump(exclude={"id", "duration", "timeline_end"})
            right_data["name"] = f"{clip.name} (cut 2)"
            right_data["source_start"] = right_src_start
            right_data["timeline_start"] = round(cs if ripple else ce, 4)
            right_clip = Clip.model_validate(right_data)
            clip.source_end = left_src_end
            track.clips.append(right_clip)
            result_ids = [clip.id, right_clip.id]

        if ripple:
            for other in track.clips:
                if other.id not in result_ids and other.timeline_start >= ce - 1e-3:
                    other.timeline_start = round(max(0.0, other.timeline_start - removed_dur), 4)

        self._sort_track(track)
        self._touch_and_log(
            "cut_clip",
            {"clip_id": clip_id, "cut_start": cs, "cut_end": ce, "ripple": ripple},
            source=source,
            message=f"Cut [{cs:.2f}s - {ce:.2f}s] from clip",
        )
        return {"ok": True, "removed_duration": round(removed_dur, 4), "remaining_clip_ids": result_ids}

    def merge_clips(
        self,
        clip_ids: list[str],
        gap: float = 0.0,
        transition: TransitionSpec | None = None,
        source: str = "agent",
    ) -> list[Clip]:
        """Sequence clips contiguously on the first clip's track (and merge contiguous segments of same source when possible)."""
        if len(clip_ids) < 2:
            raise TimelineValidationError("Provide at least 2 clip IDs to merge.")
        found = [self.find_clip(cid) for cid in clip_ids]
        target_track = found[0][0]
        if target_track.locked:
            raise TimelineValidationError(f"Track '{target_track.id}' is locked.")

        self._snapshot()
        ordered_clips: list[Clip] = []
        cursor = found[0][1].timeline_start
        for tr, clip in found:
            if tr.id != target_track.id:
                tr.clips = [c for c in tr.clips if c.id != clip.id]
                clip.track_id = target_track.id
                target_track.clips.append(clip)
            clip.timeline_start = round(max(0.0, cursor), 4)
            if transition and ordered_clips and transition.type != "none":
                clip.transition_in = transition
                overlap = min(transition.duration, clip.duration * 0.4, ordered_clips[-1].duration * 0.4)
                clip.timeline_start = round(max(0.0, cursor - overlap), 4)
            ordered_clips.append(clip)
            cursor = clip.timeline_end + max(0.0, gap)

        self._sort_track(target_track)
        self._touch_and_log(
            "merge_clips",
            {"clip_ids": clip_ids, "track_id": target_track.id},
            source=source,
            message=f"Merged/sequenced {len(ordered_clips)} clips on {target_track.name}",
        )
        return ordered_clips

    def delete_clip(self, clip_id: str, ripple: bool = False, source: str = "agent") -> dict[str, Any]:
        track, clip = self.find_clip(clip_id)
        if track.locked or clip.locked:
            raise TimelineValidationError(f"Clip '{clip_id}' is locked.")
        self._snapshot()
        removed_end = clip.timeline_end
        removed_dur = clip.duration
        track.clips = [c for c in track.clips if c.id != clip.id]
        if ripple:
            for other in track.clips:
                if other.timeline_start >= removed_end - 1e-3:
                    other.timeline_start = round(max(0.0, other.timeline_start - removed_dur), 4)
        self._sort_track(track)
        self._touch_and_log("delete_clip", {"clip_id": clip_id, "ripple": ripple}, source=source)
        return {"ok": True, "deleted_clip_id": clip_id, "ripple": ripple}

    def move_clip(
        self,
        clip_id: str,
        timeline_start: float,
        track_id: str | None = None,
        source: str = "agent",
    ) -> Clip:
        return self.update_clip(
            clip_id,
            source=source,
            timeline_start=round(max(0.0, timeline_start), 4),
            track_id=track_id,
        )

    def duplicate_clip(self, clip_id: str, timeline_start: float | None = None, source: str = "agent") -> Clip:
        track, clip = self.find_clip(clip_id)
        self._snapshot()
        data = clip.model_dump(exclude={"id", "duration", "timeline_end"})
        data["name"] = f"{clip.name} (copy)"
        data["timeline_start"] = round(clip.timeline_end if timeline_start is None else max(0.0, timeline_start), 4)
        dup = Clip.model_validate(data)
        track.clips.append(dup)
        self._sort_track(track)
        self._touch_and_log("duplicate_clip", {"source_clip_id": clip_id, "new_clip_id": dup.id}, source=source)
        return dup

    def reorder_track_clips(self, track_id: str, clip_ids: list[str], ripple_pack: bool = True, source: str = "agent") -> list[Clip]:
        track = self.get_track(track_id)
        if track.locked:
            raise TimelineValidationError(f"Track '{track_id}' is locked.")
        clip_map = {c.id: c for c in track.clips}
        missing = [cid for cid in clip_ids if cid not in clip_map]
        if missing:
            raise TimelineValidationError(f"Clips not found on track '{track_id}': {missing}")
        self._snapshot()
        reordered = [clip_map[cid] for cid in clip_ids]
        remaining = [c for c in track.clips if c.id not in set(clip_ids)]
        all_clips = reordered + remaining
        if ripple_pack:
            cursor = 0.0
            for c in all_clips:
                c.timeline_start = round(cursor, 4)
                cursor = c.timeline_end
        track.clips = all_clips
        self._touch_and_log("reorder_track_clips", {"track_id": track_id, "order": clip_ids}, source=source)
        return track.clips

    def remove_time_ranges(
        self,
        ranges: list[tuple[float, float]],
        track_ids: list[str] | None = None,
        ripple: bool = True,
        shift_subtitles: bool = True,
        source: str = "agent",
    ) -> dict[str, Any]:
        """Excise multiple [start, end] timeline ranges cleanly (ideal for silence removal)."""
        cleaned: list[tuple[float, float]] = []
        for s, e in sorted(ranges):
            if e - s < 0.05:
                continue
            if cleaned and s <= cleaned[-1][1]:
                cleaned[-1] = (cleaned[-1][0], max(cleaned[-1][1], e))
            else:
                cleaned.append((s, e))
        if not cleaned:
            return {"ok": True, "removed_ranges": 0, "removed_seconds": 0.0}

        self._snapshot()
        target_tracks = [
            t for t in self.project.tracks
            if (track_ids is None or t.id in track_ids) and not t.locked
        ]

        def _map_time(t: float) -> float:
            if not ripple:
                return t
            shift = 0.0
            for rs, re in cleaned:
                if t >= re:
                    shift += re - rs
                elif t > rs:
                    shift += t - rs
            return round(max(0.0, t - shift), 4)

        for track in target_tracks:
            new_clips: list[Clip] = []
            for clip in track.clips:
                segments: list[tuple[float, float]] = [(clip.timeline_start, clip.timeline_end)]
                for rs, re in cleaned:
                    next_segs: list[tuple[float, float]] = []
                    for s, e in segments:
                        if re <= s or rs >= e:
                            next_segs.append((s, e))
                        else:
                            if rs > s + 0.04:
                                next_segs.append((s, rs))
                            if re < e - 0.04:
                                next_segs.append((re, e))
                    segments = next_segs
                for idx, (seg_s, seg_e) in enumerate(segments):
                    if seg_e - seg_s < 0.05:
                        continue
                    src_s = round(clip.source_start + (seg_s - clip.timeline_start) * clip.speed, 4)
                    src_e = round(clip.source_start + (seg_e - clip.timeline_start) * clip.speed, 4)
                    data = clip.model_dump(exclude={"id", "duration", "timeline_end"})
                    if len(segments) > 1:
                        data["name"] = f"{clip.name} #{idx + 1}"
                    data["timeline_start"] = _map_time(seg_s)
                    data["source_start"] = src_s
                    data["source_end"] = src_e
                    new_clips.append(Clip.model_validate(data))
            track.clips = new_clips
            self._sort_track(track)

        if shift_subtitles and self.project.subtitles:
            updated_subs: list[SubtitleCue] = []
            for cue in self.project.subtitles:
                # Drop cues wholly inside removed ranges
                inside = any(rs <= cue.start and cue.end <= re for rs, re in cleaned)
                if inside:
                    continue
                new_start = _map_time(cue.start)
                new_end = _map_time(cue.end)
                if new_end <= new_start + 0.05:
                    new_end = round(new_start + 0.15, 4)
                new_words = []
                for w in cue.words:
                    ws = _map_time(w.start)
                    we = max(round(ws + 0.05, 4), _map_time(w.end))
                    new_words.append(w.model_copy(update={"start": ws, "end": we}))
                updated_subs.append(cue.model_copy(update={"start": new_start, "end": new_end, "words": new_words}))
            self.project.subtitles = updated_subs

        removed_total = round(sum(e - s for s, e in cleaned), 4)
        self._touch_and_log(
            "remove_time_ranges",
            {"count": len(cleaned), "removed_seconds": removed_total, "ripple": ripple},
            source=source,
            message=f"Removed {len(cleaned)} range(s) totaling {removed_total:.2f}s",
        )
        return {"ok": True, "removed_ranges": len(cleaned), "removed_seconds": removed_total}

    # ------------------------------------------------------------------
    # Effects, Transitions, Overlays, Subtitles, Markers
    # ------------------------------------------------------------------
    def add_effect(self, clip_id: str, effect: VisualEffect, source: str = "agent") -> Clip:
        track, clip = self.find_clip(clip_id)
        if track.locked or clip.locked:
            raise TimelineValidationError(f"Clip '{clip_id}' is locked.")
        self._snapshot()
        clip.effects.append(effect)
        self._touch_and_log(
            "add_effect",
            {"clip_id": clip_id, "effect": effect.type, "intensity": effect.intensity},
            source=source,
            message=f"Added effect '{effect.type}' to '{clip.name}'",
        )
        return clip

    def add_text_overlay(
        self,
        spec: TextOverlaySpec,
        timeline_start: float,
        duration: float = 4.0,
        track_id: str | None = None,
        clip_type: ClipType = "text",
        name: str | None = None,
        source: str = "agent",
    ) -> Clip:
        return self.add_clip(
            asset_id=None,
            track_id=track_id or "ov1",
            timeline_start=timeline_start,
            source_start=0.0,
            source_end=duration,
            name=name or f"Text: {spec.text[:24]}",
            clip_type=clip_type,
            text_overlay=spec,
            source=source,
        )

    def add_intro_outro(
        self,
        kind: str,
        title: str,
        subtitle: str = "",
        duration: float = 3.5,
        accent_color: str = "#6366F1",
        bg_color: str = "#0B1020",
        source: str = "agent",
    ) -> Clip:
        """Insert a full-frame animated intro card (shifting timeline right) or outro card at the end."""
        if kind not in ("intro", "outro"):
            raise TimelineValidationError("kind must be 'intro' or 'outro'.")
        self._snapshot()
        v1 = self.ensure_track("video", "v1")
        if kind == "intro":
            for tr in self.project.tracks:
                if not tr.locked:
                    for c in tr.clips:
                        c.timeline_start = round(c.timeline_start + duration, 4)
            for cue in self.project.subtitles:
                cue.start = round(cue.start + duration, 4)
                cue.end = round(cue.end + duration, 4)
                for w in cue.words:
                    w.start = round(w.start + duration, 4)
                    w.end = round(w.end + duration, 4)
            start_pos = 0.0
            style = "intro_card"
        else:
            start_pos = self._track_end(v1)
            style = "outro_card"

        spec = TextOverlaySpec(
            text=title,
            subtitle_text=subtitle,
            style=style,  # type: ignore[arg-type]
            font_size=82 if kind == "intro" else 74,
            color="#FFFFFF",
            accent_color=accent_color,
            bg_color=bg_color,
            bg_opacity=1.0,
            position="center",
            fade_in=0.4,
            fade_out=0.4,
        )
        clip = Clip(
            asset_id=None,
            track_id=v1.id,
            name=f"{kind.title()}: {title[:24]}",
            clip_type=kind,  # type: ignore[arg-type]
            timeline_start=round(start_pos, 4),
            source_start=0.0,
            source_end=round(duration, 4),
            text_overlay=spec,
        )
        v1.clips.append(clip)
        self._sort_track(v1)
        self._touch_and_log(
            "add_intro_outro",
            {"kind": kind, "title": title, "duration": duration, "clip_id": clip.id},
            source=source,
            message=f"Added {kind} card '{title}' ({duration:.1f}s)",
        )
        return clip

    def set_subtitles(
        self,
        cues: list[SubtitleCue],
        style: SubtitleStyle | None = None,
        replace: bool = True,
        source: str = "agent",
    ) -> list[SubtitleCue]:
        self._snapshot()
        if replace:
            self.project.subtitles = sorted(cues, key=lambda c: c.start)
        else:
            self.project.subtitles = sorted(self.project.subtitles + cues, key=lambda c: c.start)
        if style is not None:
            self.project.subtitle_style = style
        self._touch_and_log(
            "set_subtitles",
            {"count": len(self.project.subtitles), "preset": self.project.subtitle_style.preset},
            source=source,
            message=f"Updated subtitles ({len(self.project.subtitles)} cues)",
        )
        return self.project.subtitles

    def update_subtitle_style(self, source: str = "agent", **kwargs: Any) -> SubtitleStyle:
        self._snapshot()
        data = self.project.subtitle_style.model_dump()
        data.update({k: v for k, v in kwargs.items() if v is not None})
        self.project.subtitle_style = SubtitleStyle.model_validate(data)
        self._touch_and_log("update_subtitle_style", kwargs, source=source)
        return self.project.subtitle_style

    def update_subtitle_cue(self, cue_id: str, source: str = "agent", **kwargs: Any) -> SubtitleCue:
        self._snapshot()
        for idx, cue in enumerate(self.project.subtitles):
            if cue.id == cue_id:
                data = cue.model_dump()
                data.update({k: v for k, v in kwargs.items() if v is not None})
                updated = SubtitleCue.model_validate(data)
                self.project.subtitles[idx] = updated
                self.project.subtitles.sort(key=lambda c: c.start)
                self._touch_and_log("update_subtitle_cue", {"cue_id": cue_id}, source=source)
                return updated
        raise TimelineValidationError(f"Subtitle cue '{cue_id}' not found.")

    def delete_subtitle_cue(self, cue_id: str, source: str = "agent") -> bool:
        self._snapshot()
        before = len(self.project.subtitles)
        self.project.subtitles = [c for c in self.project.subtitles if c.id != cue_id]
        if len(self.project.subtitles) == before:
            raise TimelineValidationError(f"Subtitle cue '{cue_id}' not found.")
        self._touch_and_log("delete_subtitle_cue", {"cue_id": cue_id}, source=source)
        return True

    def add_marker(self, marker: TimelineMarker, source: str = "agent") -> TimelineMarker:
        self._snapshot()
        self.project.markers.append(marker)
        self.project.markers.sort(key=lambda m: m.time)
        self._touch_and_log("add_marker", {"label": marker.label, "time": marker.time}, source=source)
        return marker

    def clear_markers(self, marker_type: str | None = None, source: str = "agent") -> int:
        self._snapshot()
        before = len(self.project.markers)
        if marker_type:
            self.project.markers = [m for m in self.project.markers if m.marker_type != marker_type]
        else:
            self.project.markers = []
        removed = before - len(self.project.markers)
        self._touch_and_log("clear_markers", {"type": marker_type, "removed": removed}, source=source)
        return removed

    # ------------------------------------------------------------------
    # Inspection & Fail-Closed Validation
    # ------------------------------------------------------------------
    def validate_timeline(self) -> dict[str, Any]:
        """Fail-closed validation before render/export."""
        errors: list[str] = []
        warnings: list[str] = []
        active_clips = 0

        for tr in self.project.tracks:
            if not tr.visible:
                continue
            prev_end = -1.0
            for clip in sorted(tr.clips, key=lambda c: c.timeline_start):
                if not clip.enabled:
                    continue
                active_clips += 1
                if clip.asset_id:
                    asset = self.project.assets.get(clip.asset_id)
                    if asset is None:
                        errors.append(f"Clip '{clip.id}' references missing asset '{clip.asset_id}'.")
                    elif not Path(asset.path).exists():
                        errors.append(f"Source file for asset '{asset.name}' missing on disk: {asset.path}")
                elif clip.text_overlay is None and clip.motion_graphic is None:
                    errors.append(f"Clip '{clip.id}' has neither asset_id, text_overlay, nor motion_graphic.")

                if clip.timeline_start < prev_end - 0.01 and clip.transition_in.type == "none":
                    warnings.append(
                        f"Overlap on track '{tr.id}' near {clip.timeline_start:.2f}s (clip '{clip.name}')."
                    )
                prev_end = max(prev_end, clip.timeline_end)

        if active_clips == 0:
            errors.append("Timeline has no active clips to render.")

        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "active_clips": active_clips,
            "total_duration": self.project.total_duration,
        }

    def inspect_timeline(self) -> dict[str, Any]:
        """Compact, AI-friendly snapshot of the entire timeline state."""
        validation = self.validate_timeline()
        tracks_summary = []
        for tr in self.project.tracks:
            tracks_summary.append(
                {
                    "id": tr.id,
                    "name": tr.name,
                    "type": tr.track_type,
                    "muted": tr.muted,
                    "solo": tr.solo,
                    "volume": tr.volume,
                    "clip_count": len(tr.clips),
                    "clips": [
                        {
                            "id": c.id,
                            "name": c.name,
                            "type": c.clip_type,
                            "asset_id": c.asset_id,
                            "timeline_start": c.timeline_start,
                            "timeline_end": c.timeline_end,
                            "duration": c.duration,
                            "source_start": c.source_start,
                            "source_end": c.source_end,
                            "speed": c.speed,
                            "effects": [e.type for e in c.effects],
                            "color_preset": c.color_grade.preset,
                            "animation": c.animation.type,
                            "transition_in": c.transition_in.type,
                            "transition_out": c.transition_out.type,
                            "audio_volume": c.audio.volume,
                            "audio_muted": c.audio.muted,
                            "denoise": c.audio.denoise,
                            "normalize": c.audio.normalize,
                            "enabled": c.enabled,
                        }
                        for c in tr.clips
                    ],
                }
            )
        return {
            "project_id": self.project.id,
            "project_name": self.project.name,
            "settings": self.project.settings.model_dump(),
            "total_duration": self.project.total_duration,
            "asset_count": len(self.project.assets),
            "assets": [
                {
                    "id": a.id,
                    "name": a.name,
                    "media_type": a.media_type,
                    "category": a.category,
                    "duration": a.duration,
                    "resolution": f"{a.width}x{a.height}" if a.width else None,
                    "fps": a.fps,
                    "has_audio": a.has_audio,
                    "tags": a.tags,
                }
                for a in self.project.assets.values()
            ],
            "tracks": tracks_summary,
            "subtitle_count": len(self.project.subtitles),
            "subtitle_preset": self.project.subtitle_style.preset,
            "marker_count": len(self.project.markers),
            "markers": [m.model_dump() for m in self.project.markers[:50]],
            "history": self.history_status,
            "validation": validation,
        }
