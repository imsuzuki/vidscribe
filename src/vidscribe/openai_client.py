"""OpenAI transcription integration."""

from __future__ import annotations

import os
import string
from pathlib import Path
from typing import Any

from openai import OpenAI

from .errors import MissingAPIKeyError, OpenAITranscriptionError
from .metadata import utc_now


TIMESTAMP_WARNING = (
    "Timestamp segments are unavailable from this transcription response; "
    "segments is empty and chunks use null start/end values."
)
OUTPUT_TOKEN_LIMIT_WARNING = (
    "A transcription part may be truncated because output_tokens reached 2048. "
    "Reduce audio segment duration and re-run if transcript completeness is critical."
)


def require_api_key() -> str:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise MissingAPIKeyError(
            "OPENAI_API_KEY is not set. Export OPENAI_API_KEY and try again."
        )
    return api_key


def transcribe_audio(
    audio_path: Path,
    *,
    source: Path,
    language: str,
    model: str,
) -> dict[str, Any]:
    require_api_key()
    client = OpenAI()
    try:
        with audio_path.open("rb") as audio_file:
            response = client.audio.transcriptions.create(
                model=model,
                file=audio_file,
                language=language,
                response_format="json",
            )
    except Exception as exc:  # OpenAI SDK exceptions vary by version.
        raise OpenAITranscriptionError(f"OpenAI transcription failed: {exc}") from exc

    raw = _response_to_dict(response)
    text = str(raw.get("text", ""))
    segments = raw.get("segments") if isinstance(raw.get("segments"), list) else []
    warnings: list[str] = []
    if not segments:
        warnings.append(TIMESTAMP_WARNING)
    if _output_tokens(raw) >= 2048:
        warnings.append(OUTPUT_TOKEN_LIMIT_WARNING)

    return {
        "source": str(source),
        "language": language,
        "model": model,
        "text": text,
        "created_at": utc_now(),
        "segments": segments,
        "warnings": warnings,
        "raw_response": raw,
    }


def combine_transcripts(
    part_transcripts: list[dict[str, Any]],
    *,
    source: Path,
    language: str,
    model: str,
) -> dict[str, Any]:
    text_parts = [str(part.get("text", "")).strip() for part in part_transcripts]
    text = join_transcript_parts(text_parts)
    warnings = _unique_warnings(part_transcripts)
    if part_transcripts:
        warnings.append(
            "Audio was transcribed in parts; transcript text is joined in source order."
        )
    if not any(part.get("segments") for part in part_transcripts):
        warnings.append(TIMESTAMP_WARNING)

    return {
        "source": str(source),
        "language": language,
        "model": model,
        "text": text,
        "created_at": utc_now(),
        "segments": [],
        "warnings": _dedupe(warnings),
        "parts": [
            {
                "index": index,
                "audio_path": str(part.get("audio_path", "")),
                "text": part.get("text", ""),
                "raw_response": part.get("raw_response", {}),
            }
            for index, part in enumerate(part_transcripts)
        ],
    }


def join_transcript_parts(text_parts: list[str]) -> str:
    joined_parts: list[str] = []
    for text in text_parts:
        cleaned_text = text.strip()
        if not cleaned_text:
            continue
        if joined_parts:
            cleaned_text = _drop_overlapping_prefix(joined_parts[-1], cleaned_text)
        if cleaned_text:
            joined_parts.append(cleaned_text)
    return "\n\n".join(joined_parts)


def _response_to_dict(response: Any) -> dict[str, Any]:
    if isinstance(response, dict):
        return response
    if hasattr(response, "model_dump"):
        return response.model_dump()
    if hasattr(response, "to_dict"):
        return response.to_dict()
    text = getattr(response, "text", "")
    return {"text": text}


def _output_tokens(raw: dict[str, Any]) -> int:
    usage = raw.get("usage")
    if not isinstance(usage, dict):
        return 0
    output_tokens = usage.get("output_tokens")
    if not isinstance(output_tokens, int):
        return 0
    return output_tokens


def _drop_overlapping_prefix(previous: str, current: str, *, max_words: int = 40) -> str:
    previous_words = previous.split()
    current_words = current.split()
    max_overlap = min(max_words, len(previous_words), len(current_words))

    for word_count in range(max_overlap, 0, -1):
        previous_tail = [_normalize_word(word) for word in previous_words[-word_count:]]
        current_head = [_normalize_word(word) for word in current_words[:word_count]]
        if previous_tail == current_head:
            return " ".join(current_words[word_count:]).strip()

    return current


def _normalize_word(word: str) -> str:
    return word.strip(string.punctuation).casefold()


def _unique_warnings(part_transcripts: list[dict[str, Any]]) -> list[str]:
    warnings: list[str] = []
    for part in part_transcripts:
        warnings.extend(str(warning) for warning in part.get("warnings", []))
    return _dedupe(warnings)


def _dedupe(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value and value not in seen:
            seen.add(value)
            result.append(value)
    return result
