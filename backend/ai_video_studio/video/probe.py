"""FFprobe media inspection, thumbnails, frame extraction, and export integrity validation."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from ..config import find_ffmpeg, find_ffprobe
from ..core.models import MediaAsset, MediaType

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tiff"}
AUDIO_EXTS = {".mp3", ".wav", ".flac", ".aac", ".m4a", ".ogg", ".opus", ".wma"}
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v", ".flv", ".ts", ".mts"}


def _parse_fps(rate_str: str | None) -> float:
    if not rate_str or rate_str in ("0/0", "N/A"):
        return 0.0
    if "/" in rate_str:
        num, den = rate_str.split("/", 1)
        try:
            d = float(den)
            return round(float(num) / d, 3) if d > 0 else 0.0
        except ValueError:
            return 0.0
    try:
        return round(float(rate_str), 3)
    except ValueError:
        return 0.0


def run_ffprobe_json(path: str | Path) -> dict[str, Any]:
    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"Media file not found: {target}")
    ffprobe = find_ffprobe()
    proc = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(target),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed on '{target.name}': {proc.stderr.strip()}")
    return json.loads(proc.stdout)


def probe_media(path: str | Path, thumbnail_dir: Path | None = None) -> MediaAsset:
    """Inspect a local video, audio, or image file and return a structured MediaAsset."""
    target = Path(path).resolve()
    if not target.exists():
        raise FileNotFoundError(f"Media file does not exist: {target}")

    ext = target.suffix.lower()
    raw = run_ffprobe_json(target)
    streams = raw.get("streams", [])
    fmt = raw.get("format", {})

    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    if ext in IMAGE_EXTS:
        media_type: MediaType = "image"
    elif v_stream is not None and ext not in AUDIO_EXTS:
        # Distinguish album-art attached_pic in mp3 from real video
        if v_stream.get("disposition", {}).get("attached_pic") == 1 and a_stream is not None:
            media_type = "audio"
            v_stream = None
        else:
            media_type = "video"
    elif a_stream is not None or ext in AUDIO_EXTS:
        media_type = "audio"
    else:
        raise ValueError(f"Unsupported or unreadable media file: {target}")

    raw_dur = fmt.get("duration") or (v_stream or a_stream or {}).get("duration")
    if media_type == "image":
        duration = 5.0
    else:
        try:
            duration = round(max(0.0, float(raw_dur)), 4) if raw_dur else 0.0
        except (TypeError, ValueError):
            duration = 0.0

    width = int(v_stream.get("width", 0)) if v_stream else 0
    height = int(v_stream.get("height", 0)) if v_stream else 0
    fps = _parse_fps(v_stream.get("avg_frame_rate") or v_stream.get("r_frame_rate")) if v_stream else 0.0
    bitrate = int(fmt.get("bit_rate", 0) or 0)
    file_size = target.stat().st_size

    category = "image" if media_type == "image" else ("music" if media_type == "audio" else "uncategorized")
    asset = MediaAsset(
        name=target.name,
        path=str(target),
        media_type=media_type,
        category=category,  # type: ignore[arg-type]
        duration=duration,
        width=width,
        height=height,
        fps=fps,
        has_audio=a_stream is not None,
        audio_channels=int(a_stream.get("channels", 0)) if a_stream else 0,
        sample_rate=int(a_stream.get("sample_rate", 0)) if a_stream else 0,
        bitrate=bitrate,
        file_size=file_size,
        codec_video=(v_stream.get("codec_name") or "") if v_stream else "",
        codec_audio=(a_stream.get("codec_name") or "") if a_stream else "",
    )

    if thumbnail_dir and media_type in ("video", "image"):
        thumbnail_dir.mkdir(parents=True, exist_ok=True)
        thumb_path = thumbnail_dir / f"{asset.id}.jpg"
        try:
            ts = min(max(0.1, duration * 0.2), max(0.1, duration - 0.1)) if media_type == "video" else 0.0
            generate_thumbnail(target, thumb_path, timestamp=ts)
            if thumb_path.exists():
                asset.thumbnail_path = str(thumb_path)
        except Exception:
            pass

    return asset


def generate_thumbnail(
    media_path: str | Path,
    output_path: str | Path,
    timestamp: float = 0.5,
    width: int = 320,
) -> Path:
    ffmpeg = find_ffmpeg()
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{max(0.0, timestamp):.3f}",
        "-i",
        str(media_path),
        "-frames:v",
        "1",
        "-vf",
        f"scale={width}:-2",
        "-q:v",
        "4",
        str(out),
    ]
    subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=20)
    if not out.exists():
        # Retry at t=0 for very short clips or images
        cmd[6] = "0"
        subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=20)
    return out


def extract_frame(
    media_path: str | Path,
    timestamp: float,
    output_path: str | Path,
    width: int | None = None,
) -> Path:
    ffmpeg = find_ffmpeg()
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{max(0.0, timestamp):.3f}",
        "-i",
        str(media_path),
        "-frames:v",
        "1",
    ]
    if width:
        cmd.extend(["-vf", f"scale={width}:-2"])
    cmd.append(str(out))
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=20)
    if proc.returncode != 0 or not out.exists():
        raise RuntimeError(f"Failed to extract frame at {timestamp}s: {proc.stderr.strip()}")
    return out


def verify_export_integrity(
    file_path: str | Path,
    expected_width: int | None = None,
    expected_height: int | None = None,
    expected_duration: float | None = None,
    expect_audio: bool | None = None,
    duration_tolerance: float = 0.75,
) -> dict[str, Any]:
    """Post-render integrity gate checking container health, streams, dimensions, duration, and A/V sync."""
    target = Path(file_path)
    issues: list[str] = []
    warnings: list[str] = []

    if not target.exists():
        return {"ok": False, "file_exists": False, "issues": [f"Output file does not exist: {target}"]}

    size_bytes = target.stat().st_size
    if size_bytes < 1024:
        issues.append(f"Output file suspiciously small ({size_bytes} bytes).")

    try:
        raw = run_ffprobe_json(target)
    except Exception as exc:
        return {"ok": False, "file_exists": True, "size_bytes": size_bytes, "issues": [str(exc)]}

    streams = raw.get("streams", [])
    fmt = raw.get("format", {})
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    if v_stream is None:
        issues.append("No video stream found in exported file.")

    actual_w = int(v_stream.get("width", 0)) if v_stream else 0
    actual_h = int(v_stream.get("height", 0)) if v_stream else 0
    actual_fps = _parse_fps(v_stream.get("avg_frame_rate") or v_stream.get("r_frame_rate")) if v_stream else 0.0
    v_dur = float(v_stream.get("duration") or fmt.get("duration") or 0.0) if v_stream else 0.0
    a_dur = float(a_stream.get("duration") or fmt.get("duration") or 0.0) if a_stream else 0.0
    total_dur = float(fmt.get("duration") or v_dur or 0.0)

    if expected_width and actual_w != expected_width:
        issues.append(f"Width mismatch: expected {expected_width}, got {actual_w}.")
    if expected_height and actual_h != expected_height:
        issues.append(f"Height mismatch: expected {expected_height}, got {actual_h}.")
    if expected_duration is not None and abs(total_dur - expected_duration) > duration_tolerance:
        warnings.append(
            f"Duration differs from estimate ({total_dur:.2f}s vs expected {expected_duration:.2f}s)."
        )
    if expect_audio is True and a_stream is None:
        issues.append("Expected an audio stream but none was found.")

    av_drift = abs(v_dur - a_dur) if (v_stream and a_stream and v_dur > 0 and a_dur > 0) else 0.0
    if av_drift > 0.5:
        warnings.append(f"Audio/Video stream duration drift detected: {av_drift:.3f}s (V={v_dur:.2f}s, A={a_dur:.2f}s).")

    # Quick decode check via ffmpeg null output on first/last packet
    ffmpeg = find_ffmpeg()
    decode_check = subprocess.run(
        [ffmpeg, "-v", "error", "-i", str(target), "-t", "2", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    if decode_check.returncode != 0 or decode_check.stderr.strip():
        issues.append(f"Decode check reported errors: {decode_check.stderr.strip()[:300]}")

    return {
        "ok": len(issues) == 0,
        "path": str(target),
        "size_bytes": size_bytes,
        "duration": round(total_dur, 4),
        "width": actual_w,
        "height": actual_h,
        "fps": actual_fps,
        "video_codec": (v_stream.get("codec_name") or "") if v_stream else "",
        "audio_codec": (a_stream.get("codec_name") or "") if a_stream else "",
        "has_audio": a_stream is not None,
        "av_sync_drift_sec": round(av_drift, 4),
        "issues": issues,
        "warnings": warnings,
    }
