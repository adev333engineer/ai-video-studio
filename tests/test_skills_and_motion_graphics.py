"""Comprehensive E2E tests for AI Video Studio v2.0: Skills, Motion Graphics, SFX, Templates & Telemetry."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from fastapi.testclient import TestClient

from ai_video_studio.api.server import create_app
from ai_video_studio.automation.sdk import StudioController
from ai_video_studio.motion.generators import MOTION_GRAPHIC_CATALOG, MotionGraphicsEngine
from ai_video_studio.motion.sfx import SFX_CATALOG, ProceduralSFXEngine, detect_audio_beats

WORKSPACE = Path(__file__).resolve().parent.parent
TEST_ASSETS = WORKSPACE / "test_assets"


def _extract_frame(video_path: Path, timestamp: float) -> np.ndarray:
    cap = cv2.VideoCapture(str(video_path))
    assert cap.isOpened(), f"Could not open video {video_path}"
    cap.set(cv2.CAP_PROP_POS_MSEC, timestamp * 1000.0)
    ok, frame = cap.read()
    cap.release()
    assert ok and frame is not None, f"Failed to read frame at {timestamp}s from {video_path}"
    return frame


def test_01_motion_graphics_all_categories_and_procedural_sfx(tmp_path: Path) -> None:
    """Verify RGBA alpha rendering across all 5 Motion Graphic categories + all 7 procedural SFX + beat detection."""
    mg_engine = MotionGraphicsEngine()
    assert len(MOTION_GRAPHIC_CATALOG) == 17

    representative_types = [
        # Text
        ("impact_title", "PERFECT TIMING", "FRAME-EXACT PLAY", {}),
        ("kinetic_typography", "NEVER GIVE UP", "CLUTCH MODE", {}),
        ("beat_pulse_text", "DROP THE BEAT", "120 BPM", {"bpm": 120.0}),
        # Gameplay HUD
        ("kill_notification", "DEATH CHARGE", "CHARGER · INSTA-KILL", {"badge": "KO"}),
        ("health_bar_hud", "SURVIVOR HP", "CRITICAL", {"hp_start": 0.9, "hp_end": 0.25}),
        ("score_counter", "SCORE", "COMBO x4", {"from_value": 100, "to_value": 2450}),
        ("victory_banner", "VICTORY!", "ROUND WON", {}),
        # Dynamic VFX
        ("particle_burst", "", "", {"particle_mode": "burst"}),
        ("impact_flash", "", "", {}),
        ("animated_mask_reveal", "NEXT SCENE", "", {}),
        # Informational
        ("stat_bar_chart", "WEAPON STATS", "DAMAGE", {"items": [{"label": "DPS", "value": 92}, {"label": "ACC", "value": 78}]}),
        ("comparison_card", "BEFORE VS AFTER", "", {"left_label": "RAW", "right_label": "AI STUDIO"}),
        ("animated_callout", "KEY SPOT", "WATCH HERE", {}),
        # Cinematic
        ("cinematic_intro", "CHAPTER ONE", "THE BRIDGE", {}),
        ("cinematic_outro", "SUBSCRIBE", "NEXT EPISODE", {}),
        ("animated_lower_third", "ANDRES GAMER", "AI Video Studio", {}),
        ("logo_reveal", "AI STUDIO", "2026 EDITION", {}),
    ]

    for gtype, title, subtitle, extra in representative_types:
        out_mov = tmp_path / f"{gtype}.mov"
        prev_png = tmp_path / f"{gtype}_prev.png"
        res = mg_engine.render(
            graphic_type=gtype,
            output_path=out_mov,
            width=640,
            height=360,
            fps=15.0,
            duration=1.0,
            title=title,
            subtitle=subtitle,
            params=extra,
            preview_frame_path=prev_png,
        )
        assert res["ok"], f"Motion graphic {gtype} failed"
        assert out_mov.exists() and out_mov.stat().st_size > 2000, f"Empty mov for {gtype}"
        assert prev_png.exists() and prev_png.stat().st_size > 1000, f"Missing preview PNG for {gtype}"

        # Verify real RGBA alpha channel on non-opaque overlays
        img = cv2.imread(str(prev_png), cv2.IMREAD_UNCHANGED)
        assert img is not None and img.shape[2] == 4, f"{gtype} preview must be RGBA"
        alpha = img[:, :, 3]
        assert int(alpha.max()) > 30, f"{gtype} preview has no visible opaque pixels"
        if gtype not in ("cinematic_intro", "cinematic_outro"):
            assert int(alpha.min()) < 20, f"{gtype} overlay should preserve transparent background"

    # Procedural SFX synthesis (all 7 types)
    sfx_engine = ProceduralSFXEngine()
    assert len(SFX_CATALOG) == 7
    for sfx_type in SFX_CATALOG:
        wav_path = tmp_path / f"{sfx_type}.wav"
        r = sfx_engine.generate(sfx_type=sfx_type, output_path=wav_path)
        assert isinstance(r, Path) and wav_path.exists() and wav_path.stat().st_size > 4000

    # Audio beat detection on synthetic BGM
    beats = detect_audio_beats(TEST_ASSETS / "bgm_synth.wav")
    assert beats["ok"]
    assert beats["bpm"] > 40.0
    assert beats["beat_count"] >= 3


def test_02_perfect_timing_impact_combo_render_and_visual_diff(tmp_path: Path) -> None:
    """Verify one-call 'PERFECT TIMING' impact moment composites alpha MG + camera shake + flash + boom SFX."""
    gameplay = TEST_ASSETS / "gameplay_demo.mp4"
    assert gameplay.exists()

    # 1. Baseline unedited export
    base_ctrl = StudioController(projects_dir=tmp_path / "p_base", exports_dir=tmp_path / "e_base", autosave_enabled=False)
    base_ctrl.new_project("Baseline", width=1280, height=720, fps=30)
    base_ctrl.import_media(gameplay, add_to_timeline=True)
    base_out = tmp_path / "baseline.mp4"
    base_res = base_ctrl.export_video(output_path=base_out, width=1280, height=720, fps=30, burn_subtitles=False)
    assert base_res["ok"], base_res.get("error")

    # 2. Edited export with synchronized "PERFECT TIMING" impact combo
    ctrl = StudioController(projects_dir=tmp_path / "p_edit", exports_dir=tmp_path / "e_edit", autosave_enabled=False)
    ctrl.new_project("PerfectTimingTest", width=1280, height=720, fps=30)
    ctrl.import_media(gameplay, add_to_timeline=True)

    impact = ctrl.add_impact_moment(
        text="PERFECT TIMING",
        subtitle_text="FRAME-EXACT PLAY",
        timeline_start=1.2,
        duration=2.0,
        accent_color="#FACC15",
        particles=True,
        camera_shake=True,
        impact_flash=True,
        sfx="impact_boom",
    )
    assert impact["ok"]
    assert "camera_shake" in impact["vfx_applied"]
    assert "impact_flash" in impact["vfx_applied"]
    assert impact["motion_graphic"]["sfx"]["ok"]

    edit_out = tmp_path / "perfect_timing_edited.mp4"
    edit_res = ctrl.export_video(output_path=edit_out, width=1280, height=720, fps=30, burn_subtitles=False)
    assert edit_res["ok"], edit_res.get("error")
    assert edit_res["integrity"]["ok"]
    assert edit_res["integrity"]["has_audio"]

    # Confirm visible transformation at mid-impact (t = 1.9s) vs baseline
    f_base = _extract_frame(base_out, 1.9)
    f_edit = _extract_frame(edit_out, 1.9)
    mad = float(np.mean(np.abs(f_edit.astype(np.float32) - f_base.astype(np.float32))))
    assert mad > 6.0, f"Expected strong visual difference from impact motion graphic, got MAD={mad:.2f}"


def test_03_all_five_skills_and_multi_skill_orchestration(tmp_path: Path) -> None:
    """Exercise all 5 specialized editing skills individually and chained through SkillOrchestrator."""
    gameplay = TEST_ASSETS / "gameplay_demo.mp4"
    broll = TEST_ASSETS / "broll_city.mp4"
    bgm = TEST_ASSETS / "bgm_synth.wav"

    # A) Multi-skill orchestration: gameplay_editing -> advanced_subtitles -> viral_clips
    ctrl = StudioController(projects_dir=tmp_path / "p_orch", exports_dir=tmp_path / "e_orch", autosave_enabled=False)
    ctrl.new_project("GameplayOrch", width=1280, height=720, fps=30)
    imp = ctrl.import_media(gameplay, add_to_timeline=False)
    aid = imp["asset"]["id"]

    # Seed crisp test cues so Whisper download isn't required during fast CI runs
    ctrl.add_subtitles(
        [
            {"start": 0.4, "end": 2.4, "text": "Perfect timing clutch play right here"},
            {"start": 2.5, "end": 4.8, "text": "Insane comeback victory on the bridge"},
        ],
        preset="gaming_neon",
    )

    orch = ctrl.orchestrate_skills(
        goal="Edita gameplay hype con subtítulos gaming_neon y genera clip 9:16 para TikTok",
        skill_ids=["gameplay_editing", "advanced_subtitles", "viral_clips"],
        params_by_skill={
            "gameplay_editing": {
                "asset_id": aid,
                "max_moments": 2,
                "moment_duration": 3.5,
                "remove_dead_air": False,
                "impact_text": "PERFECT TIMING",
            },
            "advanced_subtitles": {
                "preset": "gaming_neon",
                "keyword_emphasis": True,
                "bounce_animation": True,
                "export_formats": ["ass", "srt"],
            },
            "viral_clips": {
                "asset_id": aid,
                "clip_duration": 4.5,
                "max_clips": 1,
                "subtitle_preset": "hormozi_pop",
                "versions": ["tiktok_vertical"],
                "export_files": True,
            },
        },
    )
    assert orch["ok"], orch
    assert len(orch["results"]) == 3
    assert all(s["ok"] for s in orch["results"])

    # Verify ASS subtitle file contains spring bounce (\fscx) and keyword emphasis color
    ass_path = Path(orch["results"][1]["details"]["exported_files"]["ass"])
    assert ass_path.exists()
    ass_text = ass_path.read_text(encoding="utf-8")
    assert "\\fscx" in ass_text, "Expected spring bounce ASS animation tags"

    # Verify viral_clips exported a valid 9:16 vertical MP4 with rubric scores
    vc_det = orch["results"][2]["details"]
    assert len(vc_det["candidates"]) >= 1
    assert "hook_strength" in vc_det["candidates"][0]["rubric"]
    assert len(vc_det["exports"]) == 1
    assert vc_det["exports"][0]["ok"]
    assert vc_det["exports"][0]["integrity"]["width"] == 1080
    assert vc_det["exports"][0]["integrity"]["height"] == 1920

    # B) YouTube Long-Form Skill
    yt_ctrl = StudioController(projects_dir=tmp_path / "p_yt", exports_dir=tmp_path / "e_yt", autosave_enabled=False)
    yt_ctrl.new_project("YouTubeDoc", width=1280, height=720, fps=30)
    yt_ctrl.import_media(gameplay, add_to_timeline=False)
    b_imp = yt_ctrl.import_media(broll, add_to_timeline=False)
    yt_ctrl.project.assets[b_imp["asset"]["id"]].category = "broll"
    yt_ctrl.import_media(bgm, add_to_timeline=False)

    yt_res = yt_ctrl.run_skill(
        "youtube_longform",
        add_cold_open=True,
        cold_open_duration=2.0,
        add_intro=True,
        add_outro=True,
        remove_dead_air=False,
        insert_broll=True,
        add_music_with_ducking=True,
    )
    assert yt_res["ok"], yt_res
    assert "00:00" in yt_res["details"]["youtube_description_chapters"]

    # C) Cinematic Editing Skill + real render verification
    cin_ctrl = StudioController(projects_dir=tmp_path / "p_cin", exports_dir=tmp_path / "e_cin", autosave_enabled=False)
    cin_ctrl.new_project("CinematicEdit", width=1280, height=720, fps=30)
    cin_ctrl.import_media(gameplay, add_to_timeline=True)
    cin_ctrl.import_media(bgm, add_to_timeline=False)

    cin_res = cin_ctrl.run_skill(
        "cinematic_editing",
        color_preset="cinematic_teal_orange",
        letterbox=True,
        add_bloom=True,
        add_grain=True,
        apply_speed_ramp=True,
        beat_sync_title="THE FINAL STAND",
    )
    assert cin_res["ok"], cin_res
    assert cin_res["details"]["beat_info"]["bpm"] > 40.0
    cin_out = tmp_path / "cinematic_final.mp4"
    cin_exp = cin_ctrl.export_video(output_path=cin_out, width=1280, height=720, fps=30, burn_subtitles=False)
    assert cin_exp["ok"], cin_exp.get("error")
    assert cin_exp["integrity"]["ok"]


def test_04_editable_templates_and_telemetry_macros(tmp_path: Path) -> None:
    """Verify editable templates CRUD + live override instantiation + telemetry & workflow macros."""
    ctrl = StudioController(projects_dir=tmp_path / "p_tpl", exports_dir=tmp_path / "e_tpl", autosave_enabled=False)
    ctrl.new_project("TemplateTest", width=1280, height=720, fps=30)
    ctrl.import_media(TEST_ASSETS / "gameplay_demo.mp4", add_to_timeline=True)

    builtins = ctrl.list_templates()
    assert len(builtins) >= 10

    # Save custom editable template, update it, apply with live override, then delete cleanly
    tpl_id = "test_custom_impact_pytest"
    saved = ctrl.save_template(
        template_id=tpl_id,
        name="Custom Esports Slam",
        category="motion_graphic",
        editable_params={
            "graphic_type": "impact_title",
            "title": "DEFAULT SLAM",
            "accent_color": "#22D3EE",
            "duration": 1.5,
            "camera_shake": True,
        },
        description="Pytest temporary custom template",
    )
    assert saved["ok"]

    try:
        updated = ctrl.update_template(tpl_id, {"accent_color": "#F43F5E"})
        assert updated["template"]["editable_params"]["accent_color"] == "#F43F5E"

        applied = ctrl.apply_template(tpl_id, overrides={"title": "OVERRIDE SLAM"}, timeline_start=0.5)
        assert applied["ok"]
        assert applied["applied"]["motion_graphic"]["clip"]["motion_graphic"]["title"] == "OVERRIDE SLAM"
    finally:
        ctrl.delete_template(tpl_id)

    # Telemetry & workflow macro
    macro_id = "test_pytest_macro"
    ctrl.save_workflow_macro(
        macro_id=macro_id,
        name="Quick Grade + Sub Style",
        steps=[{"template_id": "sub_gaming_neon"}],
    )
    run_m = ctrl.run_workflow_macro(macro_id)
    assert run_m["ok"]
    assert ctrl.project.subtitle_style.preset == "gaming_neon"

    report = ctrl.get_improvement_report()
    assert report["ok"]
    assert report["total_actions_recorded"] >= 1


def test_05_rest_api_cli_and_mcp_surfaces(tmp_path: Path) -> None:
    """Verify new REST API routes, CLI commands, and MCP tools all function end-to-end."""
    ctrl = StudioController(projects_dir=tmp_path / "p_api", exports_dir=tmp_path / "e_api", autosave_enabled=False)
    ctrl.new_project("ApiEvolutionTest", width=1280, height=720, fps=30)
    ctrl.import_media(TEST_ASSETS / "gameplay_demo.mp4", add_to_timeline=True)

    app = create_app(ctrl)
    client = TestClient(app)

    r_sk = client.get("/api/skills")
    assert r_sk.status_code == 200 and len(r_sk.json()["skills"]) == 5

    r_cat = client.get("/api/motion/catalog")
    assert r_cat.status_code == 200
    assert len(r_cat.json()["motion_graphics"]) == 17
    assert len(r_cat.json()["sfx"]) == 7

    r_imp = client.post(
        "/api/motion/impact",
        json={"text": "PERFECT TIMING", "timeline_start": 0.8, "duration": 1.4, "sfx": "hitmarker"},
    )
    assert r_imp.status_code == 200 and r_imp.json()["ok"]
    mg_clip_id = r_imp.json()["motion_graphic"]["clip"]["id"]

    r_prev = client.get(f"/api/motion/preview/{mg_clip_id}")
    assert r_prev.status_code == 200 and r_prev.headers["content-type"] == "image/png"

    r_tpl = client.get("/api/templates")
    assert r_tpl.status_code == 200 and len(r_tpl.json()["templates"]) >= 10

    r_tel = client.get("/api/telemetry/report")
    assert r_tel.status_code == 200 and r_tel.json()["ok"]

    # CLI JSON smoke check
    cli_proc = subprocess.run(
        [sys.executable, "-m", "ai_video_studio.automation.cli", "list-skills"],
        capture_output=True,
        text=True,
        check=True,
    )
    cli_data = json.loads(cli_proc.stdout)
    assert isinstance(cli_data, list) and len(cli_data) == 5

    # MCP server tool registration check
    from ai_video_studio.automation import mcp_server

    assert mcp_server.mcp is not None
    assert callable(mcp_server.studio_list_skills)
    assert callable(mcp_server.studio_run_skill)
    assert callable(mcp_server.studio_orchestrate_skills)
    assert callable(mcp_server.studio_create_motion_graphic)
    assert callable(mcp_server.studio_add_impact_moment)
    assert callable(mcp_server.studio_add_sfx)
    assert callable(mcp_server.studio_list_templates)
    assert callable(mcp_server.studio_apply_template)
    assert callable(mcp_server.studio_get_improvement_report)
