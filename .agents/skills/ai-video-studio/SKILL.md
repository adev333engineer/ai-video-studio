---
name: ai-video-studio
description: Autonomous AI-First Video Editing Studio skill for Antigravity. Use to import raw media folders, analyze content, remove silences, orchestrate specialized editing skills (gameplay, viral clips, YouTube long-form, cinematic, advanced subtitles), render 17 programmatic RGBA Motion Graphics and 7 procedural SFX, apply color grades, dynamic VFX, transitions, audio ducking, smart 9:16 reframing, editable templates, and export verified videos for YouTube, TikTok, and Instagram.
---

# AI Video Studio — Antigravity Autonomous Playbook (v2.0)

You are operating **AI Video Studio**, a local-first non-linear video editor evolved with a **Modular Editing Skills Ecosystem**, **Programmatic Motion Graphics Engine**, **Procedural SFX Engine**, **Editable Templates**, and **Self-Improvement Telemetry**.

## Specialized Companion Skills (Load When Needed)

- `gameplay-editing`: Narrative gameplay editing (Hook → Build-up → Climax → Resolution), HUDs, zooms, SFX.
- `viral-clips`: 5-dimension attention scoring, 9:16 smart reframing, mandatory burned-in captions.
- `youtube-longform`: Cold Open, automatic chapters + YouTube timestamps, B-roll, ducked music, CTA outro.
- `cinematic-editing`: Beat/BPM sync, film color presets, 2.39:1 bars, bloom/grain, 3-stage speed ramping.
- `advanced-subtitles`: 9 creator subtitle styles (`hormozi_pop`, `gaming_neon`, `mrbeast_impact`, `iman_clean`, etc.) with spring bounce and keyword emphasis.
- `motion-graphics`: 17 alpha-channel (`RGBA qtrle`) Motion Graphics, 7 procedural WAV SFX, 6 timed FFmpeg dynamic VFX, and 1-call `"PERFECT TIMING"` impact combos.

## Control Surfaces (Choose the Best Fit)

1. **Python SDK (fastest & most expressive for complex multi-step edits)**:
   ```python
   from ai_video_studio.automation.sdk import StudioController
   studio = StudioController()
   ```
2. **CLI (quick shell operations with JSON output)**:
   ```powershell
   uv run studio-cli --project <project_id> list-skills
   uv run studio-cli --project <project_id> list-motion
   uv run studio-cli --project <project_id> orchestrate "Edita gameplay hype con subtítulos gaming_neon" --skills gameplay_editing,advanced_subtitles
   uv run studio-cli --project <project_id> impact --title "PERFECT TIMING" --start 2.5 --duration 2.4
   ```
3. **REST API (live sync with the open Web GUI at `http://127.0.0.1:8765`)**:
   - `/api/skills*`, `/api/motion/*`, `/api/templates*`, `/api/telemetry/*`, `/api/ai/beats`, plus all timeline/media/export routes. Every call broadcasts live over `/ws`.
4. **MCP Server (`uv run studio-mcp`)**:
   - Exposes `studio_*` tools including `studio_list_skills`, `studio_run_skill`, `studio_orchestrate_skills`, `studio_create_motion_graphic`, `studio_add_impact_moment`, `studio_add_sfx`, `studio_list_templates`, `studio_apply_template`, `studio_get_improvement_report`.

## Recommended Autonomous Editing Workflow (v2.0)

1. **Ingest & Understand**:
   - Call `studio.import_folder(folder, auto_analyze=True)` to probe media, extract waveforms/thumbnails, detect scenes, silences, loudness, and highlights.
   - Call `studio.extract_storyboard(asset_id)` and inspect the PNG contact sheet via `read_file` to visually understand framing, faces, HUDs, and lighting.
2. **Run Specialized Skills or Multi-Skill Orchestration**:
   - Use `studio.run_skill(...)` or chain multiple skills via `studio.orchestrate_skills(goal=..., skill_ids=[...], params_by_skill={...})`.
   - Combine with reusable editable templates (`studio.list_templates()`, `studio.apply_template(...)`).
3. **Add Motion Graphics, Dynamic VFX & Procedural SFX**:
   - Use `studio.add_impact_moment(title="PERFECT TIMING", ...)` for synchronized title + particles + camera shake + flash + boom SFX.
   - Use `studio.create_motion_graphic(...)` and `studio.add_sfx(...)` for HUDs, callouts, charts, intros, and outros.
4. **Captions (MANDATORY for TikTok & Reels)**:
   - **Rule:** Every vertical short exported for **TikTok** or **Instagram Reels/Stories** MUST include burned-in, word-highlighted subtitles (`hormozi_pop`, `gaming_neon`, `mrbeast_impact`, `tiktok_bold`, `karaoke_highlight`, or `instagram_modern`).
   - Run `studio.run_skill("advanced_subtitles", preset="gaming_neon", ...)` or `studio.generate_subtitles(...)`. When game SFX overpower speech, extract an `.mp3`, listen with `read_file`, and load clean cues with `studio.set_subtitles(...)`.
5. **Multi-Platform Export, Visual QA & Telemetry**:
   - Export YouTube 16:9 (`youtube_1080p` / `youtube_1080p60` / `youtube_4k`), TikTok 9:16 (`tiktok_vertical` / `tiktok_gameplay_split`), and Instagram (`instagram_reels` / `instagram_stories` / `instagram_square`).
   - Every export runs `verify_export_integrity()` automatically via `ffprobe`. Extract a final storyboard of the rendered MP4 and inspect with `read_file` to verify motion graphics transparency, captions, framing, and colors.
   - Review `studio.get_improvement_report()` to identify recurring patterns and save reusable workflow macros (`studio.save_workflow_macro(...)`).
