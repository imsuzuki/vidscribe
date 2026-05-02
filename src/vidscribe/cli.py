"""Command line interface for VidScribe."""

from __future__ import annotations

from pathlib import Path

import typer

from .chunks import build_chunks, write_jsonl
from .errors import VidScribeError
from .ffmpeg import extract_audio_parts, require_ffmpeg, validate_audio_upload_size
from .metadata import build_metadata, output_paths, utc_now, write_json
from .openai_client import combine_transcripts, require_api_key, transcribe_audio

app = typer.Typer(
    add_completion=False,
    help="Transcribe video files into JSON-first LLM-ready artifacts.",
)


@app.command()
def run(
    input_path: Path = typer.Argument(..., help="Input video file."),
    out: Path = typer.Option(..., "--out", help="Output directory."),
    language: str = typer.Option("en", "--language", "-l", help="Transcription language."),
    model: str = typer.Option(
        "gpt-4o-mini-transcribe",
        "--model",
        help="OpenAI transcription model.",
    ),
    keep_audio: bool = typer.Option(
        False,
        "--keep-audio",
        help="Preserve the extracted MP3 audio file.",
    ),
) -> None:
    """Transcribe a video file."""
    try:
        _run_pipeline(
            input_path=input_path,
            out=out,
            language=language,
            model=model,
            keep_audio=keep_audio,
        )
    except VidScribeError as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1) from exc


def _run_pipeline(
    *,
    input_path: Path,
    out: Path,
    language: str,
    model: str,
    keep_audio: bool,
) -> None:
    if not input_path.exists():
        raise VidScribeError(f"Input file does not exist: {input_path}")
    if not input_path.is_file():
        raise VidScribeError(f"Input path is not a file: {input_path}")

    require_api_key()
    ffmpeg_path = require_ffmpeg()

    out.mkdir(parents=True, exist_ok=True)
    paths = output_paths(input_path, out)
    processing_started_at = utc_now()
    audio_paths: list[Path] = []

    try:
        audio_paths = extract_audio_parts(
            input_path,
            out,
            stem=input_path.stem,
            ffmpeg_path=ffmpeg_path,
        )
        part_transcripts = []
        for index, audio_path in enumerate(audio_paths):
            validate_audio_upload_size(audio_path)
            part = transcribe_audio(
                audio_path,
                source=input_path,
                language=language,
                model=model,
            )
            part["audio_path"] = str(audio_path)
            part["part_index"] = index
            part_transcripts.append(part)
        transcript = combine_transcripts(
            part_transcripts,
            source=input_path,
            language=language,
            model=model,
        )
        chunks = build_chunks(transcript)
        warnings = list(transcript.get("warnings", []))
        processing_finished_at = utc_now()
        metadata = build_metadata(
            input_path=input_path,
            output_dir=out,
            paths=paths,
            language=language,
            transcription_model=model,
            audio_kept=keep_audio,
            audio_paths=audio_paths,
            processing_started_at=processing_started_at,
            processing_finished_at=processing_finished_at,
            warnings=warnings,
        )

        write_json(transcript, paths["transcript"])
        write_jsonl(chunks, paths["chunks"])
        write_json(metadata, paths["metadata"])
    finally:
        if not keep_audio:
            for audio_path in audio_paths:
                if audio_path.exists():
                    audio_path.unlink()

    typer.echo(f"Wrote transcript: {paths['transcript']}")
    typer.echo(f"Wrote chunks: {paths['chunks']}")
    typer.echo(f"Wrote metadata: {paths['metadata']}")
    if keep_audio:
        typer.echo(f"Kept audio parts: {len(audio_paths)}")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
