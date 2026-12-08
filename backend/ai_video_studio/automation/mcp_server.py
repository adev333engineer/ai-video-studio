"""Native Model Context Protocol (MCP) Server for Antigravity, Claude Code, and MCP clients.

Automatically syncs edits through a running AI Video Studio FastAPI server (127.0.0.1:8765)
when active so changes appear live in the GUI, or falls back transparently to a local in-process
StudioController when running headless.
"""

from __future__ import annotations

import os
from typing import Any

import httpx

try:
    from mcp.server.mcpserver import MCPServer as _MCPServer
except ImportError:  # pragma: no cover - fallback for mcp v1
    from mcp.server.fastmcp import FastMCP as _MCPServer

from .sdk import StudioController

STUDIO_API_URL = os.environ.get("STUDIO_API_URL", "http://127.0.0.1:8765")
mcp = _MCPServer("ai-video-studio")
_local_ctrl = StudioController()


def _try_api(method: str, endpoint: str, json_body: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """If the Studio GUI/API server is live, execute through it so UI stays synchronized in real time."""
    try:
        with httpx.Client(base_url=STUDIO_API_URL, timeout=600.0) as client:
            resp = client.request(method, endpoint, json=json_body)
            if resp.status_code < 500:
                return resp.json()
    except Exception:
        return None
    return None


@mcp.tool()
def studio_hardware_info() -> dict[str, Any]:
    """Check FFmpeg path, RTX NVENC support, and CUDA Whisper availability."""
    return _try_api("GET", "/api/hardware") or _local_ctrl.get_hardware_info()


@mcp.tool()
def studio_new_project(name: str = "AI Video Studio Project", width: int = 1920, height: int = 1080, fps: float = 30.0, target_platform: str = "youtube") -> dict[str, Any]:
    """Create a fresh multi-track video editing project."""
    payload = {"name": name, "width": width, "height": height, "fps": fps, "target_platform": target_platform}
    return _try_api("POST", "/api/projects/new", payload) or _local_ctrl.new_project(**payload)


@mcp.tool()
def studio_list_projects() -> list[dict[str, Any]]:
    """List all saved editable studio projects."""
    res = _try_api("GET", "/api/projects")
    if isinstance(res, dict) and "projects" in res:
        return res["projects"]
    return _local_ctrl.list_projects()


@mcp.tool()
def studio_load_project(project_id_or_path: str) -> dict[str, Any]:
    """Load an existing studio project by ID or project.json path."""
    return _try_api("POST", "/api/projects/load", {"project_id": project_id_or_path}) or _local_ctrl.load_project(project_id_or_path)


@mcp.tool()
def studio_save_project() -> dict[str, Any]:
    """Save current project and create an autosave recovery snapshot."""
    return _try_api("POST", "/api/projects/save") or _local_ctrl.save_project()


@mcp.tool()
def studio_recover_project(project_id: str) -> dict[str, Any]:
    """Recover the latest valid autosave snapshot of a project."""
    return _try_api("POST", f"/api/projects/{project_id}/recover") or _local_ctrl.recover_project(project_id)


@mcp.tool()
def studio_inspect_timeline() -> dict[str, Any]:
    """Inspect complete timeline state: tracks, clips, timestamps, effects, subtitles, markers, and validation."""
    return _try_api("GET", "/api/timeline/inspect") or _local_ctrl.inspect_timeline()


@mcp.tool()
def studio_undo() -> dict[str, Any]:
    """Undo the last timeline operation."""
    return _try_api("POST", "/api/timeline/undo") or _local_ctrl.undo(source="mcp")


@mcp.tool()
def studio_redo() -> dict[str, Any]:
    """Redo a previously undone timeline operation."""
    return _try_api("POST", "/api/timeline/redo") or _local_ctrl.redo(source="mcp")


@mcp.tool()
def studio_import_media(path: str, add_to_timeline: bool = True, track_id: str | None = None) -> dict[str, Any]:
    """Import a local video, audio, or image file and optionally place it on the timeline."""
    payload = {"path": path, "add_to_timeline": add_to_timeline, "track_id": track_id}
    return _try_api("POST", "/api/media/import", payload) or _local_ctrl.import_media(path, add_to_timeline=add_to_timeline, track_id=track_id, source="mcp")


@mcp.tool()
def studio_import_folder(folder_path: str, auto_analyze: bool = True) -> dict[str, Any]:
    """Import and organize all media files from a folder."""
    payload = {"folder_path": folder_path, "auto_analyze": auto_analyze}
    return _try_api("POST", "/api/media/import-folder", payload) or _local_ctrl.import_folder(folder_path, auto_analyze=auto_analyze, source="mcp")


@mcp.tool()
def studio_add_clip(asset_id: str, track_id: str | None = None, timeline_start: float | None = None, source_start: float = 0.0, source_end: float | None = None, speed: float = 1.0) -> dict[str, Any]:
    """Place an imported media asset onto a timeline track."""
    payload = {"asset_id": asset_id, "track_id": track_id, "timeline_start": timeline_start, "source_start": source_start, "source_end": source_end, "speed": speed}
    return _try_api("POST", "/api/clips", payload) or _local_ctrl.add_clip(**payload, source="mcp")


@mcp.tool()
def studio_split_clip(clip_id: str, split_at_timeline: float) -> dict[str, Any]:
    """Split a clip cleanly into two continuous segments at an exact timeline timestamp."""
    payload = {"split_at_timeline": split_at_timeline}
    return _try_api("POST", f"/api/clips/{clip_id}/split", payload) or _local_ctrl.split_clip(clip_id, split_at_timeline, source="mcp")


@mcp.tool()
def studio_cut_clip(clip_id: str, cut_start: float, cut_end: float, ripple: bool = True) -> dict[str, Any]:
    """Cut out an unwanted time range [cut_start, cut_end] from inside a clip."""
    payload = {"cut_start": cut_start, "cut_end": cut_end, "ripple": ripple}
    return _try_api("POST", f"/api/clips/{clip_id}/cut", payload) or _local_ctrl.cut_clip(clip_id, cut_start, cut_end, ripple=ripple, source="mcp")


@mcp.tool()
def studio_trim_clip(clip_id: str, source_start: float | None = None, source_end: float | None = None, ripple: bool = False) -> dict[str, Any]:
    """Trim source in/out points of a clip."""
    payload = {"source_start": source_start, "source_end": source_end, "ripple": ripple}
    return _try_api("POST", f"/api/clips/{clip_id}/trim", payload) or _local_ctrl.trim_clip(clip_id, source_start, source_end, ripple=ripple, source="mcp")


@mcp.tool()
def studio_merge_clips(clip_ids: list[str], transition_type: str = "dissolve", transition_duration: float = 0.4) -> dict[str, Any]:
    """Merge/sequence multiple clips contiguously with optional transitions."""
    payload = {"clip_ids": clip_ids, "transition_type": transition_type, "transition_duration": transition_duration}
    return _try_api("POST", "/api/clips/merge", payload) or _local_ctrl.merge_clips(**payload, source="mcp")


@mcp.tool()
def studio_delete_clip(clip_id: str, ripple: bool = True) -> dict[str, Any]:
    """Delete a clip from the timeline (with optional ripple close)."""
    return _try_api("DELETE", f"/api/clips/{clip_id}?ripple={str(ripple).lower()}") or _local_ctrl.delete_clip(clip_id, ripple=ripple, source="mcp")


@mcp.tool()
def studio_set_clip_speed(clip_id: str, speed: float) -> dict[str, Any]:
    """Change playback speed (0.25x to 8.0x) with pitch-preserved audio."""
    return _try_api("PATCH", f"/api/clips/{clip_id}", {"speed": speed}) or _local_ctrl.set_clip_speed(clip_id, speed, source="mcp")


@mcp.tool()
def studio_apply_color_grade(clip_id: str, preset: str | None = None, brightness: float | None = None, contrast: float | None = None, saturation: float | None = None, temperature: float | None = None) -> dict[str, Any]:
    """Apply color grading presets (cinematic, vibrant, gaming_hdr, warm, cool, bw, vintage) or fine sliders."""
    cg = {k: v for k, v in {"preset": preset, "brightness": brightness, "contrast": contrast, "saturation": saturation, "temperature": temperature}.items() if v is not None}
    return _try_api("PATCH", f"/api/clips/{clip_id}", {"color_grade": cg}) or _local_ctrl.apply_color_grade(clip_id, **cg, source="mcp")


@mcp.tool()
def studio_apply_effect(clip_id: str, effect_type: str, intensity: float = 0.5) -> dict[str, Any]:
    """Apply a visual effect (blur, sharpen, vignette, grain, grayscale, sepia, edge_glow, fade_in, fade_out)."""
    payload = {"effect_type": effect_type, "intensity": intensity}
    return _try_api("POST", f"/api/clips/{clip_id}/effects", payload) or _local_ctrl.apply_effect(clip_id, effect_type, intensity, source="mcp")


@mcp.tool()
def studio_set_animation(clip_id: str, animation_type: str, intensity: float = 0.15) -> dict[str, Any]:
    """Animate clip with zoom_in, zoom_out, pan_left, pan_right, ken_burns, or punch_in."""
    payload = {"animation": {"type": animation_type, "intensity": intensity}}
    return _try_api("PATCH", f"/api/clips/{clip_id}", payload) or _local_ctrl.set_animation(clip_id, animation_type, intensity, source="mcp")


@mcp.tool()
def studio_add_transition(clip_id: str, transition_type: str = "dissolve", duration: float = 0.5) -> dict[str, Any]:
    """Add an xfade transition (fade, dissolve, wipeleft, slideleft, circleopen, zoomin, pixelize, etc.)."""
    payload = {"transition_in": {"type": transition_type, "duration": duration}}
    return _try_api("PATCH", f"/api/clips/{clip_id}", payload) or _local_ctrl.add_transition(clip_id, transition_type, duration, source="mcp")


@mcp.tool()
def studio_add_text_overlay(text: str, timeline_start: float = 0.0, duration: float = 4.0, subtitle_text: str = "", style: str = "title", position: str = "bottom") -> dict[str, Any]:
    """Add a styled RGBA text title, lower-third, badge, or callout onto the overlay track."""
    payload = {"text": text, "timeline_start": timeline_start, "duration": duration, "subtitle_text": subtitle_text, "style": style, "position": position}
    return _try_api("POST", "/api/overlays/text", payload) or _local_ctrl.add_text_overlay(**payload, source="mcp")


@mcp.tool()
def studio_add_intro_outro(kind: str, title: str, subtitle: str = "", duration: float = 2.5) -> dict[str, Any]:
    """Add a branded intro (shifts timeline) or outro card."""
    payload = {"kind": kind, "title": title, "subtitle": subtitle, "duration": duration}
    return _try_api("POST", "/api/overlays/intro-outro", payload) or _local_ctrl.add_intro_outro(**payload, source="mcp")


@mcp.tool()
def studio_adjust_audio(clip_id: str, volume: float | None = None, denoise: bool | None = None, normalize: bool | None = None, fade_in: float | None = None, fade_out: float | None = None, sync_offset: float | None = None) -> dict[str, Any]:
    """Adjust clip audio volume, noise reduction (afftdn), loudness normalization, fades, or A/V sync offset."""
    aud = {k: v for k, v in {"volume": volume, "denoise": denoise, "normalize": normalize, "fade_in": fade_in, "fade_out": fade_out, "sync_offset": sync_offset}.items() if v is not None}
    return _try_api("PATCH", f"/api/clips/{clip_id}", {"audio": aud}) or _local_ctrl.adjust_audio(clip_id, **aud, source="mcp")


@mcp.tool()
def studio_add_background_music(asset_id: str, volume: float = 0.22, duck_under_speech: bool = True) -> dict[str, Any]:
    """Add background music to Audio 2 with automatic sidechain ducking under speech."""
    payload = {"asset_id": asset_id, "volume": volume, "duck_under_speech": duck_under_speech}
    return _try_api("POST", "/api/audio/background-music", payload) or _local_ctrl.add_background_music(**payload, source="mcp")


@mcp.tool()
def studio_remove_silences(noise_db: float = -35.0, min_duration: float = 0.6) -> dict[str, Any]:
    """Detect and ripple-remove dead air silences across the main timeline."""
    payload = {"noise_db": noise_db, "min_duration": min_duration}
    return _try_api("POST", "/api/ai/remove-silences", payload) or _local_ctrl.remove_silences(noise_db=noise_db, min_duration=min_duration, source="mcp")


@mcp.tool()
def studio_generate_subtitles(asset_id: str | None = None, language: str | None = None, model_size: str = "tiny", preset: str = "tiktok_bold") -> dict[str, Any]:
    """Transcribe speech locally with faster-whisper and attach word-synced styled subtitles."""
    payload = {"asset_id": asset_id, "language": language, "model_size": model_size, "preset": preset}
    return _try_api("POST", "/api/ai/subtitles", payload) or _local_ctrl.generate_subtitles(**payload, source="mcp")


@mcp.tool()
def studio_analyze_project() -> dict[str, Any]:
    """Run local AI analysis on all assets (scenes, highlights, silences, loudness, categories, recommendations)."""
    return _try_api("POST", "/api/ai/analyze-all") or _local_ctrl.analyze_all_assets()


@mcp.tool()
def studio_generate_highlights(asset_id: str | None = None, clip_duration: float = 10.0, max_highlights: int = 4) -> dict[str, Any]:
    """Find top audio+motion+speech highlights in an asset."""
    payload = {"asset_id": asset_id, "clip_duration": clip_duration, "max_highlights": max_highlights}
    return _try_api("POST", "/api/ai/highlights", payload) or _local_ctrl.generate_highlights(**payload)


@mcp.tool()
def studio_create_vertical_clip(asset_id: str | None = None, start: float = 0.0, end: float | None = None, profile_id: str = "tiktok_vertical", reframe_mode: str | None = None) -> dict[str, Any]:
    """Create and verify a 9:16 vertical short (TikTok / Instagram Reels) with smart reframe and captions."""
    payload = {"asset_id": asset_id, "start": start, "end": end, "profile_id": profile_id, "reframe_mode": reframe_mode}
    return _try_api("POST", "/api/ai/vertical-clip", payload) or _local_ctrl.create_vertical_clip(**payload)


@mcp.tool()
def studio_extract_storyboard(asset_id_or_path: str, num_frames: int = 9) -> dict[str, Any]:
    """Generate a visual contact sheet PNG with timestamps so the AI agent can visually inspect video frames."""
    payload = {"target": asset_id_or_path, "num_frames": num_frames}
    return _try_api("POST", "/api/media/storyboard", payload) or _local_ctrl.extract_storyboard(asset_id_or_path, num_frames=num_frames)


@mcp.tool()
def studio_execute_instruction(instruction: str, dry_run: bool = False) -> dict[str, Any]:
    """Plan and execute a high-level Spanish or English editing instruction autonomously."""
    payload = {"instruction": instruction, "dry_run": dry_run}
    return _try_api("POST", "/api/ai/instruct", payload) or _local_ctrl.execute_instruction(instruction, dry_run=dry_run)


@mcp.tool()
def studio_export_video(profile_id: str = "youtube_1080p", output_path: str | None = None, burn_subtitles: bool | None = None, start_time: float | None = None, end_time: float | None = None) -> dict[str, Any]:
    """Render and verify the timeline using a platform export profile (YouTube, TikTok, Instagram, Custom)."""
    payload = {"profile_id": profile_id, "output_path": output_path, "burn_subtitles": burn_subtitles, "start_time": start_time, "end_time": end_time}
    return _try_api("POST", "/api/export/sync", payload) or _local_ctrl.export_video(**payload)


@mcp.tool()
def studio_produce_full_package(folder_path: str, project_name: str = "Autonomous Creator Package") -> dict[str, Any]:
    """Run the full autonomous production workflow: analyze folder -> YouTube master -> TikTok & Instagram vertical clips."""
    payload = {"folder_path": folder_path, "project_name": project_name}
    return _try_api("POST", "/api/ai/produce-package", payload) or _local_ctrl.produce_full_package(folder_path, project_name=project_name)


@mcp.tool()
def studio_list_skills() -> dict[str, Any]:
    """List all registered specialized editing skills (gameplay, viral clips, YouTube longform, cinematic, advanced subtitles)."""
    return _try_api("GET", "/api/skills") or {"ok": True, "skills": _local_ctrl.list_skills()}


@mcp.tool()
def studio_run_skill(skill_id: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """Execute a specialized editing skill directly on the active timeline."""
    return _try_api("POST", f"/api/skills/{skill_id}/run", params or {}) or _local_ctrl.run_skill(skill_id, **(params or {}))


@mcp.tool()
def studio_orchestrate_skills(goal: str = "", skill_ids: list[str] | None = None, params_by_skill: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    """Combine multiple specialized skills into one unified editing pipeline (e.g. Gameplay + Viral Clips + Advanced Subtitles)."""
    payload = {"goal": goal, "skill_ids": skill_ids, "params_by_skill": params_by_skill}
    return _try_api("POST", "/api/skills/orchestrate", payload) or _local_ctrl.orchestrate_skills(**payload)


@mcp.tool()
def studio_create_motion_graphic(graphic_type: str, title: str = "PERFECT TIMING", subtitle: str = "", timeline_start: float = 0.0, duration: float | None = None, accent_color: str = "#FACC15", position: str = "center", particles: bool = True, sfx: str | None = None, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """Generate a code-driven RGBA motion graphic (impact_title, kinetic_typography, kill_notification, health_bar_hud, score_counter, victory_banner, stat_bar_chart, comparison_card, animated_callout, cinematic_intro, cinematic_outro, animated_lower_third, logo_reveal, etc.) and place it on the timeline."""
    payload = {
        "graphic_type": graphic_type,
        "title": title,
        "subtitle": subtitle,
        "timeline_start": timeline_start,
        "duration": duration,
        "accent_color": accent_color,
        "position": position,
        "particles": particles,
        "sfx": sfx,
        "params": params or {},
    }
    return _try_api("POST", "/api/motion/create", payload) or _local_ctrl.create_motion_graphic(**payload, source="mcp")


@mcp.tool()
def studio_add_impact_moment(text: str = "PERFECT TIMING", subtitle_text: str = "", timeline_start: float = 0.0, duration: float = 2.2, accent_color: str = "#FACC15", camera_shake: bool = True, impact_flash: bool = True, glitch: bool = False, particles: bool = True, sfx: str | None = "impact_boom") -> dict[str, Any]:
    """Create a synchronized impact moment combining animated spring title, particles, camera shake, impact flash, and procedural boom SFX."""
    payload = {
        "text": text,
        "subtitle_text": subtitle_text,
        "timeline_start": timeline_start,
        "duration": duration,
        "accent_color": accent_color,
        "camera_shake": camera_shake,
        "impact_flash": impact_flash,
        "glitch": glitch,
        "particles": particles,
        "sfx": sfx,
    }
    return _try_api("POST", "/api/motion/impact", payload) or _local_ctrl.add_impact_moment(**payload, source="mcp")


@mcp.tool()
def studio_add_sfx(sfx_type: str, timeline_start: float = 0.0, volume: float = 0.75) -> dict[str, Any]:
    """Synthesize and synchronize a procedural sound effect (impact_boom, whoosh, riser, hitmarker, glitch_zap, pop, victory_chime)."""
    payload = {"sfx_type": sfx_type, "timeline_start": timeline_start, "volume": volume}
    return _try_api("POST", "/api/motion/sfx", payload) or _local_ctrl.add_sfx(**payload, source="mcp")


@mcp.tool()
def studio_list_templates(category: str | None = None) -> dict[str, Any]:
    """List editable templates and presets (subtitles, motion graphics, color grades, transitions, effects, gameplay compositions)."""
    ep = f"/api/templates?category={category}" if category else "/api/templates"
    return _try_api("GET", ep) or {"ok": True, "templates": _local_ctrl.list_templates(category=category)}


@mcp.tool()
def studio_apply_template(template_id: str, overrides: dict[str, Any] | None = None, target_clip_id: str | None = None, timeline_start: float = 0.0) -> dict[str, Any]:
    """Apply any editable template onto the timeline with live parameter overrides."""
    payload = {"overrides": overrides, "target_clip_id": target_clip_id, "timeline_start": timeline_start}
    return _try_api("POST", f"/api/templates/{template_id}/apply", payload) or _local_ctrl.apply_template(template_id, **payload)


@mcp.tool()
def studio_get_improvement_report() -> dict[str, Any]:
    """Inspect telemetry metrics, frequent sequences, render speed, and autonomous self-improvement suggestions."""
    return _try_api("GET", "/api/telemetry/report") or _local_ctrl.get_improvement_report()


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
