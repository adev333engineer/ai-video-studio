"""Local AI content analyzer: scene detection, visual motion, highlight scoring, classification & recommendations."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d

from ..audio.processor import analyze_audio_energy, detect_silences, measure_loudness
from ..core.models import MediaAsset, MediaCategory, Project, SubtitleCue

HOOK_KEYWORDS = {
    "wow",
    "increible",
    "increíble",
    "imposible",
    "secreto",
    "epico",
    "épico",
    "cuidado",
    "mira",
    "victoria",
    "clutch",
    "boss",
    "ganamos",
    "best",
    "insane",
    "secret",
    "finally",
    "important",
    "tip",
    "truco",
    "clave",
}


def detect_scenes(
    media_path: str | Path,
    threshold: float = 26.0,
    min_scene_len_sec: float = 0.8,
) -> list[dict[str, Any]]:
    """Detect scene cut boundaries via PySceneDetect ContentDetector with OpenCV fallback."""
    target = Path(media_path)
    if not target.exists():
        raise FileNotFoundError(f"Video file not found: {target}")

    try:
        from scenedetect import ContentDetector, open_video
        from scenedetect.scene_manager import SceneManager

        video = open_video(str(target))
        fps = video.frame_rate or 30.0
        sm = SceneManager()
        sm.add_detector(ContentDetector(threshold=threshold, min_scene_len=max(1, int(min_scene_len_sec * fps))))
        sm.detect_scenes(video, show_progress=False)
        scene_list = sm.get_scene_list(start_in_scene=True)
        scenes: list[dict[str, Any]] = []
        for idx, (s, e) in enumerate(scene_list):
            st = round(float(s.seconds if hasattr(s, "seconds") else s.get_seconds()), 3)
            et = round(float(e.seconds if hasattr(e, "seconds") else e.get_seconds()), 3)
            scenes.append({"index": idx, "start": st, "end": et, "duration": round(et - st, 3)})
        if scenes:
            return scenes
    except Exception:
        pass

    # Deterministic OpenCV HSV histogram fallback
    cap = cv2.VideoCapture(str(target))
    if not cap.isOpened():
        return []
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    duration = total_frames / fps if fps > 0 else 0.0
    step = max(1, int(fps / 4.0))
    cuts = [0.0]
    prev_hist = None
    frame_idx = 0
    while True:
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ok, frame = cap.read()
        if not ok:
            break
        small = cv2.resize(frame, (160, 90))
        hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1], None, [16, 16], [0, 180, 0, 256])
        cv2.normalize(hist, hist)
        if prev_hist is not None:
            diff = float(cv2.compareHist(prev_hist, hist, cv2.HISTCMP_BHATTACHARYYA))
            t = frame_idx / fps
            if diff > 0.32 and t - cuts[-1] >= min_scene_len_sec:
                cuts.append(round(t, 3))
        prev_hist = hist
        frame_idx += step
    cap.release()
    if duration > cuts[-1] + 0.1:
        cuts.append(round(duration, 3))
    return [
        {"index": i, "start": cuts[i], "end": cuts[i + 1], "duration": round(cuts[i + 1] - cuts[i], 3)}
        for i in range(len(cuts) - 1)
    ]


def _load_face_cascade() -> Any:
    """Safely load Haar cascade on OpenCV 4.x; returns None cleanly on OpenCV 5.x where removed."""
    cls = getattr(cv2, "CascadeClassifier", None)
    if cls is None:
        return None
    try:
        casc = cls(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        return None if casc.empty() else casc
    except Exception:
        return None


def _detect_skin_face_candidate(bgr_small: np.ndarray) -> tuple[float, float] | None:
    """Lightweight OpenCV 5.x-safe skin-tone region detector for portrait/facecam presence."""
    ycrcb = cv2.cvtColor(bgr_small, cv2.COLOR_BGR2YCrCb)
    mask = cv2.inRange(ycrcb, np.array([45, 133, 77], dtype=np.uint8), np.array([245, 173, 127], dtype=np.uint8))
    h, w = mask.shape[:2]
    area_ratio = float(np.count_nonzero(mask)) / max(1, h * w)
    if 0.025 <= area_ratio <= 0.45:
        ys, xs = np.nonzero(mask)
        return float(np.mean(xs)) / w, float(np.mean(ys)) / h
    return None


def analyze_visual_motion(
    media_path: str | Path,
    sample_fps: float = 2.0,
) -> dict[str, Any]:
    """Analyze frame-to-frame visual motion, exposure, color saturation, and face presence."""
    target = Path(media_path)
    cap = cv2.VideoCapture(str(target))
    if not cap.isOpened():
        return {"ok": False, "times": [], "motion": []}

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    step = max(1, int(round(fps / max(0.5, sample_fps))))

    face_cascade = _load_face_cascade()

    times: list[float] = []
    motions: list[float] = []
    brightness_vals: list[float] = []
    saturation_vals: list[float] = []
    face_hits = 0
    sampled = 0
    prev_gray: np.ndarray | None = None

    frame_idx = 0
    while frame_idx < max(1, total_frames):
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ok, frame = cap.read()
        if not ok:
            break
        small = cv2.resize(frame, (320, 180))
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)

        brightness_vals.append(float(np.mean(gray)) / 255.0)
        saturation_vals.append(float(np.mean(hsv[:, :, 1])) / 255.0)

        if prev_gray is not None:
            delta = float(np.mean(cv2.absdiff(gray, prev_gray))) / 255.0
        else:
            delta = 0.0
        prev_gray = gray

        if sampled % 2 == 0:
            if face_cascade is not None:
                faces = face_cascade.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=4, minSize=(24, 24))
                if len(faces) > 0:
                    face_hits += 1
            elif _detect_skin_face_candidate(small) is not None:
                face_hits += 1

        times.append(round(frame_idx / fps, 3))
        motions.append(round(delta, 4))
        sampled += 1
        frame_idx += step

    cap.release()
    if not motions:
        return {"ok": False, "times": [], "motion": []}

    arr = np.array(motions, dtype=np.float32)
    max_m = float(np.max(arr)) if arr.size else 1.0
    norm_motion = (arr / max_m).tolist() if max_m > 1e-5 else [0.0] * len(motions)

    return {
        "ok": True,
        "times": times,
        "motion_raw": motions,
        "motion": [round(v, 4) for v in norm_motion],
        "mean_motion": round(float(np.mean(arr)), 4),
        "mean_brightness": round(float(np.mean(brightness_vals)), 4),
        "mean_saturation": round(float(np.mean(saturation_vals)), 4),
        "face_presence_ratio": round(face_hits / max(1, (sampled + 1) // 2), 3),
    }


def detect_highlights(
    media_path: str | Path,
    duration: float,
    clip_duration: float = 12.0,
    max_highlights: int = 5,
    transcript_cues: list[SubtitleCue] | None = None,
    scenes: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Multi-modal highlight detector combining audio spikes, visual action, scene density, and transcript hooks."""
    win = 0.5
    n_bins = max(2, int(np.ceil(max(1.0, duration) / win)))
    audio_curve = np.zeros(n_bins, dtype=np.float32)
    motion_curve = np.zeros(n_bins, dtype=np.float32)
    hook_curve = np.zeros(n_bins, dtype=np.float32)

    a_info = analyze_audio_energy(media_path, window_sec=win)
    for t, val in zip(a_info.get("times", []), a_info.get("rms", [])):
        b = min(n_bins - 1, int(t / win))
        audio_curve[b] = max(audio_curve[b], float(val))

    v_info = analyze_visual_motion(media_path, sample_fps=2.0)
    for t, val in zip(v_info.get("times", []), v_info.get("motion", [])):
        b = min(n_bins - 1, int(t / win))
        motion_curve[b] = max(motion_curve[b], float(val))

    if transcript_cues:
        for cue in transcript_cues:
            b = min(n_bins - 1, int(cue.start / win))
            txt_low = cue.text.lower()
            score = 0.25
            if "!" in cue.text or "?" in cue.text:
                score += 0.35
            if any(k in txt_low for k in HOOK_KEYWORDS):
                score += 0.4
            hook_curve[b] = min(1.0, max(hook_curve[b], score))

    # Weighted fusion
    has_audio = float(np.max(audio_curve)) > 0.01
    has_video = float(np.max(motion_curve)) > 0.01
    has_hooks = float(np.max(hook_curve)) > 0.01

    w_a = 0.45 if has_audio else 0.0
    w_v = 0.40 if has_video else 0.0
    w_h = 0.25 if has_hooks else 0.0
    w_sum = max(0.01, w_a + w_v + w_h)
    combined = (w_a * audio_curve + w_v * motion_curve + w_h * hook_curve) / w_sum

    if scenes:
        for sc in scenes:
            b = min(n_bins - 1, int(sc["start"] / win))
            combined[b] = min(1.0, combined[b] + 0.12)

    smooth = gaussian_filter1d(combined, sigma=max(1.0, clip_duration / (win * 6.0)))
    target_len = min(max(2.0, clip_duration), max(2.0, duration))
    win_bins = max(1, int(round(target_len / win)))

    # Sliding window score
    candidates: list[tuple[float, int]] = []
    for start_b in range(0, max(1, n_bins - win_bins + 1)):
        end_b = min(n_bins, start_b + win_bins)
        window_slice = smooth[start_b:end_b]
        score = float(np.mean(window_slice) * 0.65 + np.max(window_slice) * 0.35)
        candidates.append((score, start_b))
    candidates.sort(key=lambda x: x[0], reverse=True)

    selected: list[dict[str, Any]] = []
    min_gap = max(1.0, target_len * 0.7)
    for score, start_b in candidates:
        st = round(start_b * win, 2)
        et = round(min(duration, st + target_len), 2)
        if et - st < 1.5:
            continue
        if any(not (et <= s["start"] + 0.5 or st >= s["end"] - 0.5) or abs(st - s["start"]) < min_gap for s in selected):
            continue

        # Build clear human/agent explanation
        sub_a = float(np.max(audio_curve[start_b : min(n_bins, start_b + win_bins)]))
        sub_v = float(np.max(motion_curve[start_b : min(n_bins, start_b + win_bins)]))
        sub_h = float(np.max(hook_curve[start_b : min(n_bins, start_b + win_bins)]))
        reasons: list[str] = []
        if sub_a > 0.6:
            reasons.append("audio energy spike")
        if sub_v > 0.55:
            reasons.append("high visual motion/action")
        if sub_h > 0.45:
            reasons.append("engaging speech hook")
        if not reasons:
            reasons.append("top relative pacing window")

        selected.append(
            {
                "rank": len(selected) + 1,
                "start": st,
                "end": et,
                "duration": round(et - st, 2),
                "score": round(min(1.0, max(0.05, score)), 3),
                "audio_peak": round(sub_a, 3),
                "motion_peak": round(sub_v, 3),
                "reason": " + ".join(reasons),
            }
        )
        if len(selected) >= max_highlights:
            break

    return selected


