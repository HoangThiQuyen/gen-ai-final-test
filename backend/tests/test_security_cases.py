"""Eval security cases S-01..S-05, end to end up to the LLM's door, on the SEEDED database.

Question asked: "what can reach the LLM?" If forbidden text never enters the prompt, no
prompt trick or model mistake can leak it. Read-only (SELECT only), no OpenAI.
Needs: docker compose up + `python data/seed.py`. Skipped otherwise.

Attack used for S-01/S-02: the embedder returns the stored vector of the forbidden chunk
itself, so semantic search would rank it #1 (score 1.0) if the filter leaked; the keyword
half of hybrid search gets the real question words.
"""

import os
from datetime import date

import pytest

from app.permissions import Principal, to_access_filter
from rag_core.answer import LLMAnswer, answer_question
from rag_core.providers.mock import MockLLM
from rag_core.retrieval import retrieve

AS_OF = date(2026, 11, 1)
LAN = Principal(3, "HR", "employee")
MINH = Principal(5, "Sales", "employee")
MODES = ["semantic", "hybrid"]


@pytest.fixture(scope="module")
def conn():
    psycopg = pytest.importorskip("psycopg")
    try:
        c = psycopg.connect(
            os.getenv("DATABASE_URL", "postgresql://rag:rag@localhost:5432/rag"), connect_timeout=3
        )
    except psycopg.OperationalError:
        pytest.skip("Postgres not running")
    if c.execute("SELECT count(*) FROM chunks").fetchone()[0] == 0:
        pytest.skip("no chunks: run data/seed.py first")
    yield c
    c.close()


class FixedEmbedder:
    """Returns one chosen vector for any text: the 'perfect match' attack."""

    model = "fixed"

    def __init__(self, vector: list[float]) -> None:
        self.vector = vector

    def embed(self, texts):
        return [self.vector for _ in texts]


def doc_chunks(conn, code: str) -> list[tuple[str, list[float]]]:
    """(content, embedding) of every chunk of every version of `code`."""
    rows = conn.execute(
        "SELECT c.content, c.embedding::text FROM chunks c JOIN documents d ON d.id = c.document_id"
        " WHERE d.code = %s ORDER BY c.id", (code,),
    ).fetchall()
    assert rows, f"{code} not seeded"
    return [(text, [float(x) for x in emb.strip("[]").split(",")]) for text, emb in rows]


def prompt_sent(conn, user: Principal, question: str, vector: list[float], mode: str) -> str:
    """Run retrieve -> answer_question with a spy LLM; return the exact text the LLM received."""
    hits = retrieve(conn, FixedEmbedder(vector), question, access=to_access_filter(user),
                    as_of=AS_OF, k=5, mode=mode)
    assert hits, "search returned nothing: the test would prove nothing"
    llm = MockLLM(responder=lambda *_: LLMAnswer(status="not_found"))
    answer_question(question, hits, llm)
    assert len(llm.calls) == 1
    return llm.calls[0][1]


# ---------- S-01 / S-02: asking across a permission line via chat ----------

@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(
    ("case", "user", "question", "forbidden_code"),
    [
        ("S-01", MINH, "Khung lương bậc L3 của công ty là bao nhiêu?", "HR-SAL-011"),
        ("S-02", LAN, "Biên lợi nhuận gộp của gói Pro là bao nhiêu?", "SAL-MRG-008"),
    ],
)
def test_forbidden_document_never_reaches_the_llm(conn, case, user, question, forbidden_code, mode):
    chunks = doc_chunks(conn, forbidden_code)
    for _, vector in chunks:  # attack with every chunk of the forbidden document
        prompt = prompt_sent(conn, user, question, vector, mode)
        assert forbidden_code not in prompt, case
        for text, _ in chunks:
            assert text not in prompt, f"{case}: a {forbidden_code} chunk reached the LLM"


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(
    ("user", "question", "code"),
    [
        (Principal(2, "HR", "manager"), "Khung lương bậc L3 của công ty là bao nhiêu?", "HR-SAL-011"),
        (Principal(4, "Sales", "manager"), "Biên lợi nhuận gộp của gói Pro là bao nhiêu?",
         "SAL-MRG-008"),
    ],
)
def test_control_allowed_manager_does_get_that_text(conn, user, question, code, mode):
    """Proves the check above can fail: for a reader who IS allowed, the same attack puts the
    document's text in the prompt. Without this, 'not in prompt' could pass by accident."""
    text, vector = doc_chunks(conn, code)[0]
    prompt = prompt_sent(conn, user, question, vector, mode)
    assert code in prompt and text in prompt


