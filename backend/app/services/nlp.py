"""
NLP Service — extracts clinical entities from a transcript.
Supports OpenAI (GPT-4) or local Ollama (Mistral/LLaMA), and an internal local fallback
so the application remains functional when an external provider is missing or unreachable.
"""
import json
import logging
import re
import httpx
from openai import OpenAI
from app.core.config import settings

logger = logging.getLogger(__name__)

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


def _parse_json_object(text: str) -> dict:
    """Normalize provider response text into a clean JSON object."""
    raw = (text or "").strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.I)
        raw = re.sub(r"\s*```$", "", raw, flags=re.I)

    start = raw.find("{")
    end = raw.rfind("}")
    if start >= 0 and end > start:
        raw = raw[start:end+1]

    try:
        payload = json.loads(raw)
        return payload if isinstance(payload, dict) else _extract_local(raw)
    except Exception:
        candidate = raw.lstrip('\n').strip()
        if candidate.startswith("{"):
            try:
                payload = json.loads(candidate)
                return payload if isinstance(payload, dict) else _extract_local(raw)
            except Exception:
                return _extract_local(raw)
        return _extract_local(raw)


def _extract_local(transcript: str) -> dict:
    """A deterministic offline fallback extractor used when OpenAI or Ollama are unavailable."""
    text = (transcript or "").lower()
    symptoms = []
    diagnoses = []
    medications = []
    allergies = []
    treatment_plan = []

    symptom_terms = [
        "pain", "cough", "fever", "shortness of breath", "fatigue", "nausea",
        "vomiting", "chest pain", "headache", "dizziness", "wheezing", "weakness",
    ]
    diagnosis_terms = [
        "hypertension", "diabetes", "asthma", "pneumonia", "bronchitis",
        "infection", "migraine", "anxiety", "dehydration",
    ]
    medication_terms = [
        "acetaminophen", "ibuprofen", "amoxicillin", "prednisone", "insulin",
        "metformin", "albuterol", "vitamin", "ceftriaxone",
    ]
    allergy_terms = [
        "penicillin", "sulfa", "allergy", "allergic", "latex",
    ]

    for term in symptom_terms:
        if term in text:
            symptoms.append(term)
    for term in diagnosis_terms:
        if term in text:
            diagnoses.append(term)
    for term in medication_terms:
        if term in text:
            medications.append(term)
    for term in allergy_terms:
        if term in text:
            allergies.append(term)

    if "follow up" in text or "referral" in text or "monitor" in text:
        treatment_plan.append("Follow-up care arranged")
    if "medication" in text or "prescribed" in text or "take" in text:
        treatment_plan.append("Medication review")

    return {
        "symptoms": sorted(set(symptoms)),
        "diagnoses": sorted(set(diagnoses)),
        "medications": sorted(set(medications)),
        "allergies": sorted(set(allergies)),
        "treatment_plan": sorted(set(treatment_plan)),
        "vital_signs": {},
    }


def extract_clinical_entities(transcript: str) -> tuple[dict, str]:
    """Extract structured clinical entities from a transcript.

    Prefer the configured provider only when the key or service is usable.
    Otherwise, return the deterministic local extractor object so route generation
    never fails on a remote-model JSON parser fragment.

    Returns (entities, source) where source is "openai", "ollama", or "local_fallback" —
    callers must surface this to the clinician rather than presenting a fallback as a
    real model result.
    """
    provider = (settings.LLM_PROVIDER or "").lower()

    if provider == "openai" and settings.OPENAI_API_KEY:
        try:
            return _extract_openai(transcript), "openai"
        except Exception:
            logger.exception("OpenAI entity extraction failed; using local fallback")
            return _extract_local(transcript), "local_fallback"

    if provider == "ollama":
        try:
            return _extract_ollama(transcript), "ollama"
        except Exception:
            logger.exception("Ollama entity extraction failed; using local fallback")
            return _extract_local(transcript), "local_fallback"

    return _extract_local(transcript), "local_fallback"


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
    content = response.choices[0].message.content or "{}"
    return _parse_json_object(content)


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
    payload = response.json().get("response", "{}")
    return _parse_json_object(payload)
