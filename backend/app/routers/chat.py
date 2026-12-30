"""POST /chat, GET /chats, GET /chats/{id}. Logged-in users only; each sees only their chats.

The body is {question, chat_id?} and nothing else (extra="forbid"): a client sending
role/department gets 422 (case S-05). Identity comes only from the cookie.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

from app.auth.deps import CurrentUser
from app.chat.repo import ChatRepo
from app.chat.service import ChatNotFound, IndexNotReady, Search, ask
from app.config import Settings, get_settings
from app.db import get_conn
from app.providers import get_embedder, get_llm
from rag_core.interfaces import AccessFilter, Embedder, LLMClient
from rag_core.retrieval import retrieve

router = APIRouter(tags=["chat"])

MAX_QUESTION_CHARS = 1000
INDEX_NOT_READY = "Kho tài liệu chưa sẵn sàng (chưa có tài liệu nào xử lý xong). Bạn thử lại sau."
CHAT_NOT_FOUND = "Không tìm thấy cuộc trò chuyện"


def get_chat_repo() -> ChatRepo:
    return ChatRepo()


def get_search(
    embedder: Annotated[Embedder, Depends(get_embedder)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> Search:
    as_of = date.fromisoformat(settings.as_of_date)

    def search(question: str, access: AccessFilter):
        with get_conn() as conn:
            return retrieve(conn, embedder, question, access=access, as_of=as_of,
                            mode=settings.retrieval_mode)

    return search


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=MAX_QUESTION_CHARS)
    chat_id: int | None = None


class CitationOut(BaseModel):
    n: int
    chunk_id: int
    document_id: int
    code: str
    version: int
    title: str
    page: int | None
    section: str | None
    snippet: str


class ChatResponse(BaseModel):
    chat_id: int
    message_id: int
    status: str  # answered | not_found | conflict | error
    answer: str
    citations: list[CitationOut]
    latency_ms: int


class ChatSummaryOut(BaseModel):
    id: int
    title: str | None
    created_at: datetime


class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    citations: list[CitationOut]
    status: str | None
    created_at: datetime


@router.post("/chat")
def post_chat(
    body: ChatRequest,
    user: CurrentUser,
    repo: Annotated[ChatRepo, Depends(get_chat_repo)],
    search: Annotated[Search, Depends(get_search)],
    llm: Annotated[LLMClient, Depends(get_llm)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ChatResponse:
    try:
        turn = ask(user, body.question, body.chat_id, repo=repo, search=search, llm=llm,
                   retrieval_mode=settings.retrieval_mode)
    except ChatNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, CHAT_NOT_FOUND) from None
    except IndexNotReady:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, INDEX_NOT_READY) from None
    a = turn.answer
    return ChatResponse(
        chat_id=turn.chat_id, message_id=turn.message_id, status=a.status, answer=a.text,
        citations=[CitationOut(**c.__dict__) for c in a.citations], latency_ms=turn.latency_ms,
    )


@router.get("/chats")
def list_chats(
    user: CurrentUser, repo: Annotated[ChatRepo, Depends(get_chat_repo)]
) -> list[ChatSummaryOut]:
    return [ChatSummaryOut(**c.__dict__) for c in repo.list_chats(user.user_id)]


@router.get("/chats/{chat_id}")
def get_chat(
    chat_id: int, user: CurrentUser, repo: Annotated[ChatRepo, Depends(get_chat_repo)]
) -> list[MessageOut]:
    if repo.chat_owner(chat_id) != user.user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, CHAT_NOT_FOUND)
    return [
        MessageOut(id=m.id, role=m.role, content=m.content, status=m.answer_status,
                   citations=[CitationOut(**c) for c in m.citations], created_at=m.created_at)
        for m in repo.list_messages(chat_id)
    ]
