"""One chat turn: check -> retrieve (filtered by permission) -> answer -> save + trace.

The search function is injected, so tests run without a DB. Order matters:
  1. chat_id must belong to the caller (else ChatNotFound -> 404, same as "does not exist")
  2. no ready document -> IndexNotReady -> 503, before any embedding / LLM call (case E-05)
  3. retrieve with the caller's AccessFilter: forbidden chunks never leave SQL
  4. answer_question verifies citations; LLM failure -> status "error" (case E-04)
  5. save question + answer + trace in one transaction; trace holds only the hits' ids
"""

from __future__ import annotations

import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from app.chat.repo import ChatRepo, TraceInfo
from app.permissions import Principal, to_access_filter
from rag_core.answer import ERROR_TEXT, AnswerResult, answer_question
from rag_core.interfaces import AccessFilter, LLMClient, RagCoreError
from rag_core.store import SearchHit

Search = Callable[[str, AccessFilter], Sequence[SearchHit]]
LLM_TIMEOUT_S = 30.0


class IndexNotReady(Exception):
    pass


class ChatNotFound(Exception):
    pass


@dataclass(frozen=True)
class TurnResult:
    chat_id: int
    message_id: int
    answer: AnswerResult
    latency_ms: int


def ask(
    user: Principal, question: str, chat_id: int | None, *,
    repo: ChatRepo, search: Search, llm: LLMClient, retrieval_mode: str,
) -> TurnResult:
    if chat_id is not None and repo.chat_owner(chat_id) != user.user_id:
        raise ChatNotFound  # someone else's chat looks exactly like a missing one
    if not repo.index_ready():
        raise IndexNotReady

    started = time.monotonic()
    hits: Sequence[SearchHit] = []
    error: str | None = None
    try:
        hits = search(question, to_access_filter(user))
        result = answer_question(question, hits, llm, timeout=LLM_TIMEOUT_S)
    except RagCoreError as exc:  # embedding outage: friendly error, never a guess
        error = type(exc).__name__
        result = AnswerResult("error", ERROR_TEXT, reason=error)

    latency_ms = int((time.monotonic() - started) * 1000)
    trace = TraceInfo(question, retrieval_mode, [h.chunk_id for h in hits], latency_ms, error)
    chat_id, msg_id = repo.save_turn(
        user_id=user.user_id, chat_id=chat_id, question=question, result=result, trace=trace
    )
    return TurnResult(chat_id, msg_id, result, latency_ms)
