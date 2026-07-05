"""
NLP Service — extracts clinical entities from a transcript.
Supports OpenAI (GPT-4) or local Ollama (Mistral/LLaMA).
"""
import json
import httpx
from openai import OpenAI
from app.core.config import settings

EXTRACTION_PROMPT = """You are a clinical NLP assistant. Extract the following from the doctor-patient consultation transcript below.
Return ONLY valid JSON with these exact keys:
{
  "symptoms": ["list of symptoms mentioned"],
  "diagnoses": ["list of diagnoses or suspected conditions"],
  "medications": ["list of medications mentioned with dosage if stated"],
  "allergies": ["list of allergies mentioned"],
  "treatment_plan": ["list of treatments, referrals, or follow-up actions"],
  "vital_signs": {}
}
If a field has no information, return an empty list or object.
Do NOT invent information not present in the transcript.

TRANSCRIPT:
"""


def extract_clinical_entities(transcript: str) -> dict:
    """Extract structured clinical entities from a consultation transcript."""
    if settings.LLM_PROVIDER == "openai":
        return _extract_openai(transcript)
    return _extract_ollama(transcript)


def _extract_openai(transcript: str) -> dict:
    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": "You are a clinical documentation assistant."},
            {"role": "user", "content": EXTRACTION_PROMPT + transcript},
        ],
        response_format={"type": "json_object"},
        temperature=0.1,
    )
    return json.loads(response.choices[0].message.content)


def _extract_ollama(transcript: str) -> dict:
    response = httpx.post(
        f"{settings.OLLAMA_BASE_URL}/api/generate",
        json={
            "model": settings.OLLAMA_MODEL,
            "prompt": EXTRACTION_PROMPT + transcript,
            "stream": False,
            "format": "json",
        },
        timeout=120,
    )
    return json.loads(response.json()["response"])
