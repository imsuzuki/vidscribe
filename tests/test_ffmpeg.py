from pathlib import Path

import pytest

from vidscribe.errors import AudioTooLargeError, FFmpegError
from vidscribe.ffmpeg import (
    DEFAULT_OVERLAP_SECONDS,
    DEFAULT_SEGMENT_SECONDS,
    extract_audio_parts,
    validate_audio_upload_size,
)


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
    commands = []

    def fake_run(command, check, capture_output, text):
        commands.append(command)
        if command[0] == "ffprobe":
            stdout = "1201.0"
        else:
            audio_path = Path(command[-1])
            audio_path.write_bytes(b"part")
            stdout = ""

        return type("Result", (), {"returncode": 0, "stderr": "", "stdout": stdout})()

    monkeypatch.setattr("vidscribe.ffmpeg.subprocess.run", fake_run)

    parts = extract_audio_parts(
        input_path,
        tmp_path,
        stem="input",
        ffmpeg_path="ffmpeg",
        ffprobe_path="ffprobe",
        segment_seconds=600,
        overlap_seconds=5,
    )

    assert parts == [
        tmp_path / "input.audio.part000.mp3",
        tmp_path / "input.audio.part001.mp3",
    ]
    assert commands[1][commands[1].index("-ss") + 1] == "0.000"
    assert commands[1][commands[1].index("-t") + 1] == "605.000"
    assert commands[2][commands[2].index("-ss") + 1] == "600.000"
    assert commands[2][commands[2].index("-t") + 1] == "601.000"
    assert len(commands) == 3


def test_default_audio_parts_use_ten_minutes_with_five_second_overlap():
    assert DEFAULT_SEGMENT_SECONDS == 10 * 60
    assert DEFAULT_OVERLAP_SECONDS == 5


def test_extract_audio_parts_cleans_up_created_parts_on_failure(tmp_path, monkeypatch):
    input_path = tmp_path / "input.mp4"
    input_path.write_bytes(b"video")
    ffmpeg_calls = 0

    def fake_run(command, check, capture_output, text):
        nonlocal ffmpeg_calls
        if command[0] == "ffprobe":
            stdout = "1201.0"
            return type("Result", (), {"returncode": 0, "stderr": "", "stdout": stdout})()

        ffmpeg_calls += 1
        audio_path = Path(command[-1])
        if ffmpeg_calls == 1:
            audio_path.write_bytes(b"part")
            return type("Result", (), {"returncode": 0, "stderr": "", "stdout": ""})()
        return type("Result", (), {"returncode": 1, "stderr": "failed", "stdout": ""})()

    monkeypatch.setattr("vidscribe.ffmpeg.subprocess.run", fake_run)

    with pytest.raises(FFmpegError):
        extract_audio_parts(
            input_path,
            tmp_path,
            stem="input",
            ffmpeg_path="ffmpeg",
            ffprobe_path="ffprobe",
            segment_seconds=600,
            overlap_seconds=5,
        )

    assert not (tmp_path / "input.audio.part000.mp3").exists()
