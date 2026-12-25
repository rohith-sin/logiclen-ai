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
    sarvam_decision_model: str = "sarvam-prism"
    sarvam_translate_model: str = "mayura:v1"
    sarvam_voice_model: str = "bulbul:v4-flash"
    sarvam_timeout_seconds: float = 45

    # At December 2026 prices a full day at these limits costs about 180 rupees: 600 typical
    # explanations at 0.02 each, 150 recordings of 30 seconds at 0.25 each, 600
    # classifications at under 0.01 each, and 150 translations and 150 spoken clips of about
    # 200 characters at 0.40 each.
    daily_chat_requests: int = 600
    daily_speech_requests: int = 150
    daily_decision_requests: int = 600
    daily_translate_requests: int = 150
    daily_voice_requests: int = 150
    chat_requests_per_minute: int = 40  # all visitors together; Sarvam allows 60
    visitor_sarvam_per_minute: int = 8
    visitor_feedback_per_minute: int = 12
    visitor_sarvam_per_day: int = 80
    visitor_runs_per_minute: int = 40

    # How many proxies of our own host stand in front of the server (0 when local).
    trusted_proxies: int = 0
    # Websites allowed to call the API from a browser, separated by commas.
    allowed_origins: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
