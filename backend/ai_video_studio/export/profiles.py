"""Platform export profiles for YouTube, TikTok, Instagram, and user-defined custom platforms."""

from __future__ import annotations

import json
from pathlib import Path

from ..config import CUSTOM_PROFILES_PATH
from ..core.models import ExportProfile

BUILTIN_PROFILES: list[ExportProfile] = [
    ExportProfile(
        id="youtube_1080p",
        name="YouTube 1080p Full HD (16:9)",
        platform="youtube",
        width=1920,
        height=1080,
        fps=30.0,
        video_codec="h264",
        audio_codec="aac",
        video_bitrate="12M",
        audio_bitrate="192k",
        crf=18,
        preset="medium",
        container="mp4",
        aspect_ratio="16:9",
        target_lufs=-14.0,
        burn_subtitles=False,
        subtitle_preset="youtube_clean",
        reframe_mode="fit",
        description="Standard YouTube long-form video (tutorials, gameplay, documentaries, reviews).",
    ),
    ExportProfile(
        id="youtube_1080p60",
        name="YouTube 1080p 60fps Gaming (16:9)",
        platform="youtube",
        width=1920,
        height=1080,
        fps=60.0,
        video_codec="h264",
        audio_codec="aac",
        video_bitrate="16M",
        audio_bitrate="256k",
        crf=17,
        preset="medium",
        container="mp4",
        aspect_ratio="16:9",
        target_lufs=-14.0,
        burn_subtitles=False,
        subtitle_preset="youtube_clean",
        reframe_mode="fit",
        description="High-framerate 60fps profile optimized for crisp gameplay footage.",
    ),
    ExportProfile(
        id="youtube_4k",
        name="YouTube 4K UHD (16:9)",
        platform="youtube",
        width=3840,
        height=2160,
        fps=30.0,
        video_codec="hevc",
        audio_codec="aac",
        video_bitrate="35M",
        audio_bitrate="256k",
        crf=17,
        preset="medium",
        container="mp4",
        aspect_ratio="16:9",
        target_lufs=-14.0,
        burn_subtitles=False,
        subtitle_preset="youtube_clean",
        reframe_mode="fit",
        description="4K UHD YouTube export using HEVC/NVENC when supported.",
    ),
    ExportProfile(
        id="tiktok_vertical",
        name="TikTok Vertical HD (9:16)",
        platform="tiktok",
        width=1080,
        height=1920,
        fps=30.0,
        video_codec="h264",
        audio_codec="aac",
        video_bitrate="10M",
        audio_bitrate="192k",
        crf=18,
        preset="fast",
        container="mp4",
        aspect_ratio="9:16",
        target_lufs=-14.0,
        burn_subtitles=True,
        subtitle_preset="tiktok_bold",
        reframe_mode="smart_reframe",
        description="Dynamic 9:16 mobile vertical clip with bold word-highlighted subtitles.",
    ),
    ExportProfile(
        id="tiktok_gameplay_split",
        name="TikTok Gameplay Split-Cam (9:16)",
        platform="tiktok",
        width=1080,
        height=1920,
        fps=60.0,
        video_codec="h264",
        audio_codec="aac",
        video_bitrate="12M",
        audio_bitrate="192k",
        crf=18,
        preset="fast",
        container="mp4",
        aspect_ratio="9:16",
        target_lufs=-14.0,
        burn_subtitles=True,
        subtitle_preset="karaoke_highlight",
        reframe_mode="gameplay_split",
        description="Stacks top facecam + bottom gameplay action in 9:16 vertical format with karaoke captions.",
    ),
    ExportProfile(
        id="instagram_reels",
        name="Instagram Reels (9:16)",
        platform="instagram",
        width=1080,
        height=1920,
        fps=30.0,
        video_codec="h264",
        audio_codec="aac",
        video_bitrate="10M",
        audio_bitrate="192k",
        crf=18,
        preset="fast",
        container="mp4",
        aspect_ratio="9:16",
        target_lufs=-14.0,
        burn_subtitles=True,
        subtitle_preset="instagram_modern",
        reframe_mode="smart_reframe",
        description="Instagram Reels vertical 1080x1920 with modern styled captions.",
    ),
    ExportProfile(
        id="instagram_stories",
        name="Instagram Stories (9:16)",
        platform="instagram",
        width=1080,
        height=1920,
        fps=30.0,
        video_codec="h264",
        audio_codec="aac",
        video_bitrate="8M",
        audio_bitrate="160k",
        crf=20,
        preset="fast",
        container="mp4",
        aspect_ratio="9:16",
        target_lufs=-14.0,
        burn_subtitles=True,
        subtitle_preset="instagram_modern",
        reframe_mode="blur_bg",
        description="Fast-loading 9:16 Story format with stylized blurred background framing.",
    ),
    ExportProfile(
        id="instagram_square",
        name="Instagram Feed Square (1:1)",
        platform="instagram",
        width=1080,
        height=1080,
        fps=30.0,
        video_codec="h264",
        audio_codec="aac",
        video_bitrate="8M",
        audio_bitrate="192k",
        crf=19,
        preset="medium",
        container="mp4",
        aspect_ratio="1:1",
        target_lufs=-14.0,
        burn_subtitles=True,
        subtitle_preset="instagram_modern",
        reframe_mode="fill",
        description="Classic 1:1 square Instagram feed post.",
    ),
]


def get_builtin_profiles() -> list[ExportProfile]:
    return [p.model_copy(deep=True) for p in BUILTIN_PROFILES]


class ProfileManager:
    """Loads built-in platform profiles and persists custom platform profiles."""

    def __init__(self, custom_path: Path | None = None) -> None:
        self.custom_path = custom_path or CUSTOM_PROFILES_PATH

    def _load_custom(self) -> list[ExportProfile]:
        if not self.custom_path.exists():
            return []
        try:
            raw = json.loads(self.custom_path.read_text(encoding="utf-8"))
            return [ExportProfile.model_validate(item) for item in raw]
        except Exception:
            return []

    def _save_custom(self, profiles: list[ExportProfile]) -> None:
        self.custom_path.parent.mkdir(parents=True, exist_ok=True)
        payload = [p.model_dump() for p in profiles]
        self.custom_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def list_profiles(self) -> list[ExportProfile]:
        return get_builtin_profiles() + self._load_custom()

    def get(self, profile_id: str) -> ExportProfile:
        for p in self.list_profiles():
            if p.id == profile_id:
                return p
        raise KeyError(f"Export profile '{profile_id}' not found.")

    def save_custom_profile(self, profile: ExportProfile) -> ExportProfile:
        profile.custom = True
        customs = [p for p in self._load_custom() if p.id != profile.id]
        customs.append(profile)
        self._save_custom(customs)
        return profile

    def delete_custom_profile(self, profile_id: str) -> bool:
        customs = self._load_custom()
        remaining = [p for p in customs if p.id != profile_id]
        if len(remaining) == len(customs):
            return False
        self._save_custom(remaining)
        return True
