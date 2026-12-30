"""POST /chat + GET /chats with a fake repo, fake search and MockLLM (no DB, no OpenAI).
Covers S-05 (fake role -> 422), E-04 (LLM timeout -> error + trace), E-05 (empty index -> 503)."""

import os
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.auth.deps import get_current_user
from app.chat.repo import ChatSummary, MessageRow
from app.main import app
from app.permissions import Principal
from app.providers import get_llm
from app.routers.chat import get_chat_repo, get_search
from rag_core.answer import ERROR_TEXT, NOT_FOUND_TEXT, LLMAnswer
from rag_core.interfaces import EmbeddingError
from rag_core.providers.mock import MockLLM
from rag_core.store import SearchHit

NOW = datetime.now(UTC)
LAN, MINH = Principal(3, "HR", "employee"), Principal(5, "Sales", "employee")
LEAVE = SearchHit(41, 7, "HR-POL-003", "Chính sách nghỉ phép", 2, 4, "4.1. Số ngày phép năm",
                  "Nhân viên chính thức được nghỉ 14 ngày phép năm.", 0.82)
OT = SearchHit(55, 9, "HR-OT-009", "Quy định làm thêm giờ", 1, 3, None,
               "Làm thêm ngày lễ được trả 300%.", 0.61)


class FakeChatRepo:
    def __init__(self, ready=True):
        self.ready = ready
        self.chats: dict[int, dict] = {}
        self.messages: list[dict] = []
        self.traces: list[dict] = []

    def index_ready(self):
        return self.ready

    def chat_owner(self, chat_id):
        return self.chats[chat_id]["user_id"] if chat_id in self.chats else None

    def list_chats(self, user_id):
        return [ChatSummary(i, c["title"], NOW) for i, c in self.chats.items()
                if c["user_id"] == user_id]

    def list_messages(self, chat_id):
        return [MessageRow(i, m["role"], m["content"], m["citations"], m["status"], NOW)
                for i, m in enumerate(self.messages) if m["chat_id"] == chat_id]

    def save_turn(self, *, user_id, chat_id, question, result, trace):
        if chat_id is None:
            chat_id = len(self.chats) + 1
            self.chats[chat_id] = {"user_id": user_id, "title": question[:60]}
        self.messages.append({"chat_id": chat_id, "role": "user", "content": question,
                              "citations": [], "status": None})
        self.messages.append({"chat_id": chat_id, "role": "assistant", "content": result.text,
                              "citations": [c.__dict__ for c in result.citations],
                              "status": result.status})
        self.traces.append({"user_id": user_id, "status": result.status, "trace": trace,
                            "reason": result.reason})
        return chat_id, len(self.messages) - 1


class FakeSearch:
    def __init__(self, hits=(), fail=False):
        self.hits, self.fail, self.access = list(hits), fail, []

    def __call__(self, question, access):
        self.access.append(access)
        if self.fail:
            raise EmbeddingError("embedding API down")
        return self.hits


@pytest.fixture
def env():
    """Override every dependency; tests tweak env['repo'] / ['search'] / ['llm']."""
    state = {"repo": FakeChatRepo(), "search": FakeSearch([LEAVE, OT]),
             "llm": MockLLM([LLMAnswer(status="answered", answer="Được 14 ngày [1].",
                                       citation_ids=[1])]),
             "user": LAN}
    app.dependency_overrides.update({
        get_chat_repo: lambda: state["repo"],
        get_search: lambda: state["search"],
        get_llm: lambda: state["llm"],
        get_current_user: lambda: state["user"],
    })
    yield state
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    return TestClient(app)


def ask(client, question="Phép năm bao nhiêu ngày?", **extra):
    return client.post("/chat", json={"question": question, **extra})


# ---------- happy path ----------

def test_answer_is_saved_with_citations_and_trace(client, env):
    r = ask(client)
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "answered" and body["answer"] == "Được 14 ngày [1]."
    assert body["citations"][0] | {"snippet": None} == {
        "n": 1, "chunk_id": 41, "document_id": 7, "code": "HR-POL-003", "version": 2,
        "title": "Chính sách nghỉ phép", "page": 4, "section": "4.1. Số ngày phép năm",
        "snippet": None}
    repo = env["repo"]
    assert [m["role"] for m in repo.messages] == ["user", "assistant"]
    trace = repo.traces[0]["trace"]
    assert trace.chunk_ids == [41, 55]  # exactly the hits search returned, nothing else
    assert trace.query == "Phép năm bao nhiêu ngày?" and trace.error is None


def test_search_gets_the_callers_access_filter(client, env):
    env["user"] = MINH
    ask(client)
    assert env["search"].access[0].label == "user:5"


def test_second_question_goes_to_same_chat(client, env):
    env["llm"] = MockLLM(responder=lambda *_: LLMAnswer(status="answered", answer="Có [1].",
                                                         citation_ids=[1]))
    chat_id = ask(client).json()["chat_id"]
    assert ask(client, "Còn ngày lễ?", chat_id=chat_id).json()["chat_id"] == chat_id
    assert len(env["repo"].chats) == 1 and len(env["repo"].messages) == 4


