"""Pick real or mock providers from settings. Routes depend on these, so tests can override."""

from functools import lru_cache

from app.config import get_settings
from rag_core.interfaces import Embedder, LLMClient
from rag_core.providers.mock import MockEmbedder, MockLLM
from rag_core.providers.openai import OpenAIEmbedder, OpenAILLM


@lru_cache
def get_embedder() -> Embedder:
    s = get_settings()
    if s.llm_mode == "mock":
        return MockEmbedder()
    return OpenAIEmbedder(api_key=s.openai_api_key, model=s.embedding_model)


@lru_cache
def get_llm() -> LLMClient:
    """LLM_MODEL decides the model: gpt-6-luna while developing, gpt-6.1-terra for eval/demo."""
    s = get_settings()
    if s.llm_mode == "mock":
        return MockLLM()
    return OpenAILLM(api_key=s.openai_api_key, model=s.llm_model)
