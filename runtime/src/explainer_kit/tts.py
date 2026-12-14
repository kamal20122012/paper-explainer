"""Text-to-speech with caching and backend fallback.

Backends, first available wins (override with PAPER_EXPLAINER_TTS):
  kokoro  local neural TTS (kokoro-onnx); models in ~/.cache/paper-explainer/kokoro
  say     macOS built-in voice, zero setup, lower quality
  silent  no audio, duration estimated from word count (for layout drafts)
"""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import wave
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

ROOT = Path.home() / ".cache" / "paper-explainer"
CACHE = ROOT / "tts"
KOKORO_DIR = ROOT / "kokoro"

DEFAULT_VOICE = os.environ.get("PAPER_EXPLAINER_VOICE", "am_michael")
DEFAULT_SPEED = float(os.environ.get("PAPER_EXPLAINER_SPEED", "1.0"))
WORDS_PER_SEC = 2.6  # used by the silent backend


@dataclass
class Clip:
    path: Path | None
    duration: float


def _wav_duration(path: Path) -> float:
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


@lru_cache(maxsize=1)
def _kokoro():
    from kokoro_onnx import Kokoro

    return Kokoro(str(KOKORO_DIR / "kokoro-v1.0.onnx"), str(KOKORO_DIR / "voices-v1.0.bin"))


def _kokoro_available() -> bool:
    try:
        import kokoro_onnx  # noqa: F401
    except ImportError:
        return False
    return (KOKORO_DIR / "kokoro-v1.0.onnx").exists() and (KOKORO_DIR / "voices-v1.0.bin").exists()


def backend() -> str:
    forced = os.environ.get("PAPER_EXPLAINER_TTS")
    if forced:
        return forced
    if _kokoro_available():
        return "kokoro"
    if shutil.which("say") and shutil.which("ffmpeg"):
        return "say"
    return "silent"


def synth(text: str, voice: str = DEFAULT_VOICE, speed: float = DEFAULT_SPEED) -> Clip:
    be = backend()
    if be == "silent":
        return Clip(None, max(1.0, len(text.split()) / WORDS_PER_SEC))

    key = hashlib.sha1(f"{be}|{voice}|{speed}|{text}".encode()).hexdigest()[:20]
    out = CACHE / f"{key}.wav"
    if not out.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        tmp = out.with_name(f"{key}.{os.getpid()}.tmp.wav")
        if be == "kokoro":
            import soundfile as sf

            samples, sr = _kokoro().create(text, voice=voice, speed=speed, lang="en-us")
            sf.write(tmp, samples, sr, subtype="PCM_16")
        elif be == "say":
            aiff = out.with_name(f"{key}.{os.getpid()}.aiff")
            subprocess.run(["say", "-o", str(aiff), text], check=True)
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", str(aiff), str(tmp)], check=True
            )
            aiff.unlink(missing_ok=True)
        else:
            raise ValueError(f"unknown TTS backend {be!r}")
        os.replace(tmp, out)
    return Clip(out, _wav_duration(out))
