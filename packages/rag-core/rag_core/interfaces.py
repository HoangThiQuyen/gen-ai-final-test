"""The 3 contracts between rag-core and any app that uses it.

- AccessFilter : "which documents may this caller see", as an SQL predicate.
                 REQUIRED by every search function. rag-core never decides permissions
                 itself and knows nothing about users, roles or departments.
- Embedder     : text -> vectors.
- LLMClient    : prompt -> validated structured output (a Pydantic model).

Swapping OpenAI for another provider = write a new class with the same methods.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Protocol, TypeVar, runtime_checkable

from pydantic import BaseModel

# Every rag-core SQL query aliases the documents table as `d`, so the app's predicate
# (e.g. "d.department = %(acl_dept)s") plugs straight into the WHERE clause.
DOC_ALIAS = "d"

T = TypeVar("T", bound=BaseModel)


# ---------- errors (apps map these to HTTP codes / answer_status) ----------

class RagCoreError(Exception):
    """Base class for errors raised by rag-core."""


class EmbeddingError(RagCoreError):
    """Embedding provider failed (network, quota, bad input)."""


class LLMError(RagCoreError):
    """LLM call failed or returned output that does not match the schema."""


class LLMTimeout(LLMError):
    """LLM did not answer within the timeout."""


# ---------- AccessFilter ----------

@dataclass(frozen=True)
class AccessFilter:
    """An SQL boolean expression over the documents table (alias `d`) + its parameters.

    Built by the APP from its own policy, e.g. backend/app/permissions.py.
    `label` is for traces/logs only (e.g. "user:3"); it never affects the query.
    """

    sql: str
    params: Mapping[str, object] = field(default_factory=dict)
    label: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.sql, str) or not self.sql.strip():
            raise ValueError("AccessFilter.sql must be a non-empty SQL expression")
        # Read-only copy: nobody can widen a filter after it was built.
        object.__setattr__(self, "params", MappingProxyType(dict(self.params)))

    @classmethod
    def unrestricted(cls, reason: str) -> AccessFilter:
        """See everything. Only for trusted offline jobs (e.g. an admin re-index script).
        Requires a written reason so it shows up in code review and traces."""
        if not reason.strip():
            raise ValueError("unrestricted() needs a reason")
        return cls(sql="TRUE", label=f"unrestricted:{reason}")


def require_access(access: object) -> AccessFilter:
    """First line of every search function. Missing/None/wrong type -> fail loudly,
    never silently search the whole corpus."""
    if not isinstance(access, AccessFilter):
        raise TypeError(
            f"an AccessFilter is required for every search, got {type(access).__name__}"
        )
    return access


# ---------- Embedder ----------

@runtime_checkable
class Embedder(Protocol):
    model: str
    dim: int

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        """One vector per input text, same order. Raises EmbeddingError on failure."""
        ...


# ---------- LLMClient ----------

@dataclass(frozen=True)
class LLMResult[T: BaseModel]:
    output: T
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0


@runtime_checkable
class LLMClient(Protocol):
    model: str

    def complete(
        self, *, system: str, user: str, schema: type[T], timeout: float = 30.0
    ) -> LLMResult[T]:
        """Ask the model and parse its answer into `schema`.
        Raises LLMTimeout / LLMError. Never returns unvalidated text."""
        ...
