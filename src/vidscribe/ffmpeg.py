"""ffmpeg integration."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from .errors import AudioTooLargeError, FFmpegError, MissingFFmpegError


MAX_AUDIO_UPLOAD_BYTES = 25 * 1024 * 1024
DEFAULT_SEGMENT_SECONDS = 10 * 60
DEFAULT_OVERLAP_SECONDS = 5


def require_ffmpeg() -> str:
    ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path is None:
        raise MissingFFmpegError(
            "ffmpeg is not installed or is not on PATH. Install ffmpeg and try again."
        )
    return ffmpeg_path


def require_ffprobe() -> str:
    ffprobe_path = shutil.which("ffprobe")
    if ffprobe_path is None:
        raise MissingFFmpegError(
            "ffprobe is not installed or is not on PATH. Install ffmpeg, which usually "
            "includes ffprobe, and try again."
        )
    return ffprobe_path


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
    ffprobe_path: str | None = None,
    segment_seconds: int = DEFAULT_SEGMENT_SECONDS,
    overlap_seconds: int = DEFAULT_OVERLAP_SECONDS,
) -> list[Path]:
    executable = ffmpeg_path or require_ffmpeg()
    duration_seconds = probe_duration_seconds(input_path, ffprobe_path=ffprobe_path)
    output_dir.mkdir(parents=True, exist_ok=True)

    audio_parts: list[Path] = []
    part_index = 0
    start_seconds = 0.0

    try:
        while start_seconds < duration_seconds:
            if audio_parts and duration_seconds - start_seconds <= overlap_seconds:
                break
            audio_path = output_dir / f"{stem}.audio.part{part_index:03d}.mp3"
            part_duration = min(
                segment_seconds + overlap_seconds,
                duration_seconds - start_seconds,
            )
            _extract_audio_part(
                executable,
                input_path,
                audio_path,
                start_seconds=start_seconds,
                duration_seconds=part_duration,
            )
            audio_parts.append(audio_path)
            part_index += 1
            start_seconds += segment_seconds
    except Exception:
        for audio_path in audio_parts:
            if audio_path.exists():
                audio_path.unlink()
        raise

    if not audio_parts:
        raise FFmpegError("ffmpeg did not produce any audio parts.")
    return audio_parts


def probe_duration_seconds(input_path: Path, ffprobe_path: str | None = None) -> float:
    executable = ffprobe_path or require_ffprobe()
    command = [
        executable,
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(input_path),
    ]
    try:
        result = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError as exc:
        raise FFmpegError(f"Failed to run ffprobe: {exc}") from exc

    if result.returncode != 0:
        details = result.stderr.strip() or result.stdout.strip() or "unknown ffmpeg error"
        raise FFmpegError(
            "ffprobe failed to inspect the input duration. The input may be unsupported "
            "or corrupted. "
            f"Details: {details}"
        )

    try:
        duration_seconds = float(result.stdout.strip())
    except ValueError as exc:
        raise FFmpegError(f"ffprobe returned an invalid duration: {result.stdout.strip()}") from exc

    if duration_seconds <= 0:
        raise FFmpegError("ffprobe returned a non-positive input duration.")
    return duration_seconds


def _extract_audio_part(
    executable: str,
    input_path: Path,
    audio_path: Path,
    *,
    start_seconds: float,
    duration_seconds: float,
) -> None:
    command = [
        executable,
        "-y",
        "-ss",
        f"{start_seconds:.3f}",
        "-t",
        f"{duration_seconds:.3f}",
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
            "Audio API request limit. Reduce the audio segment duration and try again."
        )
