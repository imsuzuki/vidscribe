from pathlib import Path

from typer.testing import CliRunner

from vidscribe import cli


runner = CliRunner()


def test_missing_input_file_returns_clear_error(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    result = runner.invoke(cli.app, ["missing.mp4", "--out", "output"])

    assert result.exit_code == 1
    assert "Input file does not exist" in result.stderr


def test_missing_api_key_returns_clear_error(tmp_path, monkeypatch):
    input_path = tmp_path / "input.mp4"
    input_path.write_bytes(b"not a real video")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    result = runner.invoke(cli.app, [str(input_path), "--out", str(tmp_path / "output")])

    assert result.exit_code == 1
    assert "OPENAI_API_KEY is not set" in result.stderr


def test_missing_ffmpeg_returns_clear_error(tmp_path, monkeypatch):
    input_path = tmp_path / "input.mp4"
    input_path.write_bytes(b"not a real video")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr("vidscribe.ffmpeg.shutil.which", lambda name: None)
    monkeypatch.setattr("vidscribe.cli.require_ffmpeg", lambda: (_ for _ in ()).throw(cli.VidScribeError("ffmpeg is not installed or is not on PATH.")))

    result = runner.invoke(cli.app, [str(input_path), "--out", str(tmp_path / "output")])

    assert result.exit_code == 1
    assert "ffmpeg is not installed" in result.stderr