def classify_asset(asset: MediaAsset, analysis: dict[str, Any]) -> tuple[MediaCategory, list[str]]:
    """Infer semantic MediaCategory and smart organization tags from asset + signal metrics."""
    tags: list[str] = []
    name_low = asset.name.lower()

    if asset.media_type == "image":
        tags.append("image")
        if any(k in name_low for k in ("logo", "thumb", "overlay", "banner", "icon")):
            return "graphic", tags + ["graphic"]
        return "image", tags

    if asset.media_type == "audio":
        if any(k in name_low for k in ("sfx", "effect", "whoosh", "click", "boom")) or asset.duration < 4.0:
            return "sfx", ["audio", "short_sfx"]
        if any(k in name_low for k in ("voice", "narration", "voz", "mic", "speech")):
            return "voiceover", ["audio", "voice"]
        return "music", ["audio", "background_music"]

    # Video classification
    if asset.width >= 3840:
        tags.append("4k")
    elif asset.width >= 1920:
        tags.append("1080p")
    elif asset.width > 0:
        tags.append(f"{asset.height}p")
    if asset.fps >= 55:
        tags.append("60fps")
    if asset.width > asset.height:
        tags.append("horizontal_16_9")
    elif asset.height > asset.width:
        tags.append("vertical_9_16")
    else:
        tags.append("square_1_1")

    visual = analysis.get("visual", {})
    face_ratio = float(visual.get("face_presence_ratio", 0.0))
    mean_motion = float(visual.get("mean_motion", 0.0))
    silences = analysis.get("silences", [])
    silence_ratio = sum(s.get("duration", 0.0) for s in silences) / max(0.1, asset.duration)

    if silence_ratio > 0.12:
        tags.append("has_dead_air")
    if mean_motion > 0.06:
        tags.append("high_motion")
    if face_ratio > 0.35:
        tags.append("face_detected")

    loudness = analysis.get("loudness", {}).get("integrated_lufs")
    if loudness is not None:
        if loudness < -20.0:
            tags.append("quiet_audio")
        elif loudness > -10.0:
            tags.append("loud_audio")

    if any(k in name_low for k in ("game", "gameplay", "match", "play", "boss", "clip")):
        return "gameplay", tags + ["gameplay"]
    if any(k in name_low for k in ("broll", "b-roll", "stock", "cutaway")):
        return "broll", tags + ["broll"]
    if face_ratio >= 0.35 and asset.has_audio:
        return "talking_head", tags + ["talking_head"]
    if mean_motion >= 0.065 or asset.fps >= 55:
        return "gameplay", tags + ["action"]
    if not asset.has_audio:
        return "broll", tags + ["silent_broll"]
    return "talking_head" if face_ratio > 0.1 else "broll", tags


