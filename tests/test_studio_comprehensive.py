"""Comprehensive automated test suite validating every AI Video Studio module end-to-end."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai_video_studio.api.server import create_app
from ai_video_studio.audio.processor import analyze_audio_energy
from ai_video_studio.automation import mcp_server
from ai_video_studio.automation.sdk import StudioController
from ai_video_studio.config import TEST_ASSETS_DIR
from ai_video_studio.video.probe import verify_export_integrity


@pytest.fixture(scope="session")
def test_assets() -> dict[str, Path]:
    paths = {
        "gameplay": TEST_ASSETS_DIR / "gameplay_demo.mp4",
        "broll": TEST_ASSETS_DIR / "broll_city.mp4",
        "music": TEST_ASSETS_DIR / "bgm_synth.wav",
        "logo": TEST_ASSETS_DIR / "logo_badge.png",
    }
    if not all(p.exists() for p in paths.values()):
        from tests.generate_test_media import generate_all

        generate_all(TEST_ASSETS_DIR)
    return paths


def test_01_import_and_smart_organization(tmp_path: Path, test_assets: dict[str, Path]) -> None:
    studio = StudioController(projects_dir=tmp_path / "projects", exports_dir=tmp_path / "exports")
    studio.new_project("Test Import & Organize")

    res = studio.import_folder(TEST_ASSETS_DIR, auto_analyze=True)
    assert res["ok"] is True
    assert res["imported_count"] >= 4
    assert len(studio.project.assets) >= 4

    # Verify smart categorization and waveforms/thumbnails
    videos = [a for a in studio.project.assets.values() if a.media_type == "video"]
    audios = [a for a in studio.project.assets.values() if a.media_type == "audio"]
    images = [a for a in studio.project.assets.values() if a.media_type == "image"]
    assert len(videos) >= 2
    assert len(audios) >= 1
    assert len(images) >= 1
    for v in videos:
        assert v.thumbnail_path and Path(v.thumbnail_path).exists()
        assert v.duration > 3.0
        assert v.width == 1280 and v.height == 720
        assert len(v.waveform_peaks) > 10
        assert "scenes" in v.analysis
        assert "highlights" in v.analysis

    bins = studio.organize_media()
    assert len(bins) >= 2


def test_02_timeline_operations_undo_redo_and_recovery(tmp_path: Path, test_assets: dict[str, Path]) -> None:
    studio = StudioController(projects_dir=tmp_path / "projects", exports_dir=tmp_path / "exports")
    created = studio.new_project("Timeline Ops Test")
    pid = created["project_id"]

    imp1 = studio.import_media(test_assets["gameplay"], add_to_timeline=True)
    imp2 = studio.import_media(test_assets["broll"], add_to_timeline=True)
    c1_id = imp1["clip"]["id"]
    c2_id = imp2["clip"]["id"]

    # Split clip 1 at 4.0s
    split_res = studio.split_clip(c1_id, 4.0)
    assert split_res["ok"] is True
    right_id = split_res["right_clip"]["id"]
    assert abs(split_res["left_clip"]["duration"] - 4.0) < 0.05

    # Cut middle segment [1.0, 2.0] with ripple
    cut_res = studio.cut_clip(c1_id, 1.0, 2.0, ripple=True)
    assert cut_res["ok"] is True
    assert abs(cut_res["removed_duration"] - 1.0) < 0.05

    # Merge remaining clips with dissolve transition
    merge_res = studio.merge_clips([c1_id, right_id, c2_id], transition_type="dissolve", transition_duration=0.4)
    assert merge_res["ok"] is True

    # Speed change
    sp = studio.set_clip_speed(c2_id, 1.5)
    assert abs(sp["speed"] - 1.5) < 0.01

    # Undo & Redo
    dur_before_undo = studio.project.total_duration
    u = studio.undo()
    assert u["ok"] is True
    assert studio.project.total_duration != dur_before_undo
    r = studio.redo()
    assert r["ok"] is True
    assert abs(studio.project.total_duration - dur_before_undo) < 0.05

    # Save, export OTIO, simulate crash/corruption and recover from autosave
    saved = studio.save_project(create_autosave=True)
    assert Path(saved["path"]).exists()
    otio = studio.export_otio()
    assert Path(otio["otio_path"]).exists()
    otio_data = json.loads(Path(otio["otio_path"]).read_text(encoding="utf-8"))
    assert otio_data["OTIO_SCHEMA"] == "Timeline.1"

    # Corrupt project.json and verify recovery restores valid project
    Path(saved["path"]).write_text("{corrupt json", encoding="utf-8")
    rec = studio.recover_project(pid)
    assert rec["ok"] is True
    assert rec["project_id"] == pid
    assert studio.project.total_duration > 5.0


def test_03_silence_detection_removal_and_audio_mixing(tmp_path: Path, test_assets: dict[str, Path]) -> None:
    studio = StudioController(projects_dir=tmp_path / "projects", exports_dir=tmp_path / "exports")
    studio.new_project("Audio & Silence Test")

    imp = studio.import_media(test_assets["gameplay"], add_to_timeline=True)
    music = studio.import_media(test_assets["music"], add_to_timeline=False)
    clip_id = imp["clip"]["id"]
    orig_dur = studio.project.total_duration

    sil = studio.detect_silences_for_asset(imp["asset"]["id"], noise_db=-32.0, min_duration=0.5)
    assert sil["ok"] is True
    assert sil["count"] >= 1, f"Expected deliberate silence in gameplay_demo.mp4, got {sil}"

    rem = studio.remove_silences(noise_db=-32.0, min_duration=0.5)
    assert rem["ok"] is True
    assert rem["removed_seconds"] >= 0.8
    assert studio.project.total_duration < orig_dur - 0.7

    # Apply denoise + normalize on all voice clips and add ducked background music
    for c in studio.engine.get_track("v1").clips:
        studio.adjust_audio(c.id, denoise=True, normalize=True, fade_in=0.1, fade_out=0.1)
    bgm = studio.add_background_music(music["asset"]["id"], volume=0.22, duck_under_speech=True)
    assert bgm["audio"]["duck_under_speech"] is True

    exp = studio.export_video(
        output_path=tmp_path / "exports" / "audio_ducked.mp4",
        width=960,
        height=540,
        fps=30.0,
        burn_subtitles=False,
    )
    assert exp["ok"] is True, exp.get("error")
    assert exp["integrity"]["ok"] is True
    assert exp["integrity"]["has_audio"] is True
    assert exp["integrity"]["width"] == 960
    assert exp["integrity"]["height"] == 540
    assert exp["integrity"]["av_sync_drift_sec"] < 0.5
    # Regression guard: verify delayed multi-clip audio stays audible through the final segment (no adelay cutoff)
    ae = analyze_audio_energy(tmp_path / "exports" / "audio_ducked.mp4", window_sec=1.0)
    tail_rms = [r for t, r in zip(ae["times"], ae["rms"]) if t >= max(1.0, exp["duration"] - 2.5)]
    assert tail_rms and max(tail_rms) > 0.05, f"Unexpected trailing audio dropout: {list(zip(ae['times'], ae['rms']))}"


def test_04_local_whisper_transcription_subtitles_and_burn_in(tmp_path: Path, test_assets: dict[str, Path]) -> None:
    studio = StudioController(projects_dir=tmp_path / "projects", exports_dir=tmp_path / "exports")
    studio.new_project("Subtitles Whisper Test")
    imp = studio.import_media(test_assets["gameplay"], add_to_timeline=True)

    sub_res = studio.generate_subtitles(asset_id=imp["asset"]["id"], model_size="tiny", preset="tiktok_bold")
    assert sub_res["ok"] is True
    assert sub_res["cue_count"] >= 1
    assert len(sub_res["full_text"].strip()) >= 10
    print(f"\n[Whisper Local ({sub_res['device']})] Transcript: {sub_res['full_text']}")

    # Export SRT, VTT, ASS
    for fmt in ("srt", "vtt", "ass"):
        out = studio.export_subtitles(format=fmt, output_path=tmp_path / "exports" / f"caps.{fmt}")
        assert out["ok"] is True
        assert Path(out["path"]).stat().st_size > 20

    # Render with burned-in ASS subtitles + intro + lower third + effects + color grade + transition
    v1_clip = studio.engine.get_track("v1").clips[0]
    studio.apply_color_grade(v1_clip.id, preset="gaming_hdr")
    studio.apply_effect(v1_clip.id, "vignette", intensity=0.4)
    studio.set_animation(v1_clip.id, "zoom_in", intensity=0.12)
    studio.add_text_overlay(
        text="BOSS CLUTCH TEST",
        subtitle_text="Subtítulos + Efectos + Color",
        timeline_start=1.0,
        duration=3.0,
        style="lower_third",
        position="bottom_left",
    )
    studio.add_intro_outro("intro", title="AI Video Studio", subtitle="Prueba Integral", duration=1.5)
    studio.add_intro_outro("outro", title="¡Suscribete!", subtitle="YouTube · TikTok · Reels", duration=1.5)

    exp = studio.export_video(
        output_path=tmp_path / "exports" / "youtube_full_fx.mp4",
        profile_id="youtube_1080p",
        burn_subtitles=True,
        start_time=0.0,
        end_time=7.0,
    )
    assert exp["ok"] is True, exp.get("error")
    assert exp["integrity"]["ok"] is True
    assert exp["integrity"]["width"] == 1920
    assert exp["integrity"]["height"] == 1080
    assert 6.0 <= exp["integrity"]["duration"] <= 7.8


def test_05_vertical_smart_reframe_gameplay_split_and_custom_profile(tmp_path: Path, test_assets: dict[str, Path]) -> None:
    studio = StudioController(projects_dir=tmp_path / "projects", exports_dir=tmp_path / "exports")
    studio.new_project("Multi-Platform Vertical Test")
    imp = studio.import_media(test_assets["gameplay"], add_to_timeline=True)
    aid = imp["asset"]["id"]

    # Detect scenes & highlights
    scenes = studio.detect_scenes_for_asset(aid)
    assert scenes["scene_count"] >= 2, f"Expected >=2 scenes, got {scenes}"

    hl = studio.generate_highlights(asset_id=aid, clip_duration=4.5, max_highlights=2)
    assert hl["ok"] is True and len(hl["highlights"]) >= 1
    top = hl["highlights"][0]

    # Add sample subtitles so vertical render also validates 9:16 burned-in captions
    studio.add_subtitles(
        [
            {"start": top["start"], "end": top["start"] + 2.0, "text": "¡MOMENTO ÉPICO EN DIRECTO!"},
            {"start": top["start"] + 2.0, "end": top["end"], "text": "AI VIDEO STUDIO 9:16"},
        ],
        preset="tiktok_bold",
    )

    # 1) TikTok 9:16 Smart Reframe (OpenCV tracking)
    tt = studio.create_vertical_clip(
        asset_id=aid,
        start=top["start"],
        end=top["end"],
        profile_id="tiktok_vertical",
        output_path=tmp_path / "exports" / "tiktok_smart.mp4",
    )
    assert tt["ok"] is True, tt.get("error")
    assert tt["integrity"]["width"] == 1080
    assert tt["integrity"]["height"] == 1920

    # 2) TikTok Gameplay Split-Cam (top facecam + bottom gameplay)
    split_tt = studio.create_vertical_clip(
        asset_id=aid,
        start=4.0,
        end=8.0,
        profile_id="tiktok_gameplay_split",
        output_path=tmp_path / "exports" / "tiktok_splitcam.mp4",
    )
    assert split_tt["ok"] is True, split_tt.get("error")
    assert split_tt["integrity"]["width"] == 1080
    assert split_tt["integrity"]["height"] == 1920

    # 3) Custom platform profile (e.g. LinkedIn / IG Portrait 4:5 1080x1350)
    custom = studio.create_custom_profile(
        {
            "id": "custom_ig_portrait_4x5",
            "name": "Instagram Portrait 4:5",
            "platform": "custom",
            "width": 1080,
            "height": 1350,
            "fps": 30.0,
            "aspect_ratio": "4:5",
            "reframe_mode": "blur_bg",
        }
    )
    assert custom["ok"] is True
    exp_c = studio.export_video(
        output_path=tmp_path / "exports" / "custom_4x5.mp4",
        profile_id="custom_ig_portrait_4x5",
        start_time=0.0,
        end_time=3.5,
    )
    assert exp_c["ok"] is True, exp_c.get("error")
    assert exp_c["integrity"]["width"] == 1080
    assert exp_c["integrity"]["height"] == 1350


def test_06_rest_api_websocket_cli_and_mcp_server(tmp_path: Path, test_assets: dict[str, Path]) -> None:
    ctrl = StudioController(projects_dir=tmp_path / "projects", exports_dir=tmp_path / "exports")
    app = create_app(ctrl)
    client = TestClient(app)

    assert client.get("/api/health").json()["ok"] is True
    hw = client.get("/api/hardware").json()
    assert "ffmpeg_path" in hw

    # Import media + analyze + natural language instruction via REST API
    imp = client.post(
        "/api/media/import",
        json={"path": str(test_assets["gameplay"]), "add_to_timeline": True},
    )
    assert imp.status_code == 200
    assert imp.json()["ok"] is True

    # WebSocket live sync verification
    with client.websocket_connect("/ws") as ws:
        hello = ws.receive_json()
        assert hello["event"] == "connected"
        assert len(hello["project"]["assets"]) == 1

        # Trigger natural language dry-run and real execution
        plan = client.post(
            "/api/ai/instruct",
            json={"instruction": "Analiza el vídeo, elimina silencios, mejora el audio y añade intro", "dry_run": True},
        ).json()
        assert plan["ok"] is True and len(plan["plan"]) >= 3

        exec_res = client.post(
            "/api/ai/instruct",
            json={"instruction": "Aplica color gaming y añade intro", "dry_run": False},
        ).json()
        assert exec_res["ok"] is True

        # Verify WebSocket received live project_updated event
        ws.send_text("ping")
        seen_update = False
        for _ in range(10):
            msg = ws.receive_json()
            if msg.get("event") == "project_updated":
                seen_update = True
            if msg.get("event") == "pong":
                break
        assert seen_update is True

    # Test CLI invocation directly
    cli_proc = subprocess.run(
        ["uv", "run", "studio-cli", "hardware"],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    cli_json = json.loads(cli_proc.stdout)
    assert "ffmpeg_path" in cli_json

    # Test MCP server tool functions directly
    mcp_hw = mcp_server.studio_hardware_info()
    assert "ffmpeg_path" in mcp_hw
    mcp_tl = mcp_server.studio_inspect_timeline()
    assert "tracks" in mcp_tl


def test_07_autonomous_full_creator_package_and_storyboard(tmp_path: Path, test_assets: dict[str, Path]) -> None:
    """End-to-end test of the exact Section 10 user goal: folder -> YouTube 16:9 + TikTok/Reels 9:16."""
    # Save real demo exports into workspace exports/demo_validation/ so user and agent can inspect them too
    demo_exports = Path("exports/demo_validation")
    studio = StudioController(projects_dir=tmp_path / "projects", exports_dir=demo_exports)

    pkg = studio.produce_full_package(
        folder_path=TEST_ASSETS_DIR,
        project_name="Gameplay Showcase Autonomous",
        youtube_profile="youtube_1080p",
        vertical_profiles=["tiktok_vertical", "tiktok_gameplay_split", "instagram_reels"],
        generate_captions=True,
        remove_dead_air=True,
        max_vertical_clips=1,
    )
    assert pkg["ok"] is True, pkg
    yt_path = Path(pkg["youtube_export"]["output_path"])
    assert yt_path.exists()
    yt_check = verify_export_integrity(yt_path, expected_width=1920, expected_height=1080, expect_audio=True)
    assert yt_check["ok"] is True

    assert pkg["vertical_exports"]["created_count"] == 3
    for v_clip in pkg["vertical_exports"]["clips"]:
        assert v_clip["ok"] is True
        v_check = verify_export_integrity(
            v_clip["output_path"], expected_width=1080, expected_height=1920, expect_audio=True
        )
        assert v_check["ok"] is True

    # Generate visual storyboards for Antigravity multimodal inspection
    sb_yt = studio.extract_storyboard(str(yt_path), num_frames=6, output_path=demo_exports / "storyboard_youtube.png")
    sb_tt = studio.extract_storyboard(
        pkg["vertical_exports"]["clips"][0]["output_path"],
        num_frames=6,
        output_path=demo_exports / "storyboard_tiktok.png",
    )
    sb_split = studio.extract_storyboard(
        pkg["vertical_exports"]["clips"][1]["output_path"],
        num_frames=6,
        output_path=demo_exports / "storyboard_splitcam.png",
    )
    assert Path(sb_yt["storyboard_path"]).exists()
    assert Path(sb_tt["storyboard_path"]).exists()
    assert Path(sb_split["storyboard_path"]).exists()
