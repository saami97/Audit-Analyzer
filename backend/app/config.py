from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
VECTOR_DB_PATH = DATA_DIR / "vectors.sqlite3"
AUDIT_DB_PATH = DATA_DIR / "audit_log.sqlite3"
FRONTEND_DIR = PROJECT_ROOT / "frontend"

# litellm resolves provider API keys (ANTHROPIC_API_KEY, OPENAI_API_KEY, GEMINI_API_KEY, ...)
# straight from the process environment based on the model's provider prefix. pydantic-settings'
# env_file only populates the Settings object below, not os.environ, so .env is loaded here too
# -- this is what lets swapping GENERATION_MODEL to a different provider "just work" as long as
# that provider's key is also present in .env.
load_dotenv(PROJECT_ROOT / ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", extra="ignore")

    # Model strings use litellm's "<provider>/<model>" format, e.g. "anthropic/claude-sonnet-5",
    # "openai/gpt-4o", "gemini/gemini-2.5-pro" -- swapping providers is a config change, not a
    # code change. See README for the full list of supported provider prefixes.
    generation_model: str = "openai/gpt-4o"
    grounding_model: str = "openai/gpt-4.1-mini"
    #generation_model: str = "anthropic/claude-sonnet-5"
    #grounding_model: str = "anthropic/claude-haiku-4-5-20251001"
    embedding_model: str = "all-MiniLM-L6-v2"

    # Retrieval tuning
    chunk_target_tokens: int = 350
    chunk_overlap_tokens: int = 50
    top_k_dense: int = 8
    top_k_bm25: int = 8
    top_k_final: int = 5
    hybrid_dense_weight: float = 0.6
    hybrid_bm25_weight: float = 0.4

    # Responsible AI thresholds
    low_confidence_threshold: float = 0.55

    max_history_turns: int = 6


settings = Settings()

DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
