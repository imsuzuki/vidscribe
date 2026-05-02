import json

from vidscribe.chunks import build_chunks, split_text, write_jsonl


def test_split_text_is_deterministic_and_avoids_words():
    text = "alpha beta gamma delta epsilon"

    first = split_text(text, chunk_size=12)
    second = split_text(text, chunk_size=12)

    assert first == second
    assert first == ["alpha beta", "gamma delta", "epsilon"]


def test_chunks_without_segments_have_null_timestamps():
    transcript = {
        "source": "input.mp4",
        "model": "gpt-4o-mini-transcribe",
        "text": "alpha beta gamma delta",
        "segments": [],
    }

    chunks = build_chunks(transcript, chunk_size=20)

    assert chunks == [
        {
            "id": "input-0000",
            "source": "input.mp4",
            "text": "alpha beta gamma",
            "start": None,
            "end": None,
            "index": 0,
            "model": "gpt-4o-mini-transcribe",
        },
        {
            "id": "input-0001",
            "source": "input.mp4",
            "text": "delta",
            "start": None,
            "end": None,
            "index": 1,
            "model": "gpt-4o-mini-transcribe",
        },
    ]


def test_write_jsonl_emits_one_object_per_line(tmp_path):
    path = tmp_path / "chunks.jsonl"
    records = [{"id": "a", "text": "one"}, {"id": "b", "text": "two"}]

    write_jsonl(records, path)

    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert [json.loads(line) for line in lines] == records

