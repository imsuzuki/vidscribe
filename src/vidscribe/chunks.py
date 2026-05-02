"""Transcript chunking helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


DEFAULT_CHUNK_SIZE = 1500


def build_chunks(
    transcript: dict[str, Any],
    *,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
) -> list[dict[str, Any]]:
    segments = transcript.get("segments") or []
    source = str(transcript.get("source", ""))
    model = str(transcript.get("model", ""))

    if segments:
        return [_chunk_from_segment(segment, index, source, model) for index, segment in enumerate(segments)]

    text = str(transcript.get("text", ""))
    text_chunks = split_text(text, chunk_size=chunk_size)
    return [
        {
            "id": f"{Path(source).stem}-{index:04d}",
            "source": source,
            "text": chunk,
            "start": None,
            "end": None,
            "index": index,
            "model": model,
        }
        for index, chunk in enumerate(text_chunks)
    ]


def split_text(text: str, *, chunk_size: int = DEFAULT_CHUNK_SIZE) -> list[str]:
    normalized = " ".join(text.split())
    if not normalized:
        return []

    chunks: list[str] = []
    start = 0
    length = len(normalized)

    while start < length:
        end = min(start + chunk_size, length)
        if end < length:
            split_at = normalized.rfind(" ", start, end + 1)
            if split_at > start:
                end = split_at
        chunk = normalized[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end
        while start < length and normalized[start].isspace():
            start += 1

    return chunks


def write_jsonl(records: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record, ensure_ascii=False, sort_keys=True))
            file.write("\n")


def _chunk_from_segment(
    segment: dict[str, Any],
    index: int,
    source: str,
    model: str,
) -> dict[str, Any]:
    text = str(segment.get("text", "")).strip()
    return {
        "id": f"{Path(source).stem}-{index:04d}",
        "source": source,
        "text": text,
        "start": segment.get("start"),
        "end": segment.get("end"),
        "index": index,
        "model": model,
    }

