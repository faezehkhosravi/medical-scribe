"""
Export routes — FHIR JSON and PDF download.
GET /api/export/{id}/fhir  → returns FHIR R4 Bundle JSON
GET /api/export/{id}/pdf   → returns PDF file download
"""
import os
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models.schemas import ConsultationRecord, User
from app.services.export_service import to_fhir, to_pdf
from app.core.security import get_current_user_from_token, require_record_access

router = APIRouter()
PDF_DIR = "/tmp/pdf_exports"
os.makedirs(PDF_DIR, exist_ok=True)


@router.get("/{record_id}/fhir")
def export_fhir(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token),
):
    record = db.query(ConsultationRecord).filter(ConsultationRecord.id == record_id).first()
    if not record or not record.approved_record:
        raise HTTPException(status_code=404, detail="Approved record not found")
    require_record_access(record, current_user)

    entities = record.ai_draft.get("entities", {}) if record.ai_draft else {}
    fhir_bundle = to_fhir(record_id, record.approved_record, entities)
    return JSONResponse(content=fhir_bundle)


@router.get("/{record_id}/pdf")
def export_pdf(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token),
):
    record = db.query(ConsultationRecord).filter(ConsultationRecord.id == record_id).first()
    if not record or not record.approved_record:
        raise HTTPException(status_code=404, detail="Approved record not found")
    require_record_access(record, current_user)

    soap = record.approved_record.get("soap", record.approved_record)
    pdf_path = os.path.join(PDF_DIR, f"record_{record_id}.pdf")
    to_pdf(pdf_path, record_id, soap)

    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=f"medical_record_{record_id}.pdf",
    )
