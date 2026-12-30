"""App settings, read from environment / .env (never hard-code secrets)."""

import logging
import secrets
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://rag:rag@localhost:5432/rag"
    openai_api_key: str = ""
    llm_mode: Literal["real", "mock"] = "real"
    llm_model: str = "gpt-6-luna"  # chosen by eval: cheapest model with >= 8/10 on tuning
    embedding_model: str = "text-embedding-3-small"
    as_of_date: str = "2026-11-01"
    retrieval_mode: Literal["semantic", "hybrid"] = "semantic"
    # empty -> random per process (tokens reset on restart); validate_default so "" is handled
    jwt_secret: str = Field(default="", validate_default=True)
    cookie_secure: bool = False  # set true behind HTTPS
    # documents.file_path is stored RELATIVE to this root ("data/docs/x.pdf", "uploads/y.pdf")
    # so the same DB works locally and in Docker (/repo).
    storage_root: Path = Path(__file__).resolve().parents[2]
    upload_dir: str = "uploads"
    max_upload_mb: int = 20

    @field_validator("jwt_secret")
    @classmethod
    def _strong_secret(cls, v: str) -> str:
        if not v:
            logging.getLogger(__name__).warning(
                "JWT_SECRET not set: using a random one, logins reset when the API restarts"
            )
            return secrets.token_urlsafe(32)
        if len(v) < 32:  # HS256 needs >= 32 bytes; "change-me" style secrets are brute-forceable
            raise ValueError("JWT_SECRET must be at least 32 characters")
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()
