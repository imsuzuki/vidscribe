"""ffmpeg integration."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from .errors import AudioTooLargeError, FFmpegError, MissingFFmpegError


MAX_AUDIO_UPLOAD_BYTES = 25 * 1024 * 1024
DEFAULT_SEGMENT_SECONDS = 20 * 60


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
        "-codec:a",
        "libmp3lame",
        "-b:a",
        "32k",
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


def extract_audio_parts(
    input_path: Path,
    output_dir: Path,
    *,
    stem: str,
    ffmpeg_path: str | None = None,
    segment_seconds: int = DEFAULT_SEGMENT_SECONDS,
) -> list[Path]:
    executable = ffmpeg_path or require_ffmpeg()
    output_dir.mkdir(parents=True, exist_ok=True)
    pattern = output_dir / f"{stem}.audio.part%03d.mp3"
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
        "-codec:a",
        "libmp3lame",
        "-b:a",
        "32k",
        "-f",
        "segment",
        "-segment_time",
        str(segment_seconds),
        "-reset_timestamps",
        "1",
        str(pattern),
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

    audio_parts = sorted(output_dir.glob(f"{stem}.audio.part*.mp3"))
    if not audio_parts:
        raise FFmpegError("ffmpeg did not produce any audio parts.")
    return audio_parts


def validate_audio_upload_size(
    audio_path: Path,
    *,
    max_bytes: int = MAX_AUDIO_UPLOAD_BYTES,
) -> None:
    size = audio_path.stat().st_size
    if size > max_bytes:
        actual_mb = size / (1024 * 1024)
        max_mb = max_bytes / (1024 * 1024)
        raise AudioTooLargeError(
            f"Extracted audio is {actual_mb:.1f} MB, which exceeds the {max_mb:.0f} MB "
            "Audio API request limit. This video needs audio splitting, which is out of "
            "scope for VidScribe v1."
        )
