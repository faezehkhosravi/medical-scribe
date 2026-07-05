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
from app.models.schemas import ConsultationRecord, CorrectionLog
from app.services.nlp import extract_clinical_entities
from app.services.soap import generate_soap_note

router = APIRouter()


class ApprovePayload(BaseModel):
    approved_record: dict
    corrections: Optional[list] = []  # [{ "field": str, "original": str, "corrected": str }]


@router.post("/{record_id}/generate")
def generate_draft(record_id: int, db: Session = Depends(get_db)):
    """Run NLP extraction + SOAP generation on a transcribed record."""
    record = db.query(ConsultationRecord).filter(ConsultationRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    if not record.raw_transcript:
        raise HTTPException(status_code=400, detail="Record has no transcript yet")

    entities = extract_clinical_entities(record.raw_transcript)
    soap = generate_soap_note(record.raw_transcript, entities)

    record.ai_draft = {"soap": soap, "entities": entities}
    record.status = "drafted"
    db.commit()
    db.refresh(record)

    return {"record_id": record.id, "ai_draft": record.ai_draft, "status": record.status}


@router.get("/{record_id}")
def get_record(record_id: int, db: Session = Depends(get_db)):
    record = db.query(ConsultationRecord).filter(ConsultationRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    return record


@router.put("/{record_id}/approve")
def approve_record(record_id: int, payload: ApprovePayload, db: Session = Depends(get_db)):
    """Save the clinician-approved version and log any corrections."""
    record = db.query(ConsultationRecord).filter(ConsultationRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")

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
def list_records(db: Session = Depends(get_db)):
    records = db.query(ConsultationRecord).order_by(ConsultationRecord.created_at.desc()).all()
    return records
