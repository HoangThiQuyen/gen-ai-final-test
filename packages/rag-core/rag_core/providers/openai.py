"""OpenAI providers. All OpenAI exceptions are translated to rag-core errors, so the app
never imports `openai` and can switch provider without touching its error handling."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import openai

from rag_core.interfaces import EmbeddingError, LLMError, LLMResult, LLMTimeout, T


class OpenAIEmbedder:
    def __init__(
        self,
        api_key: str = "",
        model: str = "text-embedding-3-small",
        dim: int = 1536,
        batch_size: int = 96,
        client: Any = None,  # inject a fake in tests
    ) -> None:
        self.model, self.dim, self.batch_size = model, dim, batch_size
        self._client = client or openai.OpenAI(api_key=api_key, max_retries=2)

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        out: list[list[float]] = []
        for i in range(0, len(texts), self.batch_size):  # batches = fewer HTTP calls
            batch = list(texts[i : i + self.batch_size])
            try:
                resp = self._client.embeddings.create(model=self.model, input=batch)
            except openai.OpenAIError as exc:
                raise EmbeddingError(f"embedding failed: {type(exc).__name__}") from exc
            vectors = [d.embedding for d in sorted(resp.data, key=lambda d: d.index)]
            if len(vectors) != len(batch) or any(len(v) != self.dim for v in vectors):
                raise EmbeddingError("embedding response has wrong size")
            out.extend(vectors)
        return out


class OpenAILLM:
    def __init__(
        self,
        api_key: str = "",
        model: str = "gpt-6.1-terra",
        reasoning_effort: str | None = "low",  # keep cost/latency low (plan: none/low)
        client: Any = None,
    ) -> None:
        self.model, self.reasoning_effort = model, reasoning_effort
        self._client = client or openai.OpenAI(api_key=api_key, max_retries=1)

    def complete(
        self, *, system: str, user: str, schema: type[T], timeout: float = 30.0
    ) -> LLMResult[T]:
        kwargs: dict[str, Any] = {
            "model": self.model,
            "instructions": system,
            "input": user,
            "text_format": schema,  # structured output: the SDK validates into `schema`
            "timeout": timeout,
        }
        if self.reasoning_effort:
            kwargs["reasoning"] = {"effort": self.reasoning_effort}
        try:
            resp = self._client.responses.parse(**kwargs)
        except openai.APITimeoutError as exc:
            raise LLMTimeout(f"LLM timed out after {timeout}s") from exc
        except openai.OpenAIError as exc:
            raise LLMError(f"LLM call failed: {type(exc).__name__}") from exc
        parsed = getattr(resp, "output_parsed", None)
        if not isinstance(parsed, schema):
            raise LLMError("LLM output did not match the schema")
        usage = getattr(resp, "usage", None)
        return LLMResult(
            output=parsed,
            model=getattr(resp, "model", self.model),
            prompt_tokens=getattr(usage, "input_tokens", 0) or 0,
            completion_tokens=getattr(usage, "output_tokens", 0) or 0,
        )
