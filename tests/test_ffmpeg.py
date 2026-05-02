from pathlib import Path

import pytest

from vidscribe.errors import AudioTooLargeError
from vidscribe.ffmpeg import extract_audio_parts, validate_audio_upload_size


def test_validate_audio_upload_size_rejects_large_file(tmp_path):
    audio_path = tmp_path / "audio.mp3"
    audio_path.write_bytes(b"12345")

    with pytest.raises(AudioTooLargeError, match="exceeds"):
        validate_audio_upload_size(audio_path, max_bytes=4)


def test_validate_audio_upload_size_allows_file_at_limit(tmp_path):
    audio_path = tmp_path / "audio.mp3"
    audio_path.write_bytes(b"1234")

    validate_audio_upload_size(audio_path, max_bytes=4)


def test_extract_audio_parts_returns_sorted_part_paths(tmp_path, monkeypatch):
    input_path = tmp_path / "input.mp4"
    input_path.write_bytes(b"video")

    def fake_run(command, check, capture_output, text):
        assert "-f" in command
        assert "segment" in command
        (tmp_path / "input.audio.part001.mp3").write_bytes(b"part1")
        (tmp_path / "input.audio.part000.mp3").write_bytes(b"part0")

        class Result:
            returncode = 0
            stderr = ""
            stdout = ""

        return Result()

    monkeypatch.setattr("vidscribe.ffmpeg.subprocess.run", fake_run)

    parts = extract_audio_parts(
        input_path,
        tmp_path,
        stem="input",
        ffmpeg_path="ffmpeg",
        segment_seconds=1200,
    )

    assert parts == [
        tmp_path / "input.audio.part000.mp3",
        tmp_path / "input.audio.part001.mp3",
    ]
