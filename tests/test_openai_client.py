from pathlib import Path

from vidscribe.openai_client import OUTPUT_TOKEN_LIMIT_WARNING, combine_transcripts


def test_combine_transcripts_drops_exact_overlap_prefix():
    transcript = combine_transcripts(
        [
            {"text": "alpha beta gamma delta", "raw_response": {}},
            {"text": "gamma delta epsilon zeta", "raw_response": {}},
        ],
        source=Path("input.mp4"),
        language="en",
        model="gpt-4o-mini-transcribe",
    )

    assert transcript["text"] == "alpha beta gamma delta\n\nepsilon zeta"


def test_combine_transcripts_preserves_non_overlapping_text():
    transcript = combine_transcripts(
        [
            {"text": "alpha beta gamma", "raw_response": {}},
            {"text": "delta epsilon zeta", "raw_response": {}},
        ],
        source=Path("input.mp4"),
        language="en",
        model="gpt-4o-mini-transcribe",
    )

    assert transcript["text"] == "alpha beta gamma\n\ndelta epsilon zeta"


def test_combine_transcripts_keeps_output_token_limit_warning():
    transcript = combine_transcripts(
        [
            {
                "text": "alpha",
                "warnings": [OUTPUT_TOKEN_LIMIT_WARNING],
                "raw_response": {"usage": {"output_tokens": 2048}},
            }
        ],
        source=Path("input.mp4"),
        language="en",
        model="gpt-4o-mini-transcribe",
    )

    assert OUTPUT_TOKEN_LIMIT_WARNING in transcript["warnings"]