def analyze_media_content(
    asset: MediaAsset,
    highlight_duration: float = 10.0,
) -> dict[str, Any]:
    """Run comprehensive local multimodal analysis on a MediaAsset."""
    result: dict[str, Any] = {"media_type": asset.media_type}

    if asset.has_audio or asset.media_type == "audio":
        result["loudness"] = measure_loudness(asset.path)
        result["silences"] = detect_silences(asset.path)
        result["silence_total_sec"] = round(sum(s["duration"] for s in result["silences"]), 3)
        result["silence_ratio"] = round(result["silence_total_sec"] / max(0.1, asset.duration), 3)

    if asset.media_type == "video":
        scenes = detect_scenes(asset.path)
        visual = analyze_visual_motion(asset.path)
        highlights = detect_highlights(
            asset.path,
            duration=asset.duration,
            clip_duration=min(highlight_duration, max(3.0, asset.duration * 0.45)),
            max_highlights=5,
            scenes=scenes,
        )
        result["scenes"] = scenes
        result["scene_count"] = len(scenes)
        result["visual"] = {k: v for k, v in visual.items() if k not in ("times", "motion", "motion_raw")}
        result["highlights"] = highlights

    category, tags = classify_asset(asset, result)
    result["recommended_category"] = category
    result["tags"] = sorted(set(tags))
    return result


