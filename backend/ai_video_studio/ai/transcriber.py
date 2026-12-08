"""Local speech-to-text transcription via faster-whisper with Blackwell GPU safety & CPU fallback."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

from ..audio.processor import _read_pcm_mono
from ..config import MODELS_DIR, get_hardware_capabilities
from ..core.models import SubtitleCue, SubtitleWord


_CUDA_RUNTIME_BROKEN = False


class LocalTranscriber:
    """Lazy-loading local Whisper transcriber producing word-level synchronized SubtitleCues."""

    def __init__(self, default_model: str = "tiny") -> None:
        self.default_model = default_model
        self._models: dict[str, Any] = {}
        self.cache_dir = MODELS_DIR / "whisper"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.last_device_used: str = "uninitialized"

    def _get_model(self, model_size: str, device: str = "auto") -> Any:
        global _CUDA_RUNTIME_BROKEN
        if device == "auto" and _CUDA_RUNTIME_BROKEN:
            device = "cpu"
        key = f"{model_size}:{device}"
        if key in self._models:
            return self._models[key]

        from faster_whisper import WhisperModel

        caps = get_hardware_capabilities()
        attempts: list[tuple[str, str]] = []
        if not _CUDA_RUNTIME_BROKEN and (device == "cuda" or (device == "auto" and caps.cuda_whisper_available)):
            # Blackwell RTX 50-series requires float16 (not int8) on CUDA
            attempts.append(("cuda", "float16"))
        attempts.append(("cpu", "int8"))
        attempts.append(("cpu", "float32"))

        last_err: Exception | None = None
        for dev, ctype in attempts:
            try:
                model = WhisperModel(
                    model_size,
                    device=dev,
                    compute_type=ctype,
                    download_root=str(self.cache_dir),
                )
                self._models[key] = model
                self.last_device_used = f"{dev}:{ctype}"
                return model
            except Exception as exc:
                if dev == "cuda":
                    _CUDA_RUNTIME_BROKEN = True
                last_err = exc
                continue
        raise RuntimeError(f"Unable to initialize faster-whisper model '{model_size}': {last_err}")

    def transcribe_file(
        self,
        media_path: str | Path,
        language: str | None = None,
        model_size: str | None = None,
        device: str = "auto",
        max_words_per_cue: int = 8,
        timeline_offset: float = 0.0,
    ) -> dict[str, Any]:
        """Transcribe media locally and return word-synchronized SubtitleCues + metadata."""
        target = Path(media_path)
        if not target.exists():
            raise FileNotFoundError(f"Media file not found: {target}")

        chosen_model = model_size or self.default_model
        # Decode 16kHz mono float32 directly via FFmpeg (avoids PyAV 19 metadata_errors incompatibility)
        audio_np = _read_pcm_mono(target, sample_rate=16000)
        if audio_np.size == 0:
            return {
                "ok": True,
                "language": language or "unknown",
                "language_probability": 0.0,
                "device": self.last_device_used,
                "model": chosen_model,
                "cue_count": 0,
                "full_text": "",
                "cues": [],
            }

        model = self._get_model(chosen_model, device=device)
        try:
            segments_gen, info = model.transcribe(
                audio_np,
                language=language,
                word_timestamps=True,
                vad_filter=True,
                beam_size=3,
            )
            segments = list(segments_gen)
        except Exception:
            # If CUDA runtime fails mid-inference (e.g. missing cuDNN DLL), permanently blacklist CUDA for this process & retry CPU
            if self.last_device_used.startswith("cuda"):
                global _CUDA_RUNTIME_BROKEN
                _CUDA_RUNTIME_BROKEN = True
                self._models.pop(f"{chosen_model}:{device}", None)
                model = self._get_model(chosen_model, device="cpu")
                segments_gen, info = model.transcribe(
                    audio_np,
                    language=language,
                    word_timestamps=True,
                    vad_filter=True,
                    beam_size=3,
                )
                segments = list(segments_gen)
            else:
                raise

        cues: list[SubtitleCue] = []
        full_text_parts: list[str] = []

        for seg in segments:
            seg_text = (seg.text or "").strip()
            if not seg_text:
                continue
            full_text_parts.append(seg_text)
            raw_words = getattr(seg, "words", None) or []

            if raw_words and len(raw_words) > max_words_per_cue:
                for i in range(0, len(raw_words), max_words_per_cue):
                    chunk = raw_words[i : i + max_words_per_cue]
                    w_objs = [
                        SubtitleWord(
                            word=(w.word or "").strip(),
                            start=round(max(0.0, float(w.start) + timeline_offset), 3),
                            end=round(max(0.05, float(w.end) + timeline_offset), 3),
                            probability=round(float(getattr(w, "probability", 1.0)), 3),
                        )
                        for w in chunk
                        if (w.word or "").strip()
                    ]
                    if not w_objs:
                        continue
                    cues.append(
                        SubtitleCue(
                            start=w_objs[0].start,
                            end=max(w_objs[0].start + 0.15, w_objs[-1].end),
                            text=" ".join(w.word for w in w_objs),
                            words=w_objs,
                        )
                    )
            else:
                w_objs = [
                    SubtitleWord(
                        word=(w.word or "").strip(),
                        start=round(max(0.0, float(w.start) + timeline_offset), 3),
                        end=round(max(0.05, float(w.end) + timeline_offset), 3),
                        probability=round(float(getattr(w, "probability", 1.0)), 3),
                    )
                    for w in raw_words
                    if (w.word or "").strip()
                ]
                s_time = round(max(0.0, float(seg.start) + timeline_offset), 3)
                e_time = round(max(s_time + 0.15, float(seg.end) + timeline_offset), 3)
                cues.append(
                    SubtitleCue(
                        start=s_time,
                        end=e_time,
                        text=seg_text,
                        words=w_objs,
                    )
                )

        return {
            "ok": True,
            "language": getattr(info, "language", language or "unknown"),
            "language_probability": round(float(getattr(info, "language_probability", 0.0)), 3),
            "device": self.last_device_used,
            "model": chosen_model,
            "cue_count": len(cues),
            "full_text": " ".join(full_text_parts),
            "cues": cues,
        }
