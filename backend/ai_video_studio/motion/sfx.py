"""Procedural sound design (SFX) synthesizer & musical beat/onset detector."""

from __future__ import annotations

import wave
from pathlib import Path
from typing import Any

import numpy as np
from scipy.signal import butter, find_peaks, lfilter

from ..audio.processor import _read_pcm_mono

SFX_CATALOG: dict[str, dict[str, Any]] = {
    "impact_boom": {
        "description": "Cinematic sub-bass impact boom with punchy attack transient (ideal for PERFECT TIMING / Death Charge).",
        "default_duration": 1.1,
    },
    "whoosh": {
        "description": "Fast stereo air-sweep whoosh for transitions, text slams, and camera pans.",
        "default_duration": 0.55,
    },
    "riser": {
        "description": "Tension-building upward pitch and filter sweep leading into a climax.",
        "default_duration": 1.8,
    },
    "hitmarker": {
        "description": "Crisp gaming hitmarker / headshot confirmation click.",
        "default_duration": 0.16,
    },
    "glitch_zap": {
        "description": "Digital chromatic glitch zap for distortion/glitch cuts.",
        "default_duration": 0.32,
    },
    "pop": {
        "description": "Clean tactile pop for subtitles, badges, callouts, and UI counters.",
        "default_duration": 0.14,
    },
    "victory_chime": {
        "description": "Warm shimmering major-chord synth fanfare for victories and highlights.",
        "default_duration": 1.4,
    },
}


