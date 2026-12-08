"""Generate 100% royalty-free local test media (speech, gameplay scenes, silences, music, graphics)."""

from __future__ import annotations

import math
import subprocess
import sys
import wave
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

from ai_video_studio.config import TEST_ASSETS_DIR, find_ffmpeg


def _synthesize_speech_wav(text: str, out_wav: Path) -> bool:
    """Use built-in Windows .NET System.Speech offline TTS to generate real human-like speech audio."""
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    safe_text = text.replace("'", "''")
    ps_script = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$s.Rate = 1; "
        f"$s.SetOutputToWaveFile('{str(out_wav)}'); "
        f"$s.Speak('{safe_text}'); "
        "$s.Dispose();"
    )
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    return proc.returncode == 0 and out_wav.exists() and out_wav.stat().st_size > 1000


def _write_wav_stereo(path: Path, samples: np.ndarray, sr: int = 48000) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(samples, -0.98, 0.98)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def _load_wav_mono_float(path: Path, target_sr: int = 48000) -> np.ndarray:
    ffmpeg = find_ffmpeg()
    proc = subprocess.run(
        [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(path),
            "-ac",
            "1",
            "-ar",
            str(target_sr),
            "-f",
            "s16le",
            "-",
        ],
        capture_output=True,
        check=True,
    )
    return np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0


def generate_bgm_music(out_path: Path, duration: float = 16.0, sr: int = 48000) -> Path:
    """Generate a pleasant, copyright-free synth chord loop with soft beat pulse."""
    t = np.linspace(0.0, duration, int(sr * duration), endpoint=False, dtype=np.float32)
    chords = [
        (220.0, 261.63, 329.63),  # Am
        (174.61, 220.0, 261.63),  # F
        (261.63, 329.63, 392.0),  # C
        (196.0, 246.94, 293.66),  # G
    ]
    signal = np.zeros_like(t)
    seg = duration / len(chords)
    for idx, freqs in enumerate(chords):
        mask = (t >= idx * seg) & (t < (idx + 1) * seg)
        lt = t[mask]
        chord_wave = sum(np.sin(2 * np.pi * f * lt) for f in freqs) / len(freqs)
        # Gentle 120 BPM pulse
        beat = 0.55 + 0.45 * np.exp(-6.0 * ((lt * 2.0) % 1.0))
        signal[mask] = chord_wave * beat * 0.32

    stereo = np.stack([signal, signal * 0.96], axis=1)
    _write_wav_stereo(out_path, stereo, sr=sr)
    return out_path


def generate_logo_png(out_path: Path) -> Path:
    img = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rounded_rectangle((32, 32, 480, 480), radius=90, fill=(79, 70, 229, 235), outline=(165, 180, 252, 255), width=10)
    draw.polygon([(195, 150), (195, 362), (375, 256)], fill=(255, 255, 255, 255))
    img.save(out_path, format="PNG")
    return out_path


