"""Pydantic v2 domain models representing the AI Video Studio project and timeline."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field, computed_field, model_validator


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _uid(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:10]}"


MediaType = Literal["video", "audio", "image"]
MediaCategory = Literal[
    "uncategorized",
    "gameplay",
    "talking_head",
    "broll",
    "music",
    "sfx",
    "voiceover",
    "image",
    "graphic",
]
TrackType = Literal["video", "overlay", "audio", "subtitle"]
ClipType = Literal["video", "audio", "image", "text", "intro", "outro", "motion_graphic"]
ColorPreset = Literal[
    "none",
    "cinematic",
    "cinematic_teal_orange",
    "noir_contrast",
    "golden_hour",
    "cyberpunk_neon",
    "vintage_35mm",
    "vibrant",
    "warm",
    "cool",
    "bw",
    "vintage",
    "gaming_hdr",
]
AnimationType = Literal[
    "none",
    "zoom_in",
    "zoom_out",
    "pan_left",
    "pan_right",
    "pan_up",
    "pan_down",
    "ken_burns",
    "punch_in",
    "smart_reframe",
]
EffectType = Literal[
    "blur",
    "sharpen",
    "vignette",
    "grain",
    "grayscale",
    "sepia",
    "negate",
    "mirror",
    "edge_glow",
    "fade_in",
    "fade_out",
    "camera_shake",
    "glitch",
    "impact_flash",
    "cinematic_bars",
    "bloom_glow",
    "chromatic_aberration",
]
TransitionType = Literal[
    "none",
    "fade",
    "dissolve",
    "wipeleft",
    "wiperight",
    "wipeup",
    "wipedown",
    "slideleft",
    "slideright",
    "circleopen",
    "circleclose",
    "smoothleft",
    "smoothright",
    "zoomin",
    "pixelize",
    "fadeblack",
    "fadewhite",
]
ReframeMode = Literal["fit", "fill", "smart_reframe", "blur_bg", "gameplay_split"]
SubtitlePreset = Literal[
    "hormozi_pop",
    "gaming_neon",
    "mrbeast_impact",
    "iman_clean",
    "tiktok_bold",
    "karaoke_highlight",
    "youtube_clean",
    "instagram_modern",
    "cinematic_minimal",
    "custom",
]
MotionGraphicType = Literal[
    "impact_title",
    "kinetic_typography",
    "beat_pulse_text",
    "kill_notification",
    "health_bar_hud",
    "score_counter",
    "victory_banner",
    "particle_burst",
    "impact_flash",
    "animated_mask_reveal",
    "stat_bar_chart",
    "comparison_card",
    "animated_callout",
    "cinematic_intro",
    "cinematic_outro",
    "animated_lower_third",
    "logo_reveal",
]
TextOverlayStyle = Literal[
    "title",
    "lower_third",
    "callout",
    "badge",
    "intro_card",
    "outro_card",
    "watermark",
]


class ColorGrade(BaseModel):
    brightness: float = Field(default=0.0, ge=-1.0, le=1.0)
    contrast: float = Field(default=1.0, ge=0.0, le=3.0)
    saturation: float = Field(default=1.0, ge=0.0, le=3.0)
    gamma: float = Field(default=1.0, ge=0.1, le=5.0)
    hue: float = Field(default=0.0, ge=-180.0, le=180.0)
    temperature: float = Field(default=0.0, ge=-1.0, le=1.0)
    preset: ColorPreset = "none"


class TransformSettings(BaseModel):
    scale: float = Field(default=1.0, ge=0.1, le=5.0)
    x: float = Field(default=0.0, description="Horizontal offset in output pixels")
    y: float = Field(default=0.0, description="Vertical offset in output pixels")
    rotation: float = Field(default=0.0, ge=-360.0, le=360.0)
    opacity: float = Field(default=1.0, ge=0.0, le=1.0)
    flip_h: bool = False
    flip_v: bool = False


class CropSettings(BaseModel):
    enabled: bool = False
    x: float = Field(default=0.0, ge=0.0, le=1.0)
    y: float = Field(default=0.0, ge=0.0, le=1.0)
    width: float = Field(default=1.0, gt=0.0, le=1.0)
    height: float = Field(default=1.0, gt=0.0, le=1.0)


class AnimationSettings(BaseModel):
    type: AnimationType = "none"
    intensity: float = Field(default=0.15, ge=0.0, le=1.0)
    keyframes: list[dict[str, Any]] = Field(default_factory=list)


class VisualEffect(BaseModel):
    id: str = Field(default_factory=lambda: _uid("fx"))
    type: EffectType
    intensity: float = Field(default=0.5, ge=0.0, le=1.0)
    params: dict[str, Any] = Field(default_factory=dict)


class TransitionSpec(BaseModel):
    type: TransitionType = "none"
    duration: float = Field(default=0.5, ge=0.05, le=5.0)


class AudioClipSettings(BaseModel):
    volume: float = Field(default=1.0, ge=0.0, le=4.0)
    muted: bool = False
    fade_in: float = Field(default=0.0, ge=0.0, le=30.0)
    fade_out: float = Field(default=0.0, ge=0.0, le=30.0)
    denoise: bool = False
    denoise_strength: float = Field(default=0.5, ge=0.0, le=1.0)
    normalize: bool = False
    target_lufs: float = Field(default=-14.0, ge=-28.0, le=-6.0)
    sync_offset: float = Field(default=0.0, ge=-10.0, le=10.0)
    duck_under_speech: bool = False
    duck_amount_db: float = Field(default=-12.0, ge=-30.0, le=-2.0)


class TextOverlaySpec(BaseModel):
    text: str = Field(min_length=1, max_length=400)
    subtitle_text: str = Field(default="", max_length=400)
    style: TextOverlayStyle = "title"
    font_size: int = Field(default=64, ge=14, le=240)
    color: str = "#FFFFFF"
    accent_color: str = "#6366F1"
    bg_color: str = "#0F172A"
    bg_opacity: float = Field(default=0.82, ge=0.0, le=1.0)
    position: Literal[
        "top",
        "center",
        "bottom",
        "top_left",
        "top_right",
        "bottom_left",
        "bottom_right",
        "custom",
    ] = "center"
    x: float = Field(default=0.5, ge=0.0, le=1.0)
    y: float = Field(default=0.5, ge=0.0, le=1.0)
    fade_in: float = Field(default=0.25, ge=0.0, le=5.0)
    fade_out: float = Field(default=0.25, ge=0.0, le=5.0)


class MotionGraphicSpec(BaseModel):
    graphic_type: MotionGraphicType = "impact_title"
    title: str = Field(default="PERFECT TIMING", max_length=240)
    subtitle: str = Field(default="", max_length=240)
    primary_color: str = "#FFFFFF"
    accent_color: str = "#FACC15"
    bg_color: str = "#0B1020"
    font_size: int = Field(default=76, ge=18, le=240)
    position: Literal[
        "top",
        "center",
        "bottom",
        "top_left",
        "top_right",
        "bottom_left",
        "bottom_right",
        "custom",
    ] = "center"
    x: float = Field(default=0.5, ge=0.0, le=1.0)
    y: float = Field(default=0.5, ge=0.0, le=1.0)
    intensity: float = Field(default=0.85, ge=0.1, le=1.5)
    particles: bool = True
    seed: int = 42
    params: dict[str, Any] = Field(default_factory=dict)
    rendered_path: str | None = None
    rendered_size: tuple[int, int] | None = None
    preview_frame_path: str | None = None


class SubtitleWord(BaseModel):
    word: str
    start: float = Field(ge=0.0)
    end: float = Field(ge=0.0)
    probability: float = Field(default=1.0, ge=0.0, le=1.0)


class SubtitleCue(BaseModel):
    id: str = Field(default_factory=lambda: _uid("sub"))
    start: float = Field(ge=0.0)
    end: float = Field(gt=0.0)
    text: str
    words: list[SubtitleWord] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_range(self) -> SubtitleCue:
        if self.end <= self.start:
            self.end = round(self.start + 0.1, 3)
        return self


class SubtitleStyle(BaseModel):
    preset: SubtitlePreset = "tiktok_bold"
    font_name: str = "Segoe UI"
    font_size: int = Field(default=54, ge=16, le=160)
    primary_color: str = "#FFFFFF"
    highlight_color: str = "#FACC15"
    outline_color: str = "#000000"
    back_color: str = "#000000"
    outline_width: int = Field(default=4, ge=0, le=12)
    shadow: int = Field(default=2, ge=0, le=10)
    alignment: int = Field(default=2, ge=1, le=9)
    margin_v: int = Field(default=90, ge=10, le=600)
    uppercase: bool = False
    max_words_per_line: int = Field(default=4, ge=1, le=14)
    burn_in: bool = True
    keyword_emphasis: bool = True
    emphasis_color: str = "#22C55E"
    bounce_animation: bool = True


class MediaAsset(BaseModel):
    id: str = Field(default_factory=lambda: _uid("asset"))
    name: str
    path: str
    media_type: MediaType
    category: MediaCategory = "uncategorized"
    duration: float = Field(default=5.0, ge=0.0)
    width: int = 0
    height: int = 0
    fps: float = 0.0
    has_audio: bool = False
    audio_channels: int = 0
    sample_rate: int = 0
    bitrate: int = 0
    file_size: int = 0
    codec_video: str = ""
    codec_audio: str = ""
    thumbnail_path: str | None = None
    waveform_peaks: list[float] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    analysis: dict[str, Any] = Field(default_factory=dict)
    imported_at: str = Field(default_factory=_now_iso)


class Clip(BaseModel):
    id: str = Field(default_factory=lambda: _uid("clip"))
    asset_id: str | None = None
    track_id: str
    name: str
    clip_type: ClipType = "video"
    timeline_start: float = Field(default=0.0, ge=0.0)
    source_start: float = Field(default=0.0, ge=0.0)
    source_end: float = Field(default=5.0, gt=0.0)
    speed: float = Field(default=1.0, ge=0.25, le=8.0)
    transform: TransformSettings = Field(default_factory=TransformSettings)
    crop: CropSettings = Field(default_factory=CropSettings)
    color_grade: ColorGrade = Field(default_factory=ColorGrade)
    effects: list[VisualEffect] = Field(default_factory=list)
    animation: AnimationSettings = Field(default_factory=AnimationSettings)
    transition_in: TransitionSpec = Field(default_factory=TransitionSpec)
    transition_out: TransitionSpec = Field(default_factory=TransitionSpec)
    audio: AudioClipSettings = Field(default_factory=AudioClipSettings)
    text_overlay: TextOverlaySpec | None = None
    motion_graphic: MotionGraphicSpec | None = None
    speed_ramp: list[dict[str, float]] = Field(default_factory=list)
    locked: bool = False
    enabled: bool = True
    notes: str = ""

    @model_validator(mode="after")
    def _validate_source_range(self) -> Clip:
        if self.source_end <= self.source_start:
            raise ValueError(
                f"Clip '{self.name}' source_end ({self.source_end}) must be greater than source_start ({self.source_start})."
            )
        return self

    @computed_field  # type: ignore[prop-decorator]
    @property
    def duration(self) -> float:
        return round((self.source_end - self.source_start) / self.speed, 4)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def timeline_end(self) -> float:
        return round(self.timeline_start + self.duration, 4)


class Track(BaseModel):
    id: str = Field(default_factory=lambda: _uid("trk"))
    name: str
    track_type: TrackType
    index: int = 0
    volume: float = Field(default=1.0, ge=0.0, le=4.0)
    muted: bool = False
    solo: bool = False
    locked: bool = False
    visible: bool = True
    clips: list[Clip] = Field(default_factory=list)


class TimelineMarker(BaseModel):
    id: str = Field(default_factory=lambda: _uid("mrk"))
    time: float = Field(ge=0.0)
    end_time: float | None = Field(default=None, ge=0.0)
    label: str
    marker_type: Literal["scene", "highlight", "chapter", "silence", "note"] = "note"
    score: float = Field(default=0.0, ge=0.0, le=1.0)
    color: str = "#6366F1"
    metadata: dict[str, Any] = Field(default_factory=dict)


class ExportProfile(BaseModel):
    id: str
    name: str
    platform: Literal["youtube", "tiktok", "instagram", "custom"]
    width: int = Field(ge=160, le=7680)
    height: int = Field(ge=160, le=4320)
    fps: float = Field(default=30.0, ge=10.0, le=120.0)
    video_codec: str = "h264"
    audio_codec: str = "aac"
    video_bitrate: str | None = "12M"
    audio_bitrate: str = "192k"
    crf: int = Field(default=18, ge=10, le=40)
    preset: str = "medium"
    pixel_format: str = "yuv420p"
    container: Literal["mp4", "mov", "mkv", "webm"] = "mp4"
    aspect_ratio: str = "16:9"
    target_lufs: float = -14.0
    burn_subtitles: bool = False
    subtitle_preset: SubtitlePreset = "youtube_clean"
    reframe_mode: ReframeMode = "fit"
    use_hw_accel: bool = True
    description: str = ""
    custom: bool = False


class ProjectSettings(BaseModel):
    width: int = Field(default=1920, ge=160, le=7680)
    height: int = Field(default=1080, ge=160, le=4320)
    fps: float = Field(default=30.0, ge=10.0, le=120.0)
    sample_rate: int = Field(default=48000, ge=8000, le=96000)
    background_color: str = "#000000"
    target_platform: Literal["youtube", "tiktok", "instagram", "custom"] = "youtube"
    reframe_mode: ReframeMode = "fit"
    auto_duck_music: bool = True
    master_normalize: bool = True
    master_target_lufs: float = -14.0


class OperationLogEntry(BaseModel):
    id: str = Field(default_factory=lambda: _uid("op"))
    timestamp: str = Field(default_factory=_now_iso)
    source: Literal["agent", "api", "cli", "mcp", "gui", "system"] = "agent"
    action: str
    params: dict[str, Any] = Field(default_factory=dict)
    status: Literal["ok", "error", "warning"] = "ok"
    message: str = ""


class Project(BaseModel):
    id: str = Field(default_factory=lambda: _uid("proj"))
    name: str = "Untitled Studio Project"
    schema_version: str = "1.0.0"
    created_at: str = Field(default_factory=_now_iso)
    updated_at: str = Field(default_factory=_now_iso)
    settings: ProjectSettings = Field(default_factory=ProjectSettings)
    assets: dict[str, MediaAsset] = Field(default_factory=dict)
    tracks: list[Track] = Field(default_factory=list)
    subtitles: list[SubtitleCue] = Field(default_factory=list)
    subtitle_style: SubtitleStyle = Field(default_factory=SubtitleStyle)
    markers: list[TimelineMarker] = Field(default_factory=list)
    operation_log: list[OperationLogEntry] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def total_duration(self) -> float:
        ends = [
            clip.timeline_end
            for track in self.tracks
            if track.visible
            for clip in track.clips
            if clip.enabled
        ]
        if self.subtitles:
            ends.append(max(c.end for c in self.subtitles))
        return round(max(ends) if ends else 0.0, 4)


def create_default_project(
    name: str = "AI Video Studio Project",
    width: int = 1920,
    height: int = 1080,
    fps: float = 30.0,
    target_platform: Literal["youtube", "tiktok", "instagram", "custom"] = "youtube",
) -> Project:
    """Create a fresh project pre-populated with standard multi-track NLE lanes."""
    return Project(
        name=name,
        settings=ProjectSettings(
            width=width,
            height=height,
            fps=fps,
            target_platform=target_platform,
        ),
        tracks=[
            Track(id="v1", name="Video 1 (Main)", track_type="video", index=0),
            Track(id="v2", name="Video 2 (B-Roll / PIP)", track_type="video", index=1),
            Track(id="ov1", name="Graphics & Titles", track_type="overlay", index=2),
            Track(id="a1", name="Audio 1 (Voice / Main)", track_type="audio", index=3),
            Track(id="a2", name="Audio 2 (Music / SFX)", track_type="audio", index=4, volume=0.35),
        ],
    )
