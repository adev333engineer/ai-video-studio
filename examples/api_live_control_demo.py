"""Example 2: Driving a live AI Video Studio GUI session remotely via the REST API (live WebSocket sync)."""

from __future__ import annotations

import httpx

from ai_video_studio.config import TEST_ASSETS_DIR

API = "http://127.0.0.1:8765"


def main() -> None:
    with httpx.Client(base_url=API, timeout=180.0) as client:
        print("1. Creating new project...")
        client.post("/api/projects/new", json={"name": "Live API Demo", "width": 1920, "height": 1080, "fps": 30, "target_platform": "youtube"}).raise_for_status()

        print("2. Importing gameplay & music...")
        gp = client.post("/api/media/import", json={"path": str(TEST_ASSETS_DIR / "gameplay_demo.mp4"), "add_to_timeline": True}).json()
        bgm = client.post("/api/media/import", json={"path": str(TEST_ASSETS_DIR / "bgm_synth.wav"), "add_to_timeline": False}).json()

        clip_id = gp["clip"]["id"]
        print("3. Applying Gaming HDR color grade, vignette, and intro card...")
        client.patch(f"/api/clips/{clip_id}", json={"color_grade": {"preset": "gaming_hdr"}}).raise_for_status()
        client.post(f"/api/clips/{clip_id}/effects", json={"effect_type": "vignette", "intensity": 0.45}).raise_for_status()
        client.post("/api/overlays/intro-outro", json={"kind": "intro", "title": "LIVE API STUDIO DEMO", "subtitle": "Controlled by Antigravity", "duration": 2.0}).raise_for_status()
        client.post("/api/audio/background-music", json={"asset_id": bgm["asset"]["id"], "volume": 0.22, "duck_under_speech": True}).raise_for_status()

        print("4. Analyzing AI highlights & generating subtitles...")
        client.post("/api/ai/analyze-all").raise_for_status()
        client.post("/api/ai/subtitles", json={"preset": "tiktok_bold", "model_size": "tiny"}).raise_for_status()

        print("5. Inspecting live timeline:")
        tl = client.get("/api/timeline/inspect").json()
        print(f"Project: {tl['project_name']} | Duration: {tl['total_duration']}s | Subtitles: {tl['subtitle_count']} | Markers: {tl['marker_count']}")


if __name__ == "__main__":
    main()
