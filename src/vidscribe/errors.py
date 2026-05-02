"""Application-specific exceptions."""


class VidScribeError(Exception):
    """Base error for expected VidScribe failures."""


class MissingInputError(VidScribeError):
    """Raised when the input video does not exist."""


class MissingFFmpegError(VidScribeError):
    """Raised when ffmpeg cannot be found."""


class MissingAPIKeyError(VidScribeError):
    """Raised when OPENAI_API_KEY is not configured."""


class FFmpegError(VidScribeError):
    """Raised when ffmpeg fails to extract audio."""


class AudioTooLargeError(VidScribeError):
    """Raised when extracted audio exceeds the upload size limit."""


class OpenAITranscriptionError(VidScribeError):
    """Raised when transcription fails."""
