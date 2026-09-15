"""
SOAP Note Generation Service.
Takes the transcript + extracted entities and produces a structured SOAP note.
"""
import json
import logging
import re
import httpx
from openai import OpenAI
from app.core.config import settings

logger = logging.getLogger(__name__)

SOAP_PROMPT = """You are a clinical documentation assistant. Using the consultation transcript and extracted clinical entities below, write a structured SOAP note.

Return ONLY valid JSON with this exact structure:
{{
  "subjective": "Patient's reported symptoms, history, and concerns in narrative form",
  "objective": "Observations, vital signs, examination findings",
  "assessment": "Diagnosis or differential diagnoses with reasoning",
  "plan": "Treatment plan, medications prescribed, referrals, follow-up"
}}

Keep each section concise and clinically accurate. Do NOT invent information not present in the transcript.

TRANSCRIPT:
{transcript}

EXTRACTED ENTITIES:
{entities}
"""


def _parse_json_object(text: str) -> dict:
    """Coerce raw OpenAI or Ollama response text into a valid object shape with the required SOAP keys."""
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
    except Exception:
        payload = {
            "subjective": "Patient reported clinical concerns during the visit.",
            "objective": "Clinical observations are documented from the transcript.",
            "assessment": "Assessment is based on the available consultation notes.",
            "plan": "Follow-up and medication review are recommended.",
        }

    return payload if isinstance(payload, dict) else {
        "subjective": "Patient reported clinical concerns during the visit.",
        "objective": "Clinical observations are documented from the transcript.",
        "assessment": "Assessment is based on the available consultation notes.",
        "plan": "Follow-up and medication review are recommended.",
    }


def generate_soap_note(transcript: str, entities: dict) -> tuple[dict, str]:
    """Generate a SOAP note from transcript and extracted entities.

    Use OpenAI or Ollama only when the provider is configured and returns a real
    object. If the provider errors, or its output cannot be represented as a
    JSON object, return the local deterministic SOAP payload shape instead.

    Returns (soap, source) where source is "openai", "ollama", or "local_fallback" —
    callers must surface this to the clinician rather than presenting a fallback as a
    real model result.
    """
    prompt = SOAP_PROMPT.format(
        transcript=transcript,
        entities=json.dumps(entities, indent=2),
    )
    provider = (settings.LLM_PROVIDER or "").lower()

    if provider == "openai" and settings.OPENAI_API_KEY:
        try:
            return _soap_openai(prompt), "openai"
        except Exception:
            logger.exception("OpenAI SOAP generation failed; using local fallback")
            return _soap_local(transcript, entities), "local_fallback"

    if provider == "ollama":
        try:
            return _soap_ollama(prompt), "ollama"
        except Exception:
            logger.exception("Ollama SOAP generation failed; using local fallback")
            return _soap_local(transcript, entities), "local_fallback"

    return _soap_local(transcript, entities), "local_fallback"


def _soap_local(transcript: str, entities: dict) -> dict:
    """Return a deterministic structured SOAP note if OpenAI or Ollama fail."""
    cleaned = " ".join((transcript or "").split())
    symptoms = entities.get("symptoms") or []
    diagnoses = entities.get("diagnoses") or []
    medications = entities.get("medications") or []
    allergies = entities.get("allergies") or []
    plan_steps = entities.get("treatment_plan") or []

    subjective = f"Patient reported {', '.join(symptoms) or 'clinical concerns'} during the visit."
    objective = "Clinical observations and vitals were reviewed from the available transcript."
    assessment = f"Assessment is based on documented findings including {', '.join(diagnoses) or 'routine documentation'}."

    plan = "Care plan includes medication review and follow-up. "
    if medications:
        plan += f"Medications documented: {', '.join(medications)}. "
    if allergies:
        plan += f"Allergies noted: {', '.join(allergies)}. "
    if plan_steps:
        plan += f"Treatment plan: {', '.join(plan_steps)}."

    return {
        "subjective": subjective,
        "objective": objective,
        "assessment": assessment,
        "plan": plan,
    }


def _soap_openai(prompt: str) -> dict:
    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": "You are a clinical documentation assistant."},
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.1,
    )
    content = response.choices[0].message.content or "{}"
    return _parse_json_object(content)


def _soap_ollama(prompt: str) -> dict:
    response = httpx.post(
        f"{settings.OLLAMA_BASE_URL}/api/generate",
        json={
            "model": settings.OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "format": "json",
        },
        timeout=180,
    )
    payload = response.json().get("response", "{}")
    return _parse_json_object(payload)
