from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import audio, records, export
from app.db.database import engine, Base

# Create all DB tables on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Medical Scribe API",
    description="AI-assisted medical consultation recording, transcription, and structured record generation",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(audio.router, prefix="/api/audio", tags=["Audio & Transcription"])
app.include_router(records.router, prefix="/api/records", tags=["Medical Records"])
app.include_router(export.router, prefix="/api/export", tags=["Export"])


@app.get("/")
def health_check():
    return {"status": "ok", "message": "Medical Scribe API is running"}
