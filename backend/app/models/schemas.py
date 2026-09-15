from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, Boolean, ForeignKey
from sqlalchemy.sql import func
from app.db.database import Base


class User(Base):
    """Represents an authenticated clinic user for access control."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(80), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(150), nullable=True)
    email = Column(String(150), unique=True, index=True, nullable=True)
    role = Column(String(50), nullable=False, default="clinician")  # clinician | admin
    is_active = Column(Boolean, default=True)
    clinic_id = Column(String(80), nullable=True)
    api_token = Column(String(255), unique=True, index=True, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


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
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class CorrectionLog(Base):
    """Tracks individual corrections made by the clinician for evaluation (RQ3)."""
    __tablename__ = "correction_logs"

    id = Column(Integer, primary_key=True, index=True)
    record_id = Column(Integer, nullable=False)
    field = Column(String(100))   # e.g. "symptoms", "medications"
    original = Column(Text)
    corrected = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
