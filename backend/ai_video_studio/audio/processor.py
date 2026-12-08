"""Audio signal analysis: silence detection, LUFS loudness, RMS energy, and UI waveforms."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

import numpy as np

from ..config import find_ffmpeg


def extract_audio_wav(
    media_path: str | Path,
    output_wav: str | Path,
    sample_rate: int = 16000,
    mono: bool = True,
) -> Path:
    """Extract PCM 16-bit WAV audio from any video or audio file."""
    ffmpeg = find_ffmpeg()
    out = Path(output_wav)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(media_path),
        "-vn",
        "-acodec",
        "pcm_s16le",
        "-ar",
        str(sample_rate),
        "-ac",
        "1" if mono else "2",
        str(out),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=120)
    if proc.returncode != 0 or not out.exists():
        raise RuntimeError(f"Failed to extract audio from '{media_path}': {proc.stderr.strip()}")
    return out


def _read_pcm_mono(media_path: str | Path, sample_rate: int = 8000) -> np.ndarray:
    """Stream mono float32 samples in [-1, 1] directly from FFmpeg stdout (fast, no temp files)."""
    ffmpeg = find_ffmpeg()
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(media_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        str(sample_rate),
        "-f",
        "s16le",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, check=False, timeout=120)
    if proc.returncode != 0 or not proc.stdout:
        return np.array([], dtype=np.float32)
    samples = np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    return samples


def extract_waveform_peaks(media_path: str | Path, num_buckets: int = 240) -> list[float]:
    """Compute normalized [0.0..1.0] amplitude peaks for timeline waveform visualization."""
    samples = _read_pcm_mono(media_path, sample_rate=4000)
    if samples.size == 0:
        return []
    buckets = max(16, min(num_buckets, samples.size))
    chunks = np.array_split(np.abs(samples), buckets)
    peaks = [round(float(np.max(c)) if c.size else 0.0, 4) for c in chunks]
    max_p = max(peaks) if peaks else 1.0
    if max_p > 0:
        peaks = [round(p / max_p, 4) for p in peaks]
    return peaks


def detect_silences(
    media_path: str | Path,
    noise_db: float = -35.0,
    min_duration: float = 0.6,
    keep_padding: float = 0.12,
) -> list[dict[str, float]]:
    """Detect silence intervals using FFmpeg silencedetect with natural speech padding."""
    ffmpeg = find_ffmpeg()
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-i",
        str(media_path),
        "-af",
        f"silencedetect=noise={noise_db}dB:d={min_duration}",
        "-f",
        "null",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=120)
    stderr = proc.stderr

    starts: list[float] = []
    intervals: list[dict[str, float]] = []
    start_re = re.compile(r"silence_start:\s*([0-9.]+)")
    end_re = re.compile(r"silence_end:\s*([0-9.]+)\s*\|\s*silence_duration:\s*([0-9.]+)")

    for line in stderr.splitlines():
        m_start = start_re.search(line)
        if m_start:
            starts.append(float(m_start.group(1)))
            continue
        m_end = end_re.search(line)
        if m_end:
            end_t = float(m_end.group(1))
            dur = float(m_end.group(2))
            start_t = starts.pop(0) if starts else max(0.0, end_t - dur)
            cut_s = round(start_t + keep_padding, 4)
            cut_e = round(end_t - keep_padding, 4)
            if cut_e - cut_s >= 0.1:
                intervals.append(
                    {
                        "raw_start": round(start_t, 4),
                        "raw_end": round(end_t, 4),
                        "cut_start": cut_s,
                        "cut_end": cut_e,
                        "duration": round(cut_e - cut_s, 4),
                    }
                )
    return intervals


def measure_loudness(media_path: str | Path) -> dict[str, Any]:
    """Measure EBU R128 integrated loudness (LUFS), true peak, and loudness range."""
    ffmpeg = find_ffmpeg()
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-i",
        str(media_path),
        "-af",
        "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
        "-f",
        "null",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=120)
    match = re.search(r"\{\s*\"input_i\".*?\}", proc.stderr, re.DOTALL)
    if not match:
        return {"ok": False, "integrated_lufs": None, "true_peak_dbtp": None, "lra": None}
    try:
        data = json.loads(match.group(0))
        return {
            "ok": True,
            "integrated_lufs": float(data.get("input_i", -24.0)),
            "true_peak_dbtp": float(data.get("input_tp", -1.0)),
            "lra": float(data.get("input_lra", 7.0)),
            "threshold": float(data.get("input_thresh", -34.0)),
        }
    except Exception:
        return {"ok": False, "integrated_lufs": None}


def analyze_audio_energy(
    media_path: str | Path,
    window_sec: float = 0.5,
) -> dict[str, Any]:
    """Compute time-indexed RMS energy curve (used for highlight detection and pacing analysis)."""
    sr = 8000
    samples = _read_pcm_mono(media_path, sample_rate=sr)
    if samples.size == 0:
        return {"window_sec": window_sec, "times": [], "rms": [], "mean_rms": 0.0, "peak_times": []}

    step = max(1, int(sr * window_sec))
    num_win = max(1, samples.size // step)
    trimmed = samples[: num_win * step].reshape(num_win, step)
    rms = np.sqrt(np.mean(trimmed ** 2, axis=1))
    times = [round(i * window_sec, 3) for i in range(num_win)]

    mean_rms = float(np.mean(rms))
    std_rms = float(np.std(rms))
    max_rms = float(np.max(rms)) if rms.size else 1.0
    norm_rms = (rms / max_rms).tolist() if max_rms > 1e-6 else [0.0] * num_win

    thresh = mean_rms + 0.9 * std_rms
    peak_times = [times[i] for i in range(num_win) if rms[i] >= thresh and rms[i] > 0.02]

    return {
        "window_sec": window_sec,
        "times": times,
        "rms": [round(v, 4) for v in norm_rms],
        "mean_rms": round(mean_rms, 5),
        "std_rms": round(std_rms, 5),
        "peak_times": peak_times,
    }
