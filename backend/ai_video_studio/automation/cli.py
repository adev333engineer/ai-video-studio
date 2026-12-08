"""JSON-outputting CLI for Antigravity and shell automation of AI Video Studio."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from .sdk import StudioController


def _emit(data: Any) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False, default=str))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="studio-cli", description="AI Video Studio — Autonomous CLI")
    p.add_argument("--project", "-p", help="Project ID or path to project.json to load before running command")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("hardware", help="Inspect FFmpeg and GPU hardware capabilities")
    sub.add_parser("list-projects", help="List saved projects")
    sub.add_parser("list-profiles", help="List export platform profiles")
    sub.add_parser("inspect", help="Inspect full timeline JSON summary")
    sub.add_parser("validate", help="Validate timeline before export")
    sub.add_parser("recommend", help="Generate AI edit recommendations")
    sub.add_parser("undo", help="Undo last operation")
    sub.add_parser("redo", help="Redo last undone operation")

    c_new = sub.add_parser("new-project", help="Create a new project")
    c_new.add_argument("--name", default="AI Video Studio Project")
    c_new.add_argument("--width", type=int, default=1920)
    c_new.add_argument("--height", type=int, default=1080)
    c_new.add_argument("--fps", type=float, default=30.0)
    c_new.add_argument("--platform", default="youtube")

    c_imp = sub.add_parser("import", help="Import a media file")
    c_imp.add_argument("path")
    c_imp.add_argument("--add", action="store_true", help="Immediately add to timeline")
    c_imp.add_argument("--track", default=None)

    c_dir = sub.add_parser("import-folder", help="Import all media in a folder")
    c_dir.add_argument("folder")
    c_dir.add_argument("--analyze", action="store_true")

    c_an = sub.add_parser("analyze", help="Analyze all assets (scenes, silences, highlights, loudness)")
    c_an.add_argument("--asset-id", default=None)

    c_sub = sub.add_parser("subtitles", help="Auto-transcribe and generate subtitles")
    c_sub.add_argument("--asset-id", default=None)
    c_sub.add_argument("--language", default=None)
    c_sub.add_argument("--model", default="tiny")
    c_sub.add_argument("--preset", default="tiktok_bold")

    c_sil = sub.add_parser("remove-silences", help="Detect and remove dead-air silences")
    c_sil.add_argument("--noise-db", type=float, default=-35.0)
    c_sil.add_argument("--min-duration", type=float, default=0.6)

    c_nl = sub.add_parser("instruct", help="Execute a natural language editing instruction")
    c_nl.add_argument("prompt")
    c_nl.add_argument("--dry-run", action="store_true")

    c_exp = sub.add_parser("export", help="Export project video")
    c_exp.add_argument("--profile", default="youtube_1080p")
    c_exp.add_argument("--output", default=None)
    c_exp.add_argument("--start", type=float, default=None)
    c_exp.add_argument("--end", type=float, default=None)
    c_exp.add_argument("--burn-subtitles", action="store_true", default=None)

    c_pkg = sub.add_parser("produce-package", help="Autonomous end-to-end YouTube + TikTok + Instagram production")
    c_pkg.add_argument("folder")
    c_pkg.add_argument("--name", default="Autonomous Video Package")
    c_pkg.add_argument("--youtube-profile", default="youtube_1080p")
    c_pkg.add_argument("--no-captions", action="store_true")

    c_rec = sub.add_parser("recover", help="Recover latest autosave snapshot for a project ID")
    c_rec.add_argument("project_id")

    c_sb = sub.add_parser("storyboard", help="Generate timestamped visual contact sheet PNG")
    c_sb.add_argument("target")
    c_sb.add_argument("--frames", type=int, default=9)
    c_sb.add_argument("--output", default=None)

    c_ver = sub.add_parser("verify", help="Verify exported video integrity with ffprobe")
    c_ver.add_argument("file_path")

    sub.add_parser("list-skills", help="List registered specialized editing skills")
    sub.add_parser("list-motion", help="List programmatic motion graphics and SFX catalogs")
    sub.add_parser("list-templates", help="List editable templates and presets")
    sub.add_parser("telemetry", help="Get autonomous workflow self-improvement report")

    c_sk = sub.add_parser("run-skill", help="Run a specialized skill (gameplay_editing, viral_clips, youtube_longform, cinematic_editing, advanced_subtitles)")
    c_sk.add_argument("skill_id")
    c_sk.add_argument("--params", default="{}", help="JSON parameter overrides")

    c_or = sub.add_parser("orchestrate", help="Orchestrate multiple skills from a natural-language goal")
    c_or.add_argument("goal")
    c_or.add_argument("--skills", nargs="*", default=None)

    c_mg = sub.add_parser("motion-graphic", help="Generate and insert an animated RGBA motion graphic")
    c_mg.add_argument("graphic_type")
    c_mg.add_argument("--title", default="PERFECT TIMING")
    c_mg.add_argument("--subtitle", default="")
    c_mg.add_argument("--start", type=float, default=0.0)
    c_mg.add_argument("--duration", type=float, default=None)
    c_mg.add_argument("--accent", default="#FACC15")
    c_mg.add_argument("--sfx", default=None)

    c_imp_m = sub.add_parser("impact", help="Insert a synchronized impact title + particles + camera shake + flash + boom SFX")
    c_imp_m.add_argument("text")
    c_imp_m.add_argument("--start", type=float, default=0.0)
    c_imp_m.add_argument("--duration", type=float, default=2.2)
    c_imp_m.add_argument("--accent", default="#FACC15")

    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    ctrl = StudioController()

    try:
        if args.project:
            ctrl.load_project(args.project)

        cmd = args.command
        if cmd == "hardware":
            _emit(ctrl.get_hardware_info())
        elif cmd == "list-projects":
            _emit(ctrl.list_projects())
        elif cmd == "list-profiles":
            _emit(ctrl.list_export_profiles())
        elif cmd == "new-project":
            _emit(ctrl.new_project(args.name, args.width, args.height, args.fps, args.platform))
        elif cmd == "inspect":
            _emit(ctrl.inspect_timeline())
        elif cmd == "validate":
            _emit(ctrl.validate_timeline())
        elif cmd == "recommend":
            _emit(ctrl.recommend_edits())
        elif cmd == "undo":
            _emit(ctrl.undo(source="cli"))
        elif cmd == "redo":
            _emit(ctrl.redo(source="cli"))
        elif cmd == "import":
            _emit(ctrl.import_media(args.path, add_to_timeline=args.add, track_id=args.track, source="cli"))
        elif cmd == "import-folder":
            _emit(ctrl.import_folder(args.folder, auto_analyze=args.analyze, source="cli"))
        elif cmd == "analyze":
            if args.asset_id:
                _emit(ctrl.analyze_asset(args.asset_id))
            else:
                _emit(ctrl.analyze_all_assets())
        elif cmd == "subtitles":
            _emit(ctrl.generate_subtitles(args.asset_id, args.language, args.model, args.preset, source="cli"))
        elif cmd == "remove-silences":
            _emit(ctrl.remove_silences(noise_db=args.noise_db, min_duration=args.min_duration, source="cli"))
        elif cmd == "instruct":
            _emit(ctrl.execute_instruction(args.prompt, dry_run=args.dry_run))
        elif cmd == "export":
            _emit(
                ctrl.export_video(
                    output_path=args.output,
                    profile_id=args.profile,
                    start_time=args.start,
                    end_time=args.end,
                    burn_subtitles=args.burn_subtitles,
                )
            )
        elif cmd == "produce-package":
            _emit(
                ctrl.produce_full_package(
                    args.folder,
                    project_name=args.name,
                    youtube_profile=args.youtube_profile,
                    generate_captions=not args.no_captions,
                )
            )
        elif cmd == "recover":
            _emit(ctrl.recover_project(args.project_id))
        elif cmd == "storyboard":
            _emit(ctrl.extract_storyboard(args.target, num_frames=args.frames, output_path=args.output))
        elif cmd == "verify":
            _emit(ctrl.verify_export(args.file_path))
        elif cmd == "list-skills":
            _emit(ctrl.list_skills())
        elif cmd == "list-motion":
            _emit({"motion_graphics": ctrl.list_motion_graphics(), "sfx": ctrl.list_sfx()})
        elif cmd == "list-templates":
            _emit(ctrl.list_templates())
        elif cmd == "telemetry":
            _emit(ctrl.get_improvement_report())
        elif cmd == "run-skill":
            _emit(ctrl.run_skill(args.skill_id, **json.loads(args.params)))
        elif cmd == "orchestrate":
            _emit(ctrl.orchestrate_skills(goal=args.goal, skill_ids=args.skills))
        elif cmd == "motion-graphic":
            _emit(
                ctrl.create_motion_graphic(
                    graphic_type=args.graphic_type,
                    title=args.title,
                    subtitle=args.subtitle,
                    timeline_start=args.start,
                    duration=args.duration,
                    accent_color=args.accent,
                    sfx=args.sfx,
                    source="cli",
                )
            )
        elif cmd == "impact":
            _emit(
                ctrl.add_impact_moment(
                    text=args.text,
                    timeline_start=args.start,
                    duration=args.duration,
                    accent_color=args.accent,
                    source="cli",
                )
            )
        return 0
    except Exception as exc:
        _emit({"ok": False, "error": str(exc)})
        return 1


if __name__ == "__main__":
    sys.exit(main())
