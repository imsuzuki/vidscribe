"""ffmpeg integration."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from .errors import FFmpegError, MissingFFmpegError


def require_ffmpeg() -> str:
    ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path is None:
        raise MissingFFmpegError(
            "ffmpeg is not installed or is not on PATH. Install ffmpeg and try again."
        )
    return ffmpeg_path


def extract_audio(input_path: Path, audio_path: Path, ffmpeg_path: str | None = None) -> None:
    executable = ffmpeg_path or require_ffmpeg()
    audio_path.parent.mkdir(parents=True, exist_ok=True)
    command = [
        executable,
        "-y",
        "-i",
        str(input_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-acodec",
        "pcm_s16le",
        str(audio_path),
    ]
    try:
        result = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError as exc:
        raise FFmpegError(f"Failed to run ffmpeg: {exc}") from exc

    if result.returncode != 0:
        details = result.stderr.strip() or result.stdout.strip() or "unknown ffmpeg error"
        raise FFmpegError(
            "ffmpeg failed to extract audio. The input may be unsupported or corrupted. "
            f"Details: {details}"
        )

