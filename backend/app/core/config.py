from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(ROOT_DIR / ".env"), str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "MILESTONE"
    APP_TAGLINE: str = "Every Step. A New Possibility."
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    JWT_SECRET_KEY: str = "dev-change-me-in-production-milestone-secret-key-2026"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7

    DATABASE_URL: str = f"sqlite:///{(BACKEND_DIR / 'data' / 'milestone.db').as_posix()}"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,https://milestone-nu-fawn.vercel.app"

    # Shared LLM configuration (one client for the entire platform)
    LLM_PROVIDER: str = "auto"  # auto | gemini | openai_compatible | none
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.1-flash-lite"
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o-mini"

    # Scheduler / automation
    SCHEDULER_ENABLED: bool = True
    DEADLINE_SCAN_MINUTES: int = 60
    OPPORTUNITY_SYNC_HOURS: int = 12
    WEEKLY_REPORT_DAY: str = "mon"
    WEEKLY_REPORT_HOUR: int = 9

    # External public opportunity APIs (gracefully skipped when unreachable)
    ENABLE_LIVE_OPPORTUNITY_FEEDS: bool = True

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def active_llm_provider(self) -> str:
        pref = self.LLM_PROVIDER.strip().lower()
        if pref == "none":
            return "none"
        if pref == "gemini":
            return "gemini" if self.GEMINI_API_KEY.strip() else "none"
        if pref == "openai_compatible":
            return "openai_compatible" if self.OPENAI_API_KEY.strip() else "none"
        # auto
        if self.GEMINI_API_KEY.strip():
            return "gemini"
        if self.OPENAI_API_KEY.strip():
            return "openai_compatible"
        return "none"

    @property
    def active_llm_model(self) -> str | None:
        prov = self.active_llm_provider
        if prov == "gemini":
            return self.GEMINI_MODEL
        if prov == "openai_compatible":
            return self.OPENAI_MODEL
        return None


@lru_cache
def get_settings() -> Settings:
    return Settings()
