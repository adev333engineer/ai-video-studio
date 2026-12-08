"""Reusable workflow runner for AI Video Studio v2.0 (Skills + Motion Graphics).

Usage:
    uv run python "AI Video Studio/scripts/run_evolution_workflow.py" --input test_assets/gameplay_demo.mp4 --mode gameplay
    uv run python "AI Video Studio/scripts/run_evolution_workflow.py" --input test_assets/gameplay_demo.mp4 --mode cinematic
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ai_video_studio.automation.sdk import StudioController


def main() -> None:
    parser = argparse.ArgumentParser(description="Run an AI Video Studio v2.0 multi-skill workflow.")
    parser.add_argument("--input", required=True, help="Path to source video file.")
    parser.add_argument(
        "--mode",
        choices=["gameplay", "viral", "youtube", "cinematic"],
        default="gameplay",
        help="Preset orchestration mode.",
    )
    parser.add_argument("--impact-title", default="PERFECT TIMING", help="Impact motion graphic title.")
    parser.add_argument("--export-profile", default="youtube_1080p", help="Final export profile ID.")
    parser.add_argument("--output-name", default=None, help="Output file stem.")
    args = parser.parse_args()

    src = Path(args.input).resolve()
    if not src.exists():
        raise FileNotFoundError(f"Source video not found: {src}")

    studio = StudioController()
    studio.new_project(name=f"Workflow_{args.mode}_{src.stem}", width=1920, height=1080, fps=30)
    imported = studio.import_media(str(src), add_to_timeline=True)
    asset_id = imported["asset"]["id"]
    studio.analyze_asset(asset_id)

    if args.mode == "gameplay":
        orch = studio.orchestrate_skills(
            goal=f"Gameplay hype edit with {args.impact_title} and gaming_neon subtitles",
            skill_ids=["gameplay_editing", "advanced_subtitles"],
            params_by_skill={
                "gameplay_editing": {"asset_id": asset_id, "color_preset": "gaming_hdr", "impact_text": args.impact_title},
                "advanced_subtitles": {"preset": "gaming_neon", "keyword_emphasis": True, "bounce_animation": True},
            },
        )
    elif args.mode == "viral":
        orch = studio.orchestrate_skills(
            goal="High-retention vertical short with mandatory subtitles",
            skill_ids=["advanced_subtitles", "viral_clips"],
            params_by_skill={
                "advanced_subtitles": {"preset": "hormozi_pop", "keyword_emphasis": True},
                "viral_clips": {"asset_id": asset_id, "versions": ["tiktok_vertical"], "max_clips": 1, "export_files": True},
            },
        )
    elif args.mode == "youtube":
        orch = studio.orchestrate_skills(
            goal="Structured YouTube long-form video with chapters and clean subtitles",
            skill_ids=["youtube_longform", "advanced_subtitles"],
            params_by_skill={
                "youtube_longform": {"add_cold_open": True, "add_intro": True, "add_outro": True},
                "advanced_subtitles": {"preset": "mrbeast_impact"},
            },
        )
    else:
        orch = studio.orchestrate_skills(
            goal="Cinematic edit with beat sync and teal-orange look",
            skill_ids=["cinematic_editing"],
            params_by_skill={
                "cinematic_editing": {"color_preset": "cinematic_teal_orange", "letterbox": True, "beat_sync_title": args.impact_title},
            },
        )

    out_path = studio.exports_dir / f"{args.output_name or f'{src.stem}_{args.mode}_v2'}.mp4"
    export = studio.export_video(
        output_path=out_path,
        profile_id=args.export_profile,
        burn_subtitles=True,
    )
    print(json.dumps({"ok": True, "orchestration": orch, "export": export}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
