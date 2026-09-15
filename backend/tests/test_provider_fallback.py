from unittest.mock import patch

from app.core.config import settings
from app.services import nlp, soap
from app.services.asr import transcribe_audio


def test_transcribe_audio_falls_back_when_whisper_runtime_is_missing():
    with patch("app.services.asr.whisper", None):
        result = transcribe_audio("/tmp/no_such_file.wav")

    assert result["language"] == "en"
    assert result["segments"] == []
    assert "Clinical audio recording" in result["text"]


def test_extract_clinical_entities_falls_back_to_local_on_openai_failure():
    settings.LLM_PROVIDER = "openai"
    settings.OPENAI_API_KEY = "sk-test"

    with patch("app.services.nlp._extract_openai", side_effect=Exception("openai unavailable")):
        result, source = nlp.extract_clinical_entities("Coughing after a walk.")

    assert source == "local_fallback"
    assert "cough" in result["symptoms"]


def test_generate_soap_note_falls_back_to_local_on_openai_failure():
    settings.LLM_PROVIDER = "openai"
    settings.OPENAI_API_KEY = "sk-test"

    with patch("app.services.soap._soap_openai", side_effect=Exception("openai unavailable")):
        result, source = soap.generate_soap_note("Transcript", {"symptoms": ["cough"]})

    assert source == "local_fallback"
    assert "cough" in result["subjective"]


def test_extract_clinical_entities_reports_real_provider_on_success():
    """_extract_openai already returns a parsed dict (not a JSON string) - the caller
    must not re-parse it. Re-parsing a dict crashes and silently masks a real success
    as a fallback, which is exactly the bug this test guards against."""
    settings.LLM_PROVIDER = "openai"
    settings.OPENAI_API_KEY = "sk-test"

    with patch("app.services.nlp._extract_openai", return_value={"symptoms": ["cough"]}):
        result, source = nlp.extract_clinical_entities("Coughing after a walk.")

    assert source == "openai"
    assert result == {"symptoms": ["cough"]}
