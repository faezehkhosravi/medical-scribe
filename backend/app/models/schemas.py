from sqlalchemy import Column, Integer, String, Text, DateTime, JSON
from sqlalchemy.sql import func
from app.db.database import Base


class ConsultationRecord(Base):
    """Stores the full pipeline output for one doctor-patient consultation."""
    __tablename__ = "consultation_records"

    id = Column(Integer, primary_key=True, index=True)
    audio_filename = Column(String(255), nullable=True)
    raw_transcript = Column(Text, nullable=True)
    ai_draft = Column(JSON, nullable=True)       # SOAP note as JSON
    approved_record = Column(JSON, nullable=True) # Clinician-approved version
    corrections_log = Column(JSON, nullable=True) # What the clinician changed
    status = Column(String(50), default="pending")  # pending | transcribed | drafted | approved
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class CorrectionLog(Base):
    """Tracks individual corrections made by the clinician for evaluation (RQ3)."""
    __tablename__ = "correction_logs"

    id = Column(Integer, primary_key=True, index=True)
    record_id = Column(Integer, nullable=False)
    field = Column(String(100))   # e.g. "symptoms", "medications"
    original = Column(Text)
    corrected = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
