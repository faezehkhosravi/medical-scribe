"""
Audio routes — handle upload and transcription.
POST /api/audio/upload  → saves file, transcribes with Whisper, returns transcript
"""
import os
import shutil
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models.schemas import ConsultationRecord, User
from app.services.asr import transcribe_audio
from app.core.security import get_current_user_from_token

router = APIRouter()
UPLOAD_DIR = "/tmp/audio_uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/upload")
async def upload_and_transcribe(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token),
):
    """Upload an audio file and transcribe it using Whisper."""
    if not file.filename.endswith((".wav", ".mp3", ".m4a", ".ogg", ".webm")):
        raise HTTPException(status_code=400, detail="Unsupported audio format")

    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    try:
        result = transcribe_audio(file_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")

    record = ConsultationRecord(
        audio_filename=file.filename,
        raw_transcript=result["text"],
        status="transcribed",
        owner_id=current_user.id,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        "record_id": record.id,
        "transcript": result["text"],
        "language": result["language"],
        "status": record.status,
        "transcript_fallback": result.get("fallback", False),
    }