def generate_gameplay_video(out_path: Path, duration: float = 12.0, fps: int = 30) -> Path:
    """Create a 1280x720 multi-scene gameplay + speech + deliberate silence video."""
    ffmpeg = find_ffmpeg()
    w, h = 1280, 720
    n_frames = int(duration * fps)
    raw_vid = out_path.with_suffix(".raw.mp4")

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(raw_vid), fourcc, float(fps), (w, h))

    for f in range(n_frames):
        t = f / fps
        frame = np.zeros((h, w, 3), dtype=np.uint8)

        if t < 3.6:
            # Scene 1: Dark blue lobby with slowly pulsing grid
            frame[:, :] = (42, 24, 18)
            for gx in range(0, w, 80):
                cv2.line(frame, (gx, 0), (gx, h), (70, 45, 35), 1)
            for gy in range(0, h, 80):
                cv2.line(frame, (0, gy), (w, gy), (70, 45, 35), 1)
            cv2.putText(frame, "SCENE 1: MISSION BRIEFING", (80, 120), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (240, 220, 180), 3)
            # Moving actor on left-center
            cx = int(340 + 70 * math.sin(t * 1.5))
            cv2.circle(frame, (cx, 400), 75, (235, 160, 60), -1)
            cv2.circle(frame, (cx, 400), 75, (255, 255, 255), 3)
        elif t < 8.4:
            # Scene 2: High-motion crimson boss arena (highlight peak!)
            pulse = int(30 + 25 * abs(math.sin(t * 7.0)))
            frame[:, :] = (28, 18, 85 + pulse)
            # Fast-moving boss & projectiles across right/center
            boss_x = int(680 + 280 * math.sin((t - 3.6) * 3.2))
            boss_y = int(360 + 140 * math.cos((t - 3.6) * 4.5))
            cv2.circle(frame, (boss_x, boss_y), 95, (40, 210, 255), -1)
            cv2.circle(frame, (boss_x, boss_y), 52, (255, 255, 255), -1)
            for k in range(10):
                px = int((boss_x + math.cos(t * 8 + k) * (130 + 40 * math.sin(t * 6))) % w)
                py = int((boss_y + math.sin(t * 8 + k) * 140) % h)
                cv2.circle(frame, (px, py), 16, (90, 255, 180), -1)
            cv2.putText(frame, "SCENE 2: EPIC BOSS CLUTCH!", (70, 110), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (80, 240, 255), 4)
            # Simulated HP bar
            hp_w = max(40, int(480 * (1.0 - (t - 3.6) / 4.8)))
            cv2.rectangle(frame, (70, 620), (550, 655), (40, 40, 40), -1)
            cv2.rectangle(frame, (70, 620), (70 + hp_w, 655), (60, 80, 250), -1)
        else:
            # Scene 3: Emerald victory summary
            frame[:, :] = (32, 75, 26)
            cx = int(640 + 90 * math.sin(t * 2.0))
            cv2.rectangle(frame, (cx - 180, 280), (cx + 180, 460), (220, 245, 220), 4)
            cv2.putText(frame, "SCENE 3: VICTORY!", (380, 385), cv2.FONT_HERSHEY_SIMPLEX, 1.9, (255, 255, 255), 4)

        # Simulated top-right facecam box (for gameplay_split testing!)
        cv2.rectangle(frame, (890, 24), (1256, 255), (30, 35, 50), -1)
        cv2.rectangle(frame, (890, 24), (1256, 255), (99, 102, 241), 4)
        cv2.circle(frame, (1073, 130), 54, (175, 200, 235), -1)
        cv2.putText(frame, "CAM", (906, 56), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (250, 204, 21), 2)

        writer.write(frame)
    writer.release()

    # Build audio: Speech part 1 (0.3s..3.2s) + SILENCE (3.2s..5.0s = 1.8s dead air) + Loud Speech part 2 (5.0s..8.2s) + Speech part 3 (8.6s..11.4s)
    sr = 48000
    full_audio = np.zeros(int(duration * sr), dtype=np.float32)

    seg1_wav = out_path.parent / "_tts1.wav"
    seg2_wav = out_path.parent / "_tts2.wav"
    seg3_wav = out_path.parent / "_tts3.wav"

    ok1 = _synthesize_speech_wav("Welcome to AI Video Studio! Let us test automatic editing.", seg1_wav)
    ok2 = _synthesize_speech_wav("Watch this epic boss clutch moment right now! Incredible victory!", seg2_wav)
    ok3 = _synthesize_speech_wav("Subscribe for more tutorials and automated shorts.", seg3_wav)

    def _place(wav_file: Path, start_s: float, max_len: float, gain: float = 1.0) -> None:
        if wav_file.exists():
            arr = _load_wav_mono_float(wav_file, target_sr=sr) * gain
            s_idx = int(start_s * sr)
            e_idx = min(len(full_audio), s_idx + min(len(arr), int(max_len * sr)))
            full_audio[s_idx:e_idx] += arr[: e_idx - s_idx]
            try:
                wav_file.unlink()
            except OSError:
                pass

    if ok1 and ok2 and ok3:
        _place(seg1_wav, 0.25, 2.9, gain=0.85)
        # Deliberate clean silence from ~3.2s to 5.1s (1.9s) for silence-removal testing!
        _place(seg2_wav, 5.1, 3.2, gain=1.25)
        _place(seg3_wav, 8.6, 3.1, gain=0.9)
    else:
        # Fallback synthetic tone bursts if TTS unavailable
        t = np.linspace(0, duration, len(full_audio), endpoint=False, dtype=np.float32)
        full_audio[(t >= 0.3) & (t <= 3.0)] = 0.25 * np.sin(2 * np.pi * 440 * t[(t >= 0.3) & (t <= 3.0)])
        full_audio[(t >= 5.2) & (t <= 8.2)] = 0.70 * np.sin(2 * np.pi * 660 * t[(t >= 5.2) & (t <= 8.2)])
        full_audio[(t >= 8.7) & (t <= 11.5)] = 0.30 * np.sin(2 * np.pi * 520 * t[(t >= 8.7) & (t <= 11.5)])

    # Add tiny low-level white noise only during speech sections so silence stays cleanly detectable while denoise has signal
    rng = np.random.default_rng(42)
    active_mask = np.abs(full_audio) > 0.005
    full_audio[active_mask] += rng.normal(0.0, 0.006, int(np.sum(active_mask))).astype(np.float32)

    audio_wav = out_path.with_suffix(".audio.wav")
    _write_wav_stereo(audio_wav, np.stack([full_audio, full_audio], axis=1), sr=sr)

    # Mux cleanly to standard H.264 + AAC MP4
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(raw_vid),
            "-i",
            str(audio_wav),
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            str(out_path),
        ],
        check=True,
    )
    raw_vid.unlink(missing_ok=True)
    audio_wav.unlink(missing_ok=True)
    return out_path


