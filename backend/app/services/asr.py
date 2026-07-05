"""
ASR Service — wraps OpenAI Whisper for local transcription.
Swap the model size via WHISPER_MODEL in .env (tiny/base/medium/large).
"""
import whisper
from app.core.config import settings

_model = None  # lazy-loaded to avoid loading on import


def _get_model():
    global _model
    if _model is None:
        _model = whisper.load_model(settings.WHISPER_MODEL)
    return _model


def transcribe_audio(file_path: str) -> dict:
    """
    Transcribe an audio file using Whisper.
    Returns: { "text": str, "language": str, "segments": list }
    """
    model = _get_model()
    result = model.transcribe(file_path, fp16=False)
    return {
        "text": result["text"].strip(),
        "language": result.get("language", "en"),
        "segments": result.get("segments", []),
    }
