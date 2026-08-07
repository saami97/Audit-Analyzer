"""Single entry point for every model call — chat completions and embeddings.

All model traffic goes through litellm. litellm speaks to a provider's native
API (Anthropic, OpenAI, Gemini, ...) *or* to any OpenAI-compatible gateway,
depending on config alone:

* Native provider  ->  model="anthropic/claude-sonnet-5", no base URL, key from env.
* Gateway          ->  model="openai/<model-id-the-gateway-expects>" plus
                       LLM_BASE_URL and LLM_API_KEY.

The "openai/" prefix on gateway models is load-bearing. litellm splits the
model string on the first "/" to pick a provider, so "openai/azure_ai/foo"
routes through the OpenAI-compatible client and forwards "azure_ai/foo" to
the endpoint untouched — which is what the gateway expects. Dropping the
prefix would make litellm claim the string for its native azure_ai handler
and send the wrong model id to the wrong place.
"""

import os
import threading
from typing import Optional

import litellm
import numpy as np

from .config import settings

_configured = False
_config_lock = threading.Lock()
_embedder_lock = threading.Lock()
_local_embedder = None

# Only consulted when no explicit LLM_API_KEY is set (i.e. talking to a provider
# directly rather than through a gateway). Lets us fail with a clear message
# instead of surfacing a raw auth error from deep inside litellm.
_PROVIDER_ENV_VARS = {
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "azure": "AZURE_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "vertex_ai": "GOOGLE_APPLICATION_CREDENTIALS",
    "groq": "GROQ_API_KEY",
    "mistral": "MISTRAL_API_KEY",
    "cohere": "COHERE_API_KEY",
    "bedrock": "AWS_ACCESS_KEY_ID",
}


def _configure() -> None:
    global _configured
    if _configured:
        return
    with _config_lock:
        if _configured:
            return
        # Corporate/hackathon gateways commonly sit behind a self-signed or
        # TLS-inspecting certificate. This is litellm's equivalent of the
        # httpx.Client(verify=False) used in the reference sample.
        litellm.ssl_verify = settings.llm_verify_ssl
        # Gateways don't always accept every OpenAI parameter; drop the ones
        # the target model doesn't advertise rather than failing the request.
        litellm.drop_params = True
        _configured = True


def _endpoint_kwargs() -> dict:
    """Base URL / key overrides, only when pointing at a gateway."""
    kwargs = {}
    if settings.llm_base_url:
        kwargs["api_base"] = settings.llm_base_url
    if settings.llm_api_key:
        kwargs["api_key"] = settings.llm_api_key
    return kwargs


def _provider_env_var(model: str) -> Optional[str]:
    provider = model.split("/", 1)[0] if "/" in model else "openai"
    return _PROVIDER_ENV_VARS.get(provider)


def has_credentials(model: str) -> bool:
    """True when this model can actually be called — used by /api/health."""
    if settings.llm_base_url:
        # Pointing at a gateway: only the gateway's own key counts. Letting litellm
        # fall back to a stray OPENAI_API_KEY in the environment just produces a
        # confusing 401 from the gateway about a key the user never set here.
        return bool(settings.llm_api_key)
    if settings.llm_api_key:
        return True
    env_var = _provider_env_var(model)
    return env_var is None or bool(os.environ.get(env_var))


def _require_credentials(model: str) -> None:
    if has_credentials(model):
        return
    if settings.llm_base_url:
        raise RuntimeError(
            f"LLM_API_KEY is not set. '{settings.llm_base_url}' needs a key - "
            "add LLM_API_KEY to the .env file at the project root."
        )
    raise RuntimeError(
        f"Model '{model}' requires {_provider_env_var(model)} to be set. "
        "Add it to the .env file at the project root."
    )


def complete_chat(model: str, messages: list[dict], max_tokens: int) -> str:
    """Run one chat completion and return the response text."""
    _configure()
    _require_credentials(model)
    try:
        resp = litellm.completion(
            model=model,
            messages=messages,
            max_tokens=max_tokens,
            **_endpoint_kwargs(),
        )
    except Exception as exc:
        raise RuntimeError(f"LLM call to '{model}' failed: {exc}") from exc
    return (resp.choices[0].message.content or "").strip()


def _get_local_embedder():
    global _local_embedder
    if _local_embedder is None:
        with _embedder_lock:
            if _local_embedder is None:
                from sentence_transformers import SentenceTransformer

                _local_embedder = SentenceTransformer(settings.embedding_model)
    return _local_embedder


def embed_texts(texts: list[str]) -> np.ndarray:
    """Embed a batch of texts as unit-length float32 vectors.

    Vectors are normalised either way so a plain dot product equals cosine
    similarity in retrieval.py.
    """
    if not texts:
        return np.zeros((0, 0), dtype=np.float32)

    if settings.use_gateway_embeddings:
        _configure()
        _require_credentials(settings.gateway_embedding_model)
        try:
            resp = litellm.embedding(
                model=settings.gateway_embedding_model,
                input=texts,
                **_endpoint_kwargs(),
            )
        except Exception as exc:
            raise RuntimeError(
                f"Embedding call to '{settings.gateway_embedding_model}' failed: {exc}"
            ) from exc
        vectors = np.array([item["embedding"] for item in resp.data], dtype=np.float32)
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        return vectors / np.clip(norms, 1e-12, None)

    return _get_local_embedder().encode(
        texts, normalize_embeddings=True, show_progress_bar=False
    ).astype(np.float32)


def embedding_backend_label() -> str:
    return settings.gateway_embedding_model if settings.use_gateway_embeddings else f"local:{settings.embedding_model}"
