"""Smart horizontal-to-vertical (16:9 -> 9:16) auto-reframe tracking using OpenCV face & saliency detection."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np


def compute_smart_reframe_keyframes(
    media_path: str | Path,
    source_start: float = 0.0,
    source_end: float | None = None,
    sample_interval: float = 0.5,
    smoothing_alpha: float = 0.35,
) -> list[dict[str, Any]]:
    """Track the primary subject (face first, motion/edge saliency fallback) and output smooth normalized keyframes."""
    target = Path(media_path)
    cap = cv2.VideoCapture(str(target))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video for smart reframe: {target}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    duration = total_frames / fps if fps > 0 else 0.0
    s_time = max(0.0, source_start)
    e_time = min(duration, source_end) if source_end is not None else duration
    if e_time <= s_time:
        cap.release()
        return [{"time": 0.0, "center_x": 0.5, "center_y": 0.5}]

    face_cls = getattr(cv2, "CascadeClassifier", None)
    face_cascade = None
    if face_cls is not None:
        try:
            casc = face_cls(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
            if not casc.empty():
                face_cascade = casc
        except Exception:
            face_cascade = None

    raw_points: list[tuple[float, float, float, str]] = []
    prev_gray: np.ndarray | None = None
    t = s_time
    while t <= e_time + 1e-3:
        frame_no = min(max(0, int(round(t * fps))), max(0, total_frames - 1))
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_no)
        ok, frame = cap.read()
        if not ok:
            break

        small = cv2.resize(frame, (320, 180))
        h, w = small.shape[:2]
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)

        cx, cy = 0.5, 0.5
        source_kind = "center"

        # 1. Face detection priority (OpenCV 4.x Haar if available)
        faces = ()
        if face_cascade is not None:
            faces = face_cascade.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=4, minSize=(24, 24))
        if len(faces) > 0:
            fx, fy, fw, fh = max(faces, key=lambda b: b[2] * b[3])
            cx = (fx + fw * 0.5) / w
            cy = (fy + fh * 0.5) / h
            source_kind = "face"
        else:
            # 2. Combined motion + visual edge saliency centroid
            edges = cv2.Canny(gray, 70, 160).astype(np.float32) / 255.0
            if prev_gray is not None:
                motion = cv2.absdiff(gray, prev_gray).astype(np.float32) / 255.0
                weight_map = motion * 0.7 + edges * 0.3
            else:
                weight_map = edges
            # Slight center bias so empty corners don't pull the camera wildly
            xs = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
            ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
            total_w = float(np.sum(weight_map))
            if total_w > 5.0:
                sal_x = float(np.sum(weight_map * xs) / total_w)
                sal_y = float(np.sum(weight_map * ys) / total_w)
                cx = 0.72 * sal_x + 0.28 * 0.5
                cy = 0.72 * sal_y + 0.28 * 0.5
                source_kind = "saliency"

        prev_gray = gray
        rel_t = round(t - s_time, 3)
        raw_points.append((rel_t, max(0.15, min(0.85, cx)), max(0.2, min(0.8, cy)), source_kind))
        t += max(0.2, sample_interval)

    cap.release()
    if not raw_points:
        return [{"time": 0.0, "center_x": 0.5, "center_y": 0.5}]

    # Exponential moving average damping for cinematic camera pan stability
    smoothed: list[dict[str, Any]] = []
    cur_x = raw_points[0][1]
    cur_y = raw_points[0][2]
    for rel_t, rx, ry, kind in raw_points:
        cur_x = smoothing_alpha * rx + (1.0 - smoothing_alpha) * cur_x
        cur_y = smoothing_alpha * ry + (1.0 - smoothing_alpha) * cur_y
        smoothed.append(
            {
                "time": rel_t,
                "center_x": round(cur_x, 4),
                "center_y": round(cur_y, 4),
                "tracker": kind,
            }
        )
    return smoothed