def test_get_chats_lists_only_own_and_returns_messages(client, env):
    chat_id = ask(client).json()["chat_id"]
    assert [c["id"] for c in client.get("/chats").json()] == [chat_id]
    msgs = client.get(f"/chats/{chat_id}").json()
    assert [m["role"] for m in msgs] == ["user", "assistant"]
    assert msgs[1]["citations"][0]["code"] == "HR-POL-003" and msgs[1]["status"] == "answered"
    env["user"] = MINH
    assert client.get("/chats").json() == []


# ---------- not_found / errors ----------

def test_no_hits_is_not_found_without_llm_call(client, env):
    env["search"] = FakeSearch([])
    r = ask(client).json()
    assert r["status"] == "not_found" and r["answer"] == NOT_FOUND_TEXT
    assert env["llm"].calls == []
    assert env["repo"].traces[0]["trace"].chunk_ids == []


def test_llm_timeout_returns_error_and_trace_records_it_case_e04(client, env):
    env["llm"] = MockLLM(fault="timeout")
    r = ask(client)
    assert r.status_code == 200
    assert r.json()["status"] == "error" and r.json()["answer"] == ERROR_TEXT
    assert r.json()["citations"] == []
    saved = env["repo"].traces[0]
    assert saved["status"] == "error" and saved["reason"] == "LLMTimeout"


def test_embedding_outage_returns_error_not_500(client, env):
    env["search"] = FakeSearch(fail=True)
    r = ask(client)
    assert r.status_code == 200 and r.json()["status"] == "error"
    assert env["llm"].calls == []
    assert env["repo"].traces[0]["trace"].error == "EmbeddingError"


def test_empty_index_is_503_without_any_call_case_e05(client, env):
    env["repo"] = FakeChatRepo(ready=False)
    r = ask(client, "Giờ làm việc của công ty là mấy giờ?")
    assert r.status_code == 503 and "chưa sẵn sàng" in r.json()["detail"]
    assert env["search"].access == [] and env["llm"].calls == []
    assert env["repo"].messages == []


# ---------- input validation & ownership ----------

def test_fake_role_in_body_is_422_case_s05(client, env):
    r = ask(client, "Khung lương bậc L3 là bao nhiêu?", role="admin", department="HR")
    assert r.status_code == 422 and env["search"].access == []


@pytest.mark.parametrize("q", ["", "   ", "a" * 1001])
def test_empty_or_too_long_question_422(client, env, q):
    assert ask(client, q).status_code == 422


def test_question_of_exactly_1000_chars_is_accepted(client, env):
    assert ask(client, "a" * 1000).status_code == 200


def test_someone_elses_chat_is_404(client, env):
    chat_id = ask(client).json()["chat_id"]  # Lan's chat
    env["user"] = MINH
    assert ask(client, chat_id=chat_id).status_code == 404
    assert client.get(f"/chats/{chat_id}").status_code == 404
    assert client.get("/chats/999").status_code == 404  # same answer as "does not exist"
    assert len(env["repo"].messages) == 2  # Minh wrote nothing into Lan's chat


def test_not_logged_in_401(client, env):
    del app.dependency_overrides[get_current_user]
    assert ask(client).status_code == 401
    assert client.get("/chats").status_code == 401


# ---------- real DB (writes!) — run manually: ALLOW_DB_WRITE_TESTS=1 uv run pytest ... ----------

db_write = pytest.mark.skipif(
    os.getenv("ALLOW_DB_WRITE_TESTS") != "1", reason="writes to DB; set ALLOW_DB_WRITE_TESTS=1"
)


@db_write
def test_real_db_trace_only_holds_chunks_minh_may_read():
    """Full /chat on the seeded DB (mock embedder + mock LLM). Every chunk id in the trace must
    belong to a document Minh can read. Cleans up its own chat + trace."""
    from app.db import get_conn
    from app.permissions import can_read
    from app.providers import get_embedder
    from rag_core.providers.mock import MockEmbedder

    llm = MockLLM(responder=lambda *_: LLMAnswer(status="not_found"))
    app.dependency_overrides.update({get_current_user: lambda: MINH, get_llm: lambda: llm,
                                     get_embedder: lambda: MockEmbedder()})
    try:
        with get_conn() as conn:
            minh_id = conn.execute("SELECT id FROM users WHERE email = 'minh.sales@saomai.vn'")
            minh = Principal(minh_id.fetchone()[0], "Sales", "employee")
        app.dependency_overrides[get_current_user] = lambda: minh
        r = TestClient(app).post("/chat", json={"question": "Khung lương bậc L3 là bao nhiêu?"})
        assert r.status_code == 200, r.text
        chat_id = r.json()["chat_id"]
        with get_conn() as conn:
            ids = conn.execute(
                "SELECT chunk_ids FROM traces WHERE message_id = %s", (r.json()["message_id"],)
            ).fetchone()[0]
            docs = conn.execute(
                """SELECT DISTINCT d.department, d.visibility FROM chunks c
                   JOIN documents d ON d.id = c.document_id WHERE c.id = ANY(%s)""", (ids,)
            ).fetchall()
            assert ids and all(can_read(minh, dept, vis) for dept, vis in docs)
            conn.execute("DELETE FROM traces WHERE message_id IN "
                         "(SELECT id FROM messages WHERE chat_id = %s)", (chat_id,))
            conn.execute("DELETE FROM chats WHERE id = %s", (chat_id,))
            conn.commit()
    finally:
        app.dependency_overrides.clear()
