"""Global configuration, binary discovery, and hardware capability probing."""

from __future__ import annotations

import functools
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
PROJECTS_DIR = WORKSPACE_ROOT / "projects"
EXPORTS_DIR = WORKSPACE_ROOT / "exports"
TEST_ASSETS_DIR = WORKSPACE_ROOT / "test_assets"
TOOLS_DIR = WORKSPACE_ROOT / "tools"
MODELS_DIR = TOOLS_DIR / "models"
LOCAL_FFMPEG_BIN = TOOLS_DIR / "ffmpeg" / "bin"
FRONTEND_DIST_DIR = WORKSPACE_ROOT / "frontend" / "dist"
CUSTOM_PROFILES_PATH = PROJECTS_DIR / "_custom_profiles.json"

for _d in (PROJECTS_DIR, EXPORTS_DIR, TEST_ASSETS_DIR, MODELS_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def find_ffmpeg() -> str:
    """Locate project-local portable ffmpeg.exe first, then system PATH."""
    local = LOCAL_FFMPEG_BIN / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    if local.exists():
        return str(local)
    env_bin = os.environ.get("STUDIO_FFMPEG_PATH")
    if env_bin and Path(env_bin).exists():
        return env_bin
    found = shutil.which("ffmpeg")
    if found:
        return found
    raise FileNotFoundError(
        f"FFmpeg binary not found. Expected at {local} or in PATH."
    )


def find_ffprobe() -> str:
    """Locate project-local portable ffprobe.exe first, then system PATH."""
    local = LOCAL_FFMPEG_BIN / ("ffprobe.exe" if os.name == "nt" else "ffprobe")
    if local.exists():
        return str(local)
    env_bin = os.environ.get("STUDIO_FFPROBE_PATH")
    if env_bin and Path(env_bin).exists():
        return env_bin
    found = shutil.which("ffprobe")
    if found:
        return found
    raise FileNotFoundError(
        f"FFprobe binary not found. Expected at {local} or in PATH."
    )


@dataclass(frozen=True)
class HardwareCapabilities:
    ffmpeg_path: str
    ffprobe_path: str
    nvenc_h264: bool
    nvenc_hevc: bool
    cuda_whisper_available: bool
    cpu_count: int


def _test_ffmpeg_encoder(ffmpeg_path: str, encoder: str) -> bool:
    """Actually test encoding 1 synthetic frame to confirm hardware encoder works."""
    try:
        proc = subprocess.run(
            [
                ffmpeg_path,
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=c=black:s=256x256:d=0.1",
                "-frames:v",
                "1",
                "-c:v",
                encoder,
                "-f",
                "null",
                "-",
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        return proc.returncode == 0
    except Exception:
        return False


def _test_cuda_whisper() -> bool:
    """Check whether CTranslate2 detects a usable CUDA runtime."""
    try:
        import ctranslate2

        return ctranslate2.get_cuda_device_count() > 0
    except Exception:
        return False


@functools.lru_cache(maxsize=1)
def get_hardware_capabilities() -> HardwareCapabilities:
    ffmpeg_path = find_ffmpeg()
    ffprobe_path = find_ffprobe()
    return HardwareCapabilities(
        ffmpeg_path=ffmpeg_path,
        ffprobe_path=ffprobe_path,
        nvenc_h264=_test_ffmpeg_encoder(ffmpeg_path, "h264_nvenc"),
        nvenc_hevc=_test_ffmpeg_encoder(ffmpeg_path, "hevc_nvenc"),
        cuda_whisper_available=_test_cuda_whisper(),
        cpu_count=os.cpu_count() or 4,
    )


def find_system_font(bold: bool = True) -> str | None:
    """Return a clean TrueType font path on Windows/Linux/macOS for Pillow overlays."""
    candidates_bold = [
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\calibrib.ttf",
        r"C:\Windows\Fonts\verdanab.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    candidates_regular = [
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibri.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in (candidates_bold if bold else candidates_regular):
        if Path(path).exists():
            return path
    for path in (candidates_regular if bold else candidates_bold):
        if Path(path).exists():
            return path
    return None