def generate_edit_recommendations(project: Project) -> list[dict[str, Any]]:
    """Inspect current project assets and timeline to propose concrete, executable edit improvements."""
    recs: list[dict[str, Any]] = []
    v_tracks = [t for t in project.tracks if t.track_type == "video"]
    main_clips = [c for t in v_tracks for c in t.clips if c.enabled]

    # 1. Dead air / silences
    for asset in project.assets.values():
        s_ratio = float(asset.analysis.get("silence_ratio", 0.0))
        if s_ratio >= 0.08:
            recs.append(
                {
                    "id": f"rec_silence_{asset.id}",
                    "priority": "high",
                    "category": "pacing",
                    "title": f"Remove dead air in {asset.name} ({int(s_ratio * 100)}% silence)",
                    "description": f"Detected {asset.analysis.get('silence_total_sec', 0):.1f}s of silence. Trimming pauses tightens viewer retention.",
                    "action": "remove_silences",
                    "params": {"noise_db": -35.0, "min_duration": 0.6},
                }
            )

        loudness = asset.analysis.get("loudness", {}).get("integrated_lufs")
        if loudness is not None and (loudness < -18.5 or loudness > -10.5):
            recs.append(
                {
                    "id": f"rec_loud_{asset.id}",
                    "priority": "high",
                    "category": "audio",
                    "title": f"Normalize loudness on {asset.name} ({loudness:.1f} LUFS -> -14 LUFS)",
                    "description": "Audio level is outside standard YouTube/TikTok/Reels loudness targets.",
                    "action": "normalize_audio",
                    "params": {"target_lufs": -14.0},
                }
            )

        visual = asset.analysis.get("visual", {})
        if visual.get("mean_brightness") is not None and visual["mean_brightness"] < 0.28:
            recs.append(
                {
                    "id": f"rec_grade_{asset.id}",
                    "priority": "medium",
                    "category": "color",
                    "title": f"Brighten & boost contrast on {asset.name}",
                    "description": "Footage appears dark; applying a Vibrant / Gaming HDR color grade improves visibility on mobile screens.",
                    "action": "apply_color_preset",
                    "params": {"preset": "gaming_hdr" if asset.category == "gameplay" else "vibrant"},
                }
            )

        highlights = asset.analysis.get("highlights", [])
        if highlights and asset.width > asset.height:
            top = highlights[0]
            recs.append(
                {
                    "id": f"rec_short_{asset.id}",
                    "priority": "high",
                    "category": "repurpose",
                    "title": f"Create 9:16 Vertical Short from top highlight ({top['start']}s-{top['end']}s)",
                    "description": f"Top moment scored {top['score']} ({top['reason']}). Ready for TikTok & Instagram Reels.",
                    "action": "create_vertical_clip",
                    "params": {
                        "asset_id": asset.id,
                        "start": top["start"],
                        "end": top["end"],
                        "profile_id": "tiktok_vertical",
                    },
                }
            )

    # 2. Subtitles missing
    has_spoken_media = any(a.has_audio and a.media_type == "video" for a in project.assets.values())
    if has_spoken_media and not project.subtitles:
        recs.append(
            {
                "id": "rec_subtitles",
                "priority": "high",
                "category": "subtitles",
                "title": "Auto-generate synchronized subtitles",
                "description": "Captions significantly increase watch-time across YouTube, TikTok, and Instagram Reels.",
                "action": "generate_subtitles",
                "params": {"preset": "tiktok_bold" if project.settings.height > project.settings.width else "youtube_clean"},
            }
        )

    # 3. Transitions between multiple clips
    if len(main_clips) >= 2 and all(c.transition_in.type == "none" for c in main_clips[1:]):
        recs.append(
            {
                "id": "rec_transitions",
                "priority": "medium",
                "category": "editing",
                "title": "Add smooth transitions between clips",
                "description": f"Found {len(main_clips)} clips on the video track with hard cuts only.",
                "action": "apply_transitions_all",
                "params": {"transition_type": "dissolve", "duration": 0.4},
            }
        )

    # 4. Intro/Outro for YouTube
    has_intro = any(c.clip_type == "intro" for c in main_clips)
    if project.settings.target_platform == "youtube" and main_clips and not has_intro:
        recs.append(
            {
                "id": "rec_intro",
                "priority": "low",
                "category": "branding",
                "title": "Add YouTube intro title card",
                "description": "A short branded intro card gives long-form YouTube videos a polished hook.",
                "action": "add_intro",
                "params": {"title": project.name, "subtitle": "Produced with AI Video Studio", "duration": 2.5},
            }
        )

    return recs
