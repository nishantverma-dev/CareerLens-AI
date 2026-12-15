"""Runtime configuration, read from environment variables (never hard-coded)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")

SAMPLE_DIR = BACKEND_DIR / "sample_data"

_PLACEHOLDER_KEYS = {"", "your_gemini_api_key_here", "changeme", "your-api-key"}


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str
    gemini_model: str
    gemini_timeout: float
    allowed_origins: list[str]
    allowed_origin_regex: str | None
    max_upload_mb: int
    max_pdf_pages: int
    rate_limit_per_minute: int

    @property
    def ai_enabled(self) -> bool:
        return self.gemini_api_key.strip().lower() not in _PLACEHOLDER_KEYS

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


def _float(name: str, default: float) -> float:
    try:
        value = float(os.getenv(name, str(default)))
        return value if value > 0 else default
    except ValueError:
        return default


def get_settings() -> Settings:
    origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    return Settings(
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip(),
        gemini_timeout=_float("GEMINI_TIMEOUT_SECONDS", 120.0),
        allowed_origins=[o.strip().rstrip("/") for o in origins.split(",") if o.strip()],
        allowed_origin_regex=os.getenv("ALLOWED_ORIGIN_REGEX") or None,
        max_upload_mb=_int("MAX_UPLOAD_MB", 5),
        max_pdf_pages=_int("MAX_PDF_PAGES", 10),
        rate_limit_per_minute=_int("RATE_LIMIT_PER_MINUTE", 20),
    )
