"""
Export Service — generates FHIR R4 JSON and PDF from an approved record.
"""
import json
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet


def to_fhir(record_id: int, approved: dict, entities: dict) -> dict:
    """
    Build a minimal HL7 FHIR R4 Bundle containing:
    - Condition resources (diagnoses)
    - MedicationStatement resources (medications)
    Full FHIR compliance is out of scope; this is a basic prototype.
    """
    bundle = {
        "resourceType": "Bundle",
        "type": "collection",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "entry": [],
    }

    for diagnosis in entities.get("diagnoses", []):
        bundle["entry"].append({
            "resource": {
                "resourceType": "Condition",
                "id": f"condition-{record_id}",
                "clinicalStatus": {"coding": [{"code": "active"}]},
                "code": {"text": diagnosis},
            }
        })

    for med in entities.get("medications", []):
        bundle["entry"].append({
            "resource": {
                "resourceType": "MedicationStatement",
                "id": f"med-{record_id}",
                "status": "active",
                "medicationCodeableConcept": {"text": med},
            }
        })

    return bundle


def to_pdf(output_path: str, record_id: int, soap: dict) -> str:
    """Render a SOAP note to PDF and save to output_path. Returns the path."""
    doc = SimpleDocTemplate(output_path, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph(f"Medical Consultation Record #{record_id}", styles["Title"]))
    story.append(Paragraph(f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}", styles["Normal"]))
    story.append(Spacer(1, 20))

    for section in ["subjective", "objective", "assessment", "plan"]:
        story.append(Paragraph(section.upper(), styles["Heading2"]))
        story.append(Paragraph(soap.get(section, "—"), styles["Normal"]))
        story.append(Spacer(1, 12))

    doc.build(story)
    return output_path
