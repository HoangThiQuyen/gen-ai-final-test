"""Offline providers: no network, no cost, deterministic. Used by tests, LLM_MODE=mock,
and to simulate failures (eval cases E-03 embedding error, E-04 LLM timeout)."""

from __future__ import annotations

import hashlib
import math
import re
from collections import deque
from collections.abc import Callable, Sequence
from typing import Literal

from pydantic import BaseModel

from rag_core.interfaces import EmbeddingError, LLMError, LLMResult, LLMTimeout, T

_WORD = re.compile(r"\w+", re.UNICODE)


class MockEmbedder:
    """Hashed bag-of-words: texts sharing words get similar vectors, so mock search
    still behaves like a (lexical) search. Same text -> same vector, every run."""

    model = "mock-embedding"

    def __init__(self, dim: int = 1536, fail: bool = False) -> None:
        self.dim = dim
        self.fail = fail  # True -> simulate provider outage
        self.calls = 0

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        self.calls += 1
        if self.fail:
            raise EmbeddingError("mock embedding provider is down")
        return [self._one(t) for t in texts]

    def _one(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        for word in _WORD.findall(text.lower()):
            h = int.from_bytes(hashlib.blake2b(word.encode(), digest_size=8).digest(), "big")
            vec[h % self.dim] += 1.0
        norm = math.sqrt(sum(x * x for x in vec)) or 1.0
        return [x / norm for x in vec]


Responder = Callable[[str, str, type[BaseModel]], BaseModel]


class MockLLM:
    """Returns pre-programmed answers.

    MockLLM(responses=[Answer(...), ...])  -> pops one per call
    MockLLM(responder=fn)                  -> fn(system, user, schema) builds the answer
    MockLLM(fault="timeout" | "error")     -> raises, to test error handling
    `calls` keeps every (system, user) so tests can assert what reached the LLM.
    """

    model = "mock-llm"

    def __init__(
        self,
        responses: Sequence[BaseModel] = (),
        responder: Responder | None = None,
        fault: Literal["timeout", "error"] | None = None,
    ) -> None:
        self._queue: deque[BaseModel] = deque(responses)
        self._responder = responder
        self.fault = fault
        self.calls: list[tuple[str, str]] = []

    def complete(
        self, *, system: str, user: str, schema: type[T], timeout: float = 30.0
    ) -> LLMResult[T]:
        self.calls.append((system, user))
        if self.fault == "timeout":
            raise LLMTimeout(f"mock LLM timed out after {timeout}s")
        if self.fault == "error":
            raise LLMError("mock LLM failed")
        if self._queue:
            out = self._queue.popleft()
        elif self._responder:
            out = self._responder(system, user, schema)
        else:
            raise LLMError("MockLLM has no response programmed")
        if not isinstance(out, schema):
            raise LLMError(f"mock response is {type(out).__name__}, expected {schema.__name__}")
        return LLMResult(output=out, model=self.model, prompt_tokens=len(user) // 4)
