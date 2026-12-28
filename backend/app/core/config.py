from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BASE_DIR.parent


class Settings(BaseSettings):
    APP_NAME: str = "AttriSense AI"
    APP_VERSION: str = "1.0.0"
    SECRET_KEY: str = "change-this-super-secret-jwt-key-in-production-attrisense-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'attrisense.db').as_posix()}"
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    LOW_RISK_THRESHOLD: float = 0.35
    HIGH_RISK_THRESHOLD: float = 0.65
    DECISION_THRESHOLD: float = 0.50

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
