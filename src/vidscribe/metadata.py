"""Output naming and metadata helpers."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def output_paths(input_path: Path, output_dir: Path) -> dict[str, Path]:
    stem = input_path.stem
    return {
        "audio": output_dir / f"{stem}.audio.part000.mp3",
        "transcript": output_dir / f"{stem}.transcript.json",
        "chunks": output_dir / f"{stem}.chunks.jsonl",
        "metadata": output_dir / f"{stem}.metadata.json",
    }


def write_json(data: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def build_metadata(
    *,
    input_path: Path,
    output_dir: Path,
    paths: dict[str, Path],
    language: str,
    transcription_model: str,
    audio_kept: bool,
    audio_paths: list[Path] | None = None,
    processing_started_at: str,
    processing_finished_at: str,
    warnings: list[str],
) -> dict[str, Any]:
    output_files = {
        "transcript": str(paths["transcript"]),
        "chunks": str(paths["chunks"]),
        "metadata": str(paths["metadata"]),
    }
    if audio_kept:
        output_files["audio"] = [str(path) for path in audio_paths or [paths["audio"]]]

    notes = [
        "VidScribe v1 does not generate SRT/VTT subtitle files.",
        "Audio is split into 10-minute MP3 parts with 5 seconds of overlap before transcription.",
        "Speaker diarization is out of scope for v1.",
    ]
    if any("timestamp" in warning.lower() for warning in warnings):
        notes.append("Timestamp references are unavailable for this transcript.")

    return {
        "input_path": str(input_path),
        "input_filename": input_path.name,
        "output_dir": str(output_dir),
        "output_files": output_files,
        "language": language,
        "transcription_model": transcription_model,
        "audio_kept": audio_kept,
        "audio_paths": [str(path) for path in audio_paths or []] if audio_kept else [],
        "created_at": processing_finished_at,
        "processing_started_at": processing_started_at,
        "processing_finished_at": processing_finished_at,
        "warnings": warnings,
        "notes": notes,
    }