def generate_broll_video(out_path: Path, duration: float = 4.0, fps: int = 30) -> Path:
    """Create a 1280x720 animated geometric B-roll video with gentle ambient audio."""
    ffmpeg = find_ffmpeg()
    w, h = 1280, 720
    raw_vid = out_path.with_suffix(".raw.mp4")
    writer = cv2.VideoWriter(str(raw_vid), cv2.VideoWriter_fourcc(*"mp4v"), float(fps), (w, h))
    for f in range(int(duration * fps)):
        t = f / fps
        frame = np.zeros((h, w, 3), dtype=np.uint8)
        frame[:, :] = (55, 45, 22)
        for i in range(6):
            x = int((i * 240 + t * 140) % (w + 120)) - 60
            cv2.rectangle(frame, (x, 180), (x + 110, 560), (200, 140 + i * 15, 70), -1)
        cv2.putText(frame, "B-ROLL FOOTAGE", (420, 110), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 240, 200), 3)
        writer.write(frame)
    writer.release()

    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(raw_vid),
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency=280:duration={duration}",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-af",
            "volume=0.15",
            "-shortest",
            str(out_path),
        ],
        check=True,
    )
    raw_vid.unlink(missing_ok=True)
    return out_path


def generate_all(output_dir: Path | None = None) -> dict[str, str]:
    target_dir = output_dir or TEST_ASSETS_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    gameplay = generate_gameplay_video(target_dir / "gameplay_demo.mp4")
    broll = generate_broll_video(target_dir / "broll_city.mp4")
    music = generate_bgm_music(target_dir / "bgm_synth.wav")
    logo = generate_logo_png(target_dir / "logo_badge.png")
    return {
        "gameplay": str(gameplay),
        "broll": str(broll),
        "music": str(music),
        "logo": str(logo),
    }


if __name__ == "__main__":
    out = generate_all()
    print("Generated test assets:", out)
    sys.exit(0)
