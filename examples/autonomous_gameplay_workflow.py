"""Example 1: Autonomous end-to-end YouTube + TikTok + Instagram production from a raw media folder."""

from __future__ import annotations

import json
from pathlib import Path

from ai_video_studio.automation.sdk import StudioController
from ai_video_studio.config import EXPORTS_DIR, TEST_ASSETS_DIR


def main() -> None:
    studio = StudioController(exports_dir=EXPORTS_DIR / "example_run")
    report = studio.produce_full_package(
        folder_path=TEST_ASSETS_DIR,
        project_name="Gameplay Demo Autonomous",
        youtube_profile="youtube_1080p",
        vertical_profiles=["tiktok_vertical", "instagram_reels"],
        generate_captions=True,
        remove_dead_air=True,
        max_vertical_clips=1,
    )
    print(json.dumps(report, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
