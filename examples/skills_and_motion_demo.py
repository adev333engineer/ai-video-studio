"""Executable demo showcasing AI Video Studio v2.0:
- Multi-skill orchestration (Gameplay Editing + Advanced Kinetic Subtitles + Viral Clips)
- Programmatic RGBA Motion Graphics ('PERFECT TIMING' synchronized impact combo)
- Procedural SFX synthesis & Editable Templates
- Verified 16:9 + 9:16 exports
"""

from __future__ import annotations

import json
from pathlib import Path

from ai_video_studio.automation.sdk import StudioController

WORKSPACE = Path(__file__).resolve().parent.parent


def main() -> None:
    gameplay = WORKSPACE / "test_assets" / "gameplay_demo.mp4"
    if not gameplay.exists():
        raise FileNotFoundError(f"Expected demo asset at {gameplay}")

    out_dir = WORKSPACE / "exports" / "demo_v2"
    out_dir.mkdir(parents=True, exist_ok=True)

    studio = StudioController(exports_dir=out_dir)
    studio.new_project("AI_Video_Studio_v2_Demo", width=1280, height=720, fps=30, target_platform="youtube")

    imp = studio.import_media(gameplay, add_to_timeline=True)
    aid = imp["asset"]["id"]
    studio.analyze_asset(aid)

    # Seed punchy captions so demo runs fast offline without waiting for large model downloads
    studio.add_subtitles(
        [
            {"start": 0.3, "end": 2.3, "text": "Wait for the perfect timing clutch right here!"},
            {"start": 2.4, "end": 4.8, "text": "Boom! Insane headshot combo for the victory!"},
        ],
        preset="gaming_neon",
    )

    # 1. Run multi-skill orchestration (Gameplay Editing + Advanced Subtitles)
    orch = studio.orchestrate_skills(
        goal="Gameplay hype montage with gaming_neon kinetic captions",
        skill_ids=["gameplay_editing", "advanced_subtitles"],
        params_by_skill={
            "gameplay_editing": {
                "asset_id": aid,
                "color_preset": "gaming_hdr",
                "remove_dead_air": False,
                "impact_text": "PERFECT TIMING",
                "add_kill_notification": True,
                "add_victory_banner": True,
                "add_sfx": True,
            },
            "advanced_subtitles": {
                "preset": "gaming_neon",
                "keyword_emphasis": True,
                "bounce_animation": True,
                "export_formats": ["ass", "srt"],
            },
        },
    )

    # 2. Export verified 16:9 YouTube master
    yt = studio.export_video(
        output_path=out_dir / "demo_v2_gameplay_16x9.mp4",
        width=1280,
        height=720,
        fps=30,
        burn_subtitles=True,
    )

    # 3. Export verified 9:16 TikTok clip via ViralClipsSkill (mandatory captions)
    viral = studio.run_skill(
        "viral_clips",
        asset_id=aid,
        clip_duration=4.8,
        max_clips=1,
        subtitle_preset="hormozi_pop",
        versions=["tiktok_vertical"],
        export_files=True,
    )

    print(
        json.dumps(
            {
                "ok": orch["ok"] and yt["ok"] and viral["ok"],
                "youtube_export": yt["output_path"],
                "viral_exports": viral["artifacts"].get("exports", []),
                "telemetry": studio.get_improvement_report(),
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
