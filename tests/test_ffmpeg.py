from pathlib import Path

import pytest

from vidscribe.errors import AudioTooLargeError
from vidscribe.ffmpeg import validate_audio_upload_size


def test_validate_audio_upload_size_rejects_large_file(tmp_path):
    audio_path = tmp_path / "audio.mp3"
    audio_path.write_bytes(b"12345")

    with pytest.raises(AudioTooLargeError, match="exceeds"):
        validate_audio_upload_size(audio_path, max_bytes=4)


def test_validate_audio_upload_size_allows_file_at_limit(tmp_path):
    audio_path = tmp_path / "audio.mp3"
    audio_path.write_bytes(b"1234")

    validate_audio_upload_size(audio_path, max_bytes=4)

