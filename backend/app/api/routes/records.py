"""
Records routes — NLP extraction, SOAP generation, and clinician approval.
POST /api/records/{id}/generate  → run NLP + SOAP on transcribed record
GET  /api/records/{id}           → fetch a record
PUT  /api/records/{id}/approve   → save clinician-approved version + correction log
GET  /api/records/               → list all records
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Optional
from app.db.database import get_db
from app.models.schemas import ConsultationRecord, CorrectionLog, User
from app.services.nlp import extract_clinical_entities
from app.services.soap import generate_soap_note
from app.core.security import get_current_user_from_token, require_record_access

router = APIRouter()


class ApprovePayload(BaseModel):
    approved_record: dict
    corrections: Optional[list] = []  # [{ "field": str, "original": str, "corrected": str }]


@router.post("/{record_id}/generate")
def generate_draft(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token),
):
    """Run NLP extraction + SOAP generation on a transcribed record.

    Surface a clean HTTP error instead of throwing a raw provider stack trace,
    while keeping the draft-generation route deterministic for the UI.
    """
    record = db.query(ConsultationRecord).filter(ConsultationRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    require_record_access(record, current_user)
    if not record.raw_transcript:
        raise HTTPException(status_code=400, detail="Record has no transcript yet")

    try:
        entities, entities_source = extract_clinical_entities(record.raw_transcript)
        soap, soap_source = generate_soap_note(record.raw_transcript, entities)
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Draft generation failed. The local clinical fallback was unable to produce a SOAP note.",
        )

    record.ai_draft = {
        "soap": soap,
        "entities": entities,
        "provenance": {
            "entities_source": entities_source,
            "soap_source": soap_source,
            "is_fallback": entities_source == "local_fallback" or soap_source == "local_fallback",
        },
    }
    record.status = "drafted"
    db.commit()
    db.refresh(record)

    return {"record_id": record.id, "ai_draft": record.ai_draft, "status": record.status}


@router.get("/{record_id}")
def get_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token),
):
    record = db.query(ConsultationRecord).filter(ConsultationRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    require_record_access(record, current_user)
    return record


@router.put("/{record_id}/approve")
def approve_record(
    record_id: int,
    payload: ApprovePayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token),
):
    """Save the clinician-approved version and log any corrections."""
    record = db.query(ConsultationRecord).filter(ConsultationRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    require_record_access(record, current_user)

    record.approved_record = payload.approved_record
    record.status = "approved"
    db.commit()

    for correction in payload.corrections:
        log = CorrectionLog(
            record_id=record_id,
            field=correction.get("field"),
            original=correction.get("original"),
            corrected=correction.get("corrected"),
        )
        db.add(log)
    db.commit()
    db.refresh(record)

    return {"record_id": record.id, "status": record.status}


@router.get("/")
def list_records(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token),
):
    if current_user.role == "admin":
        records = db.query(ConsultationRecord).order_by(ConsultationRecord.created_at.desc()).all()
    else:
        records = db.query(ConsultationRecord).filter(ConsultationRecord.owner_id == current_user.id).order_by(ConsultationRecord.created_at.desc()).all()
    return records
