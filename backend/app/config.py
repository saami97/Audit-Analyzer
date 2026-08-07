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

    # --- LLM endpoint ------------------------------------------------------------------
    # Leave llm_base_url blank to talk to a provider's native API (key then comes from that
    # provider's own env var, e.g. ANTHROPIC_API_KEY). Set it to route every call through an
    # OpenAI-compatible gateway instead, in which case llm_api_key is the gateway's key.
    llm_base_url: str = "https://genailab.tcs.in"
    llm_api_key: str = ""
    # Gateways often present a self-signed / TLS-inspected certificate. False mirrors the
    # httpx.Client(verify=False) used in the reference sample. Set True for public providers.
    llm_verify_ssl: bool = False

    # Model strings use litellm's "<provider>/<model>" format. For an OpenAI-compatible
    # gateway the prefix must be "openai/" -- everything after it is forwarded verbatim as
    # the model id (see llm.py for why this matters).
    #
    # Deliberate two-tier split: a strong model writes the answer, a cheaper/faster one
    # verifies it. Verification runs on every single question, so it dominates call volume
    # -- putting it on the smaller model is where the cost saving comes from.
    generation_model: str = "openai/genailab-maas-sonnet-4.6"
    grounding_model: str = "openai/genailab-maas-Haiku-4.5"
    # Faster gateway alternative if demo latency matters more than answer quality:
    #   generation_model = "openai/genailab-maas-gpt-4o"          (~0.9s)
    #   grounding_model  = "openai/azure/genailab-maas-gpt-4.1-nano" (~1.0s)
    # Native-provider examples (with llm_base_url=""):
    #   generation_model = "anthropic/claude-sonnet-5"
    #   generation_model = "openai/gpt-4o"

    # --- Embeddings --------------------------------------------------------------------
    # Local sentence-transformers by default: no API cost, works offline, and avoids
    # depending on the gateway for retrieval. Flip use_gateway_embeddings to route
    # embeddings through the gateway too (needed if the local model can't be downloaded).
    # NOTE: changing this changes vector dimensionality -- delete data/vectors.sqlite3 and
    # re-upload the documents afterwards.
    use_gateway_embeddings: bool = False
    embedding_model: str = "all-MiniLM-L6-v2"
    gateway_embedding_model: str = "openai/azure/genailab-maas-text-embedding-3-large"

    # Retrieval tuning
    chunk_target_tokens: int = 350
    chunk_overlap_tokens: int = 50
    top_k_dense: int = 8
    top_k_bm25: int = 8
    top_k_final: int = 5
    # Policy excerpts pulled per regulation clause during gap analysis. Too few and the
    # comparison misses a provision that exists further down the policy, which surfaces as
    # a false "gap" -- the worst failure mode here, since it invents a finding. Too many
    # roughly doubles latency for the whole run. 3 demonstrably produced false gaps; 6 was
    # slower without eliminating them (a multi-part regulation clause can still bury one of
    # its own requirements). 5 is the working compromise.
    gap_policy_matches_per_clause: int = 5
    hybrid_dense_weight: float = 0.6
    hybrid_bm25_weight: float = 0.4

    # Responsible AI thresholds
    low_confidence_threshold: float = 0.55

    max_history_turns: int = 6

    # Time-saving baseline: how long an auditor is assumed to spend locating and
    # reading the relevant clause by hand. This is an ASSUMPTION, not a measurement
    # -- it is surfaced through the API so the dashboard can label it as such, and
    # is the one number a pilot would calibrate against an observed baseline.
    manual_lookup_minutes: float = 6.0


settings = Settings()

DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
