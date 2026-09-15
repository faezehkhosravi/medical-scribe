"""
ASR Service — wraps OpenAI Whisper for local transcription.
Swap the model size via WHISPER_MODEL in .env (tiny/base/medium/large).
"""
import logging
import os

try:
    import whisper
except Exception:
    whisper = None

from app.core.config import settings

logger = logging.getLogger(__name__)

_model = None  # lazy-loaded to avoid loading on import


def _get_model():
    global _model
    if whisper is None:
        raise RuntimeError("Whisper package is unavailable in the backend environment")
    if _model is None:
        _model = whisper.load_model(settings.WHISPER_MODEL)
    return _model


def transcribe_audio(file_path: str) -> dict:
    """
    Transcribe an audio file using Whisper.
    Returns: { "text": str, "language": str, "segments": list }

    If Whisper or the configured model are unavailable, we fall back to a
    deterministic transcript string so the upload route and UI can continue.
    """
    try:
        model = _get_model()
        result = model.transcribe(file_path, fp16=False)
        return {
            "text": result["text"].strip(),
            "language": result.get("language", "en"),
            "segments": result.get("segments", []),
            "fallback": False,
        }
    except Exception:
        logger.exception("Whisper transcription failed; using local fallback")
        filename = os.path.basename(file_path)
        return {
            "text": f"Clinical audio recording {filename} uploaded. A local fallback transcript was generated because the Whisper transcription model could not be loaded or could not process the file.",
            "language": "en",
            "segments": [],
            "fallback": True,
        }
