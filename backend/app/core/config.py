"""Application configuration via pydantic-settings."""
import json
from functools import lru_cache
from typing import List, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """NOVA Backend Settings."""

    APP_ENV: str = "development"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    DEBUG: bool = False

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./nova.db"

    # LLM Settings
    LLM_PROVIDER: str = "mock"  # 'openai' | 'mock'
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_BASE_URL: str | None = None

    # Phase 2 & 3: Safety Limits & Execution Controls
    MAX_TOOL_CALLS_PER_TURN: int = 10
    MAX_AGENT_STEPS: int = 15
    MAX_RETRIES_PER_ACTION: int = 2
    AGENT_TIMEOUT_SECONDS: float = 120.0
    TOOL_TIMEOUT_SECONDS: float = 30.0

    # Phase 3: Autonomous Agent Flags
    ENABLE_PLANNING: bool = True
    ENABLE_REPLANNING: bool = True
    ENABLE_AGENT_ACTIVITY: bool = True

    # CORS
    CORS_ORIGINS: Union[str, List[str]] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ]

    @field_validator("CORS_ORIGINS", mode="after")
    @classmethod
    def parse_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            if v.strip().startswith("["):
                try:
                    return json.loads(v)
                except Exception:
                    pass
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache()
def get_settings() -> Settings:
    return Settings()
