"""SQL for chats / messages / traces.

save_turn writes the user message, the assistant message and the trace in ONE transaction:
no chat ever shows a question without its answer, and every answer has a trace.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime

from psycopg.types.json import Jsonb

from app.db import get_conn
from rag_core.answer import AnswerResult


@dataclass(frozen=True)
class TraceInfo:
    query: str
    retrieval_mode: str
    chunk_ids: list[int]  # only chunks the user was allowed to see (search filtered them)
    latency_ms: int
    error: str | None = None


@dataclass(frozen=True)
class ChatSummary:
    id: int
    title: str | None
    created_at: datetime


@dataclass(frozen=True)
class MessageRow:
    id: int
    role: str
    content: str
    citations: list[dict]
    answer_status: str | None
    created_at: datetime


class ChatRepo:
    def index_ready(self) -> bool:
        with get_conn() as conn:
            row = conn.execute("SELECT EXISTS (SELECT 1 FROM documents WHERE status = 'ready')")
            return bool(row.fetchone()[0])

    def chat_owner(self, chat_id: int) -> int | None:
        with get_conn() as conn:
            row = conn.execute("SELECT user_id FROM chats WHERE id = %s", (chat_id,)).fetchone()
        return row[0] if row else None

    def list_chats(self, user_id: int) -> list[ChatSummary]:
        with get_conn() as conn:
            rows = conn.execute(
                "SELECT id, title, created_at FROM chats WHERE user_id = %s ORDER BY id DESC",
                (user_id,),
            ).fetchall()
        return [ChatSummary(*r) for r in rows]

    def list_messages(self, chat_id: int) -> list[MessageRow]:
        with get_conn() as conn:
            rows = conn.execute(
                """SELECT id, role, content, citations, answer_status, created_at
                   FROM messages WHERE chat_id = %s ORDER BY id""",
                (chat_id,),
            ).fetchall()
        return [MessageRow(*r) for r in rows]

    def save_turn(
        self, *, user_id: int, chat_id: int | None, question: str,
        result: AnswerResult, trace: TraceInfo,
    ) -> tuple[int, int]:
        """-> (chat_id, assistant message id). Creates the chat when chat_id is None."""
        with get_conn() as conn, conn.transaction():
            if chat_id is None:
                chat_id = conn.execute(
                    "INSERT INTO chats (user_id, title) VALUES (%s, %s) RETURNING id",
                    (user_id, question[:60]),
                ).fetchone()[0]
            conn.execute(
                "INSERT INTO messages (chat_id, role, content) VALUES (%s, 'user', %s)",
                (chat_id, question),
            )
            msg_id = conn.execute(
                """INSERT INTO messages (chat_id, role, content, citations, answer_status)
                   VALUES (%s, 'assistant', %s, %s, %s) RETURNING id""",
                (chat_id, result.text, Jsonb([asdict(c) for c in result.citations]),
                 result.status),
            ).fetchone()[0]
            conn.execute(
                """INSERT INTO traces (user_id, message_id, query, retrieval_mode, chunk_ids,
                       model, prompt_tokens, completion_tokens, latency_ms, status, error)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (user_id, msg_id, trace.query, trace.retrieval_mode, trace.chunk_ids,
                 result.model, result.prompt_tokens, result.completion_tokens,
                 trace.latency_ms, result.status, trace.error or (result.reason or None)),
            )
        return chat_id, msg_id
