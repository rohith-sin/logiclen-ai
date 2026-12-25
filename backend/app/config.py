from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]
LOCAL_BUDGET_RUPEES = 20


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", extra="ignore")

    sarvam_api_key: SecretStr = SecretStr("")
    sarvam_chat_model: str = "sarvam-105b"
    sarvam_speech_model: str = "saaras:v4"
    sarvam_decision_model: str = "sarvam-prism"
    sarvam_translate_model: str = "mayura:v1"
    sarvam_voice_model: str = "bulbul:v4-flash"
    sarvam_timeout_seconds: float = 45

    # The most that may be spent on Sarvam in one day, India time, by everyone together.
    # A hosted server must set this. Without it, paid calls are refused there.
    daily_budget_rupees: float | None = Field(default=None, ge=0)
    # How many paid calls of each kind everyone together may make in a day, so one feature
    # cannot use the whole budget.
    daily_chat_requests: int = 600
    daily_speech_requests: int = 120
    daily_decision_requests: int = 600
    daily_translate_requests: int = 80
    daily_voice_requests: int = 80
    # Prices from docs.sarvam.ai on 25 December 2026, without GST. The price of Sarvam 105B is
    # introductory until the end of 2026. A typical explanation costs about 0.02.
    chat_call_rupees: float = 0.04
    decision_call_rupees: float = 0.005
    speech_hour_rupees: float = 30
    translate_1000_rupees: float = 2
    voice_1000_rupees: float = 2
    chat_requests_per_minute: int = 40  # all visitors together; Sarvam allows 60
    visitor_sarvam_per_minute: int = 8
    visitor_feedback_per_minute: int = 12
    visitor_sarvam_per_day: int = 80
    visitor_runs_per_minute: int = 40
    visitor_runs_per_day: int = 400
    daily_runs: int = 3000  # protects the free processor time of the host

    # Where usage is counted. The secret key must never reach the frontend.
    supabase_url: str = ""
    supabase_secret_key: SecretStr = SecretStr("")
    # Only a developer's computer has a .env file. There, counting in memory is enough.
    local_mode: bool = Field(default_factory=lambda: (REPO_ROOT / ".env").is_file())
    # The host sends this with its daily check.
    cron_secret: SecretStr = SecretStr("")

    # How many proxies of our own host stand in front of the server (0 when local).
    trusted_proxies: int = 0
    # Websites allowed to call the API from a browser, separated by commas.
    allowed_origins: str = ""

    @property
    def origins(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def budget_rupees(self) -> float | None:
        if self.daily_budget_rupees is None and self.local_mode:
            return LOCAL_BUDGET_RUPEES
        return self.daily_budget_rupees


@lru_cache
def get_settings() -> Settings:
    return Settings()
