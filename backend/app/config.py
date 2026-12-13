"""Runtime settings, loaded once from environment variables / the repo-root .env file."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent

# Repo-root .env wins; backend/.env is accepted as a convenience.
load_dotenv(REPO_ROOT / ".env")
load_dotenv(BACKEND_DIR / ".env")


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


def _float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    groq_api_key: str
    groq_model: str
    groq_fallback_model: str
    structured_method: str

    adzuna_app_id: str
    adzuna_app_key: str
    adzuna_base_url: str
    adzuna_min_interval_s: float

    frontend_origin: str
    store_path: str

    # Agent behaviour
    min_relevant_postings: int
    target_postings: int
    max_analyse_postings: int
    batch_size: int
    max_concurrency: int
    max_broaden_retries: int = 2
    max_clarify_rounds: int = 2
    max_tool_calls_per_fetch: int = 8
    results_per_page: int = 50

    @property
    def has_llm(self) -> bool:
        return bool(self.groq_api_key)

    @property
    def has_jobs_api(self) -> bool:
        return bool(self.adzuna_app_id and self.adzuna_app_key)


@lru_cache
def get_settings() -> Settings:
    return Settings(
        groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
        groq_model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip(),
        groq_fallback_model=os.getenv("GROQ_FALLBACK_MODEL", "llama-3.3-70b-versatile").strip(),
        structured_method=os.getenv("LLM_STRUCTURED_METHOD", "function_calling").strip(),
        adzuna_app_id=os.getenv("ADZUNA_APP_ID", "").strip(),
        adzuna_app_key=os.getenv("ADZUNA_APP_KEY", "").strip(),
        adzuna_base_url=os.getenv("ADZUNA_BASE_URL", "https://api.adzuna.com/v1/api").rstrip("/"),
        adzuna_min_interval_s=_float("ADZUNA_MIN_INTERVAL_S", 1.2),
        frontend_origin=os.getenv("FRONTEND_ORIGIN", "http://localhost:5173"),
        store_path=os.getenv("STORE_PATH", str(BACKEND_DIR / "data" / "store.db")),
        min_relevant_postings=_int("MIN_RELEVANT_POSTINGS", 25),
        target_postings=_int("TARGET_POSTINGS", 150),
        max_analyse_postings=_int("MAX_ANALYSE_POSTINGS", 300),
        batch_size=max(5, _int("BATCH_SIZE", 30)),
        max_concurrency=max(1, _int("MAX_CONCURRENCY", 3)),
    )
