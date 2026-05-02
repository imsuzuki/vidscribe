from pathlib import Path

from vidscribe.metadata import build_metadata, output_paths


def test_output_paths_match_documented_pattern():
    paths = output_paths(Path("input.mp4"), Path("output"))

    assert paths["audio"] == Path("output/input.audio.part000.mp3")
    assert paths["transcript"] == Path("output/input.transcript.json")
    assert paths["chunks"] == Path("output/input.chunks.jsonl")
    assert paths["metadata"] == Path("output/input.metadata.json")


def test_metadata_includes_required_fields_and_timestamp_warning_note():
    paths = output_paths(Path("input.mp4"), Path("output"))
    metadata = build_metadata(
        input_path=Path("input.mp4"),
        output_dir=Path("output"),
        paths=paths,
        language="en",
        transcription_model="gpt-4o-mini-transcribe",
        audio_kept=False,
        audio_paths=[],
        processing_started_at="2026-05-02T00:00:00+00:00",
        processing_finished_at="2026-05-02T00:00:01+00:00",
        warnings=["Timestamp segments are unavailable."],
    )

    assert metadata["input_path"] == "input.mp4"
    assert metadata["input_filename"] == "input.mp4"
    assert metadata["output_dir"] == "output"
    assert metadata["language"] == "en"
    assert metadata["transcription_model"] == "gpt-4o-mini-transcribe"
    assert metadata["audio_kept"] is False
    assert metadata["audio_paths"] == []
    assert "transcript" in metadata["output_files"]
    assert "chunks" in metadata["output_files"]
    assert "metadata" in metadata["output_files"]
    assert metadata["warnings"]
    assert any("Timestamp references are unavailable" in note for note in metadata["notes"])
