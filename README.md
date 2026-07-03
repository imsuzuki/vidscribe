# VidScribe

VidScribe is a small Python CLI for turning video files into JSON-first transcript artifacts for downstream LLM workflows.

v1 is focused on structured text output. It extracts speech audio with `ffmpeg`, splits it into small overlapping MP3 parts for transcription, transcribes with OpenAI `gpt-4o-mini-transcribe`, and writes transcript, chunks, and metadata files. It does not generate SRT or VTT subtitles.

## Requirements

- Python 3.11+
- `ffmpeg` and `ffprobe`
- `OPENAI_API_KEY`

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e .
```

## Usage

```bash
vidscribe input.mp4 --out output/
vidscribe input.mp4 --out output/ --language en
vidscribe input.mp4 --out output/ --language en --keep-audio
vidscribe input.mp4 --out output/ --model gpt-4o-mini-transcribe
```

Set your API key in the process environment:

```bash
export OPENAI_API_KEY="your-api-key"
```

VidScribe does not automatically load `.env` files.

## Outputs

For `input.mp4`, VidScribe writes:

```text
output/
  input.transcript.json
  input.chunks.jsonl
  input.metadata.json
```

If `--keep-audio` is passed, it also writes:

```text
output/
  input.audio.part000.mp3
  input.audio.part001.mp3
```

`input.transcript.json` is the main durable artifact. It contains the transcript text, model, language, creation time, segments when available, and warnings when timestamps are unavailable.

`input.chunks.jsonl` is intended for future LLM and RAG workflows. It contains one JSON object per line with deterministic chunk IDs, source, text, index, model, and timestamp fields.

`input.metadata.json` records processing details, output file paths, warnings, and notes.

## v1 Limitations

- Audio is extracted as 16kHz mono 32k MP3 to keep meeting recordings small enough for upload.
- Audio is split into 10-minute parts with 5 seconds of overlap before upload.
- Very long files may still fail if an individual audio part exceeds OpenAI Audio API file size limits.
- Overlap reduces the risk of missing speech at part boundaries. Exact duplicated words at part joins are removed when they match the previous part tail.
- Speaker diarization is out of scope for v1.
- Subtitle export may be added later, but v1 does not generate SRT/VTT.

## Manual End-to-End Checklist

1. Install the package in a local `.venv`.
2. Confirm `ffmpeg -version` works.
3. Export `OPENAI_API_KEY`.
4. Run `vidscribe input.mp4 --out output/`.
5. Confirm `output/input.transcript.json`, `output/input.chunks.jsonl`, and `output/input.metadata.json` exist.
6. Run `vidscribe input.mp4 --out output/ --keep-audio` and confirm `output/input.audio.part000.mp3` and any later parts are preserved.
