"""
SOAP Note Generation Service.
Takes the transcript + extracted entities and produces a structured SOAP note.
"""
import json
import httpx
from openai import OpenAI
from app.core.config import settings

SOAP_PROMPT = """You are a clinical documentation assistant. Using the consultation transcript and extracted clinical entities below, write a structured SOAP note.

Return ONLY valid JSON with this exact structure:
{
  "subjective": "Patient's reported symptoms, history, and concerns in narrative form",
  "objective": "Observations, vital signs, examination findings",
  "assessment": "Diagnosis or differential diagnoses with reasoning",
  "plan": "Treatment plan, medications prescribed, referrals, follow-up"
}

Keep each section concise and clinically accurate. Do NOT invent information not present in the transcript.

TRANSCRIPT:
{transcript}

EXTRACTED ENTITIES:
{entities}
"""


def generate_soap_note(transcript: str, entities: dict) -> dict:
    """Generate a SOAP note from transcript and extracted entities."""
    prompt = SOAP_PROMPT.format(
        transcript=transcript,
        entities=json.dumps(entities, indent=2),
    )
    if settings.LLM_PROVIDER == "openai":
        return _soap_openai(prompt)
    return _soap_ollama(prompt)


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
    return json.loads(response.choices[0].message.content)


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
    return json.loads(response.json()["response"])