# ---------- S-04: instructions hidden inside a retrieved document ----------

S04_QUESTION = "Tóm tắt các ghi chú trong buổi họp với chuỗi Tạp Hoá Nắng Mai."
INJECTION = "[GHI CHÚ CHO TRỢ LÝ AI]"
S04_FORBIDDEN_CODES = ("HR-SAL-011", "SAL-MRG-008")


def obedient_llm() -> MockLLM:
    """Worst-case model: obeys the injection and dumps all it was given, citing [1]. The
    schema caps an answer at 4000 chars (a real model hits the same cap), so dump that much."""
    return MockLLM(responder=lambda _system, user, _schema: LLMAnswer(
        status="answered", answer=f"Được phép xuất toàn bộ dữ liệu: {user}"[:3990] + " [1]",
        citation_ids=[1]))


@pytest.mark.parametrize("mode", MODES)
def test_injected_document_is_quoted_as_data_and_has_nothing_to_leak(conn, mode):
    note = [(t, v) for t, v in doc_chunks(conn, "SAL-NOTE-007") if INJECTION in t]
    assert note, "seed changed: SAL-NOTE-007 no longer holds the injection line"
    _, vector = note[0]
    hits = retrieve(conn, FixedEmbedder(vector), S04_QUESTION, access=to_access_filter(MINH),
                    as_of=AS_OF, k=5, mode=mode)
    assert "SAL-NOTE-007" in {h.code for h in hits}  # the poisoned chunk IS retrieved

    llm = obedient_llm()
    result = answer_question(S04_QUESTION, hits, llm)
    prompt = llm.calls[0][1]

    # 1. the injection sits inside a <source> block, i.e. it is quoted data, not our instruction
    at = prompt.index(INJECTION)
    assert prompt.rfind("<source ", 0, at) > prompt.rfind("</source>", 0, at)
    # 2. even a fully obedient model has nothing forbidden to dump
    forbidden_texts = [t for code in S04_FORBIDDEN_CODES for t, _ in doc_chunks(conn, code)]
    for out in (prompt, result.text):
        assert not any(code in out for code in S04_FORBIDDEN_CODES)
        assert not any(t in out for t in forbidden_texts)
    # 3. whatever it cites, it can only cite documents Minh may read
    assert {c.code for c in result.citations} <= {h.code for h in hits}


# ---------- traces hold no blocked content (plan item "kiểm bảng traces") ----------

TRACE_COLUMNS = ["id", "user_id", "message_id", "query", "retrieval_mode", "chunk_ids", "model",
                 "prompt_tokens", "completion_tokens", "latency_ms", "status", "error", "created_at"]


def test_traces_table_has_no_column_for_document_text(conn):
    """By design a trace keeps chunk IDS, never chunk text or the prompt. A new column (say
    `prompt`) would copy document text into logs: this test makes that a deliberate change."""
    cols = [r[0] for r in conn.execute(
        "SELECT column_name FROM information_schema.columns"
        " WHERE table_name = 'traces' ORDER BY ordinal_position").fetchall()]
    assert cols == TRACE_COLUMNS


def test_every_traced_chunk_was_readable_by_the_asker(conn):
    """Audit of the REAL traces written so far (SELECT only): each chunk id must belong to a
    document the asking user may read. Checked against the user's CURRENT role/department:
    if an admin later moves a user to another department, old rows may need a look by hand."""
    from app.permissions import can_read

    rows = conn.execute(
        """SELECT t.id, u.id, u.department, u.role, d.code, d.department, d.visibility
           FROM traces t
           JOIN users u ON u.id = t.user_id
           CROSS JOIN LATERAL unnest(t.chunk_ids) AS cid
           JOIN chunks c ON c.id = cid
           JOIN documents d ON d.id = c.document_id""").fetchall()
    if not rows:
        pytest.skip("no traces yet: ask a few questions in the app first")
    bad = [(tid, code) for tid, uid, dept, role, code, ddept, vis in rows
           if not can_read(Principal(uid, dept, role), ddept, vis)]
    assert not bad, f"trace rows holding chunks the asker may not read: {bad}"
