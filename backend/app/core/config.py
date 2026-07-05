from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://scribe_user:scribe_pass@db:5432/medical_scribe"
    OPENAI_API_KEY: str = ""
    WHISPER_MODEL: str = "base"   # tiny | base | medium | large
    LLM_PROVIDER: str = "openai"  # openai | ollama
    OLLAMA_BASE_URL: str = "http://ollama:11434"
    OLLAMA_MODEL: str = "mistral"

    class Config:
        env_file = ".env"


settings = Settings()
