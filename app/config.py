"""Application configuration loaded from .env."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    DATABASE_URL: str = "sqlite:///./crop_advisory.db"
    TEST_DATABASE_URL: str = "sqlite:///./crop_advisory_test.db"
    SECRET_KEY: str = "dev-secret-change-in-production-min-32-chars"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 720
    ALGORITHM: str = "HS256"

    DEMO_FARMER_PHONE: str = "9876543210"
    DEMO_FARMER_PASSWORD: str = "FarmerDemo#1"
    DEMO_AGRONOMIST_PHONE: str = "9876543211"
    DEMO_AGRONOMIST_PASSWORD: str = "AgroDemo#1"
    DEMO_ADMIN_PHONE: str = "9876543212"
    DEMO_ADMIN_PASSWORD: str = "AdminDemo#1"

    DATA_GOV_IN_API_KEY: str = ""
    OLLAMA_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen2.5:7b"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000"

    # Admin-only Gmail SMTP OTP
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_APP_PASSWORD: str = ""
    ADMIN_OTP_EMAIL: str = ""

    TARGET_STATE: str = "Andhra Pradesh"
    TARGET_CROPS: tuple[str, ...] = ("paddy", "cotton", "maize", "groundnut", "chilli")


@lru_cache
def get_settings() -> Settings:
    return Settings()
