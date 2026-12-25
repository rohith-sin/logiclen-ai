from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", extra="ignore")

    sarvam_api_key: SecretStr = SecretStr("")
    sarvam_chat_model: str = "sarvam-105b"
    sarvam_speech_model: str = "saaras:v4"
    sarvam_timeout_seconds: float = 45


@lru_cache
def get_settings() -> Settings:
    return Settings()