def _write_stereo_wav(path: Path, left: np.ndarray, right: np.ndarray, sr: int = 48000) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    stereo = np.stack([left, right], axis=1)
    peak = float(np.max(np.abs(stereo))) if stereo.size else 1.0
    if peak > 0.96:
        stereo = stereo * (0.94 / peak)
    pcm = (np.clip(stereo, -0.98, 0.98) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return path


class ProceduralSFXEngine:
    """Synthesizes studio-quality 48kHz stereo sound effects completely offline."""

    def generate(
        self,
        sfx_type: str,
        output_path: str | Path,
        duration: float | None = None,
        intensity: float = 0.85,
        sr: int = 48000,
        seed: int = 7,
    ) -> Path:
        if sfx_type not in SFX_CATALOG:
            raise ValueError(f"Unknown SFX type '{sfx_type}'. Available: {list(SFX_CATALOG.keys())}")
        dur = max(0.08, min(6.0, float(duration or SFX_CATALOG[sfx_type]["default_duration"])))
        n = int(sr * dur)
        t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
        rng = np.random.default_rng(seed)
        gain = max(0.1, min(1.0, float(intensity)))

        if sfx_type == "impact_boom":
            # Pitch-dropping sub sine (110Hz -> 30Hz) + noisy punch burst
            freq = 30.0 + 85.0 * np.exp(-t * 9.5)
            phase = 2.0 * np.pi * np.cumsum(freq) / sr
            sub = np.sin(phase) * np.exp(-t * 3.4) * 0.95
            punch_env = np.exp(-t * 32.0)
            noise = rng.normal(0.0, 1.0, n).astype(np.float32)
            b, a = butter(2, 1800.0 / (sr * 0.5), btype="low")
            punch = lfilter(b, a, noise) * punch_env * 0.65
            sig = np.tanh((sub + punch) * 1.45) * gain
            left, right = sig, sig * 0.98

        elif sfx_type == "whoosh":
            noise = rng.normal(0.0, 1.0, n).astype(np.float32)
            # Envelope rises cleanly to peak at 45% then tails off
            peak_pos = 0.42 * dur
            env = np.exp(-((t - peak_pos) ** 2) / (2.0 * (0.20 * dur) ** 2))
            b, a = butter(3, [180.0 / (sr * 0.5), 2400.0 / (sr * 0.5)], btype="band")
            filtered = lfilter(b, a, noise) * env
            pan = np.linspace(0.25, 0.95, n, dtype=np.float32)
            left = filtered * (1.15 - 0.5 * pan) * gain * 1.4
            right = filtered * (0.55 + 0.6 * pan) * gain * 1.4

        elif sfx_type == "riser":
            # Upward harmonic sweep + filtered noise crescendo
            prog = t / dur
            f1 = 90.0 + 720.0 * (prog ** 2.2)
            p1 = 2.0 * np.pi * np.cumsum(f1) / sr
            tone = (np.sin(p1) * 0.5 + np.sin(p1 * 1.5) * 0.25) * (prog ** 1.6)
            noise = rng.normal(0.0, 1.0, n).astype(np.float32)
            b, a = butter(2, 3200.0 / (sr * 0.5), btype="low")
            air = lfilter(b, a, noise) * (prog ** 2.4) * 0.35
            fade_tail = np.where(t > dur - 0.04, np.maximum(0.0, (dur - t) / 0.04), 1.0)
            sig = (tone + air) * fade_tail * gain
            left, right = sig, sig

        elif sfx_type == "hitmarker":
            # Crisp dual-burst high-frequency gaming tick
            env = np.exp(-t * 58.0) + 0.55 * np.exp(-np.maximum(0.0, t - 0.025) * 70.0) * (t >= 0.025)
            tone = (np.sin(2 * np.pi * 2400 * t) + 0.7 * np.sin(2 * np.pi * 4100 * t)) * env
            click = rng.normal(0.0, 0.4, n).astype(np.float32) * np.exp(-t * 95.0)
            sig = (tone * 0.6 + click) * gain
            left, right = sig, sig

        elif sfx_type == "glitch_zap":
            # Stuttered FM square + bitcrushed burst
            carrier = np.sin(2 * np.pi * (320.0 + 900.0 * np.sin(2 * np.pi * 42.0 * t)) * t)
            gate = ((np.sin(2 * np.pi * 28.0 * t) > -0.15).astype(np.float32))
            crushed = np.round(carrier * 5.0) / 5.0
            env = np.exp(-t * 6.0)
            sig = crushed * gate * env * gain * 0.85
            left = sig
            right = np.roll(sig, int(0.008 * sr)) * 0.9

        elif sfx_type == "pop":
            freq = 280.0 + 520.0 * np.exp(-t * 36.0)
            phase = 2.0 * np.pi * np.cumsum(freq) / sr
            env = np.sin(np.minimum(1.0, t / 0.012) * np.pi * 0.5) * np.exp(-t * 32.0)
            sig = np.sin(phase) * env * gain
            left, right = sig, sig

        else:  # victory_chime
            notes = [523.25, 659.25, 783.99, 1046.50]  # C5 E5 G5 C6
            sig = np.zeros(n, dtype=np.float32)
            for idx, freq in enumerate(notes):
                onset = idx * 0.09
                lt = np.maximum(0.0, t - onset)
                active = (t >= onset).astype(np.float32)
                env = active * np.exp(-lt * 2.8) * np.minimum(1.0, lt / 0.015)
                sig += (np.sin(2 * np.pi * freq * lt) + 0.3 * np.sin(4 * np.pi * freq * lt)) * env * 0.28
            left = sig * gain
            right = np.roll(sig, int(0.006 * sr)) * gain

        return _write_stereo_wav(Path(output_path), left, right, sr=sr)


def detect_audio_beats(
    media_path: str | Path,
    min_beat_interval: float = 0.32,
    sensitivity: float = 0.65,
) -> dict[str, Any]:
    """Detect rhythmic musical beats/onsets via low-frequency energy flux (ideal for beat-synced editing)."""
    sr = 8000
    samples = _read_pcm_mono(media_path, sample_rate=sr)
    if samples.size < sr // 2:
        return {"ok": True, "bpm": 0.0, "beat_count": 0, "beats": []}

    # Emphasize bass + kick transients (< 350 Hz) + broadband attack
    b, a = butter(2, 360.0 / (sr * 0.5), btype="low")
    low_band = lfilter(b, a, samples)
    hop = int(sr * 0.02)  # 20ms frames (50 Hz curve)
    n_frames = max(1, len(low_band) // hop)
    frames = low_band[: n_frames * hop].reshape(n_frames, hop)
    energy = np.sqrt(np.mean(frames ** 2, axis=1))

    # Positive onset flux (only sudden increases)
    flux = np.maximum(0.0, np.diff(energy, prepend=energy[0]))
    if float(np.max(flux)) <= 1e-6:
        return {"ok": True, "bpm": 0.0, "beat_count": 0, "beats": []}

    flux_norm = flux / float(np.max(flux))
    thresh = float(np.mean(flux_norm) + (1.35 - 0.85 * max(0.0, min(1.0, sensitivity))) * np.std(flux_norm))
    min_dist = max(1, int(min_beat_interval / 0.02))
    peaks, _ = find_peaks(flux_norm, height=max(0.12, thresh), distance=min_dist)
    beats = [round(float(p) * 0.02, 3) for p in peaks]

    bpm = 0.0
    if len(beats) >= 3:
        diffs = np.diff(beats)
        valid = diffs[(diffs >= 0.25) & (diffs <= 1.5)]
        if valid.size > 0:
            bpm = round(60.0 / float(np.median(valid)), 1)

    return {"ok": True, "bpm": bpm, "beat_count": len(beats), "beats": beats}
