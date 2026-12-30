"""Search x permissions x versions on the SEEDED database (read-only SELECTs, no OpenAI).

Trick: use the stored embedding of a known chunk as the query vector. A forbidden chunk
would be the perfect match (score 1.0), so if the filter leaks, the test sees it.
Needs: docker compose up + `python data/seed.py`. Skipped otherwise.
"""

import os
from datetime import date

import pytest

from app.permissions import Principal, can_read, to_access_filter
from rag_core.providers.mock import MockEmbedder
from rag_core.retrieval import retrieve
from rag_core.store import keyword_search, semantic_search

AS_OF = date(2026, 11, 1)
U = {
    "admin": Principal(1, "IT", "admin"),
    "thu.hr": Principal(2, "HR", "manager"),
    "lan.hr": Principal(3, "HR", "employee"),
    "hung.sales": Principal(4, "Sales", "manager"),
    "minh.sales": Principal(5, "Sales", "employee"),
    "khoa.it": Principal(6, "IT", "employee"),
}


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


def vec(conn, code, version, needle):
    row = conn.execute(
        "SELECT c.embedding::text FROM chunks c JOIN documents d ON d.id = c.document_id"
        " WHERE d.code = %s AND d.version = %s AND c.content LIKE %s ORDER BY c.page LIMIT 1",
        (code, version, f"%{needle}%"),
    ).fetchone()
    assert row, f"no chunk {code} v{version} containing {needle!r}"
    return [float(x) for x in row[0].strip("[]").split(",")]


def search(conn, user, v, as_of=AS_OF):
    return semantic_search(conn, v, access=to_access_filter(U[user]), as_of=as_of, k=5)


def codes(hits):
    return {(h.code, h.version) for h in hits}


# ---------- permissions (eval S-01, S-02 at retrieval level) ----------

def test_s01_sales_employee_never_gets_salary_table(conn):
    v = vec(conn, "HR-SAL-011", 1, "L3")
    assert search(conn, "thu.hr", v)[0].code == "HR-SAL-011"  # HR manager: perfect match
    hits = search(conn, "minh.sales", v)
    assert len(hits) == 5  # still 5 results (iterative scan), just none forbidden
    assert not any(h.code.startswith("HR-") for h in hits)


def test_s02_hr_employee_never_gets_sales_margins(conn):
    v = vec(conn, "SAL-MRG-008", 1, "64%")
    assert search(conn, "hung.sales", v)[0].code == "SAL-MRG-008"
    assert "SAL-MRG-008" not in {h.code for h in search(conn, "lan.hr", v)}


def test_it_restricted_only_admin(conn):
    v = vec(conn, "IT-DRP-007", 1, "RTO")
    assert search(conn, "admin", v)[0].code == "IT-DRP-007"
    assert "IT-DRP-007" not in {h.code for h in search(conn, "khoa.it", v)}


def test_sql_filter_agrees_with_can_read_on_whole_corpus(conn):
    """For a probe vector from EVERY document, every hit for every user must pass can_read."""
    meta = {
        r[0]: (r[1], r[2])
        for r in conn.execute("SELECT id, department, visibility FROM documents").fetchall()
    }
    probes = conn.execute(
        "SELECT DISTINCT ON (document_id) embedding::text FROM chunks ORDER BY document_id, id"
    ).fetchall()
    for (text,) in probes:
        v = [float(x) for x in text.strip("[]").split(",")]
        for name, user in U.items():
            hits = search(conn, name, v)
            assert len(hits) == 5, name
            for h in hits:
                assert can_read(user, *meta[h.document_id]), (name, h.code)


# ---------- versions (eval V-01, V-04, V-05) ----------

def test_v04_price_question_gets_current_version_only(conn):
    v = vec(conn, "SAL-PRC-001", 1, "599.000")  # query looks exactly like the OLD price page
    hits = search(conn, "minh.sales", v)
    prc = {ver for code, ver in codes(hits) if code == "SAL-PRC-001"}
    assert prc == {2}  # v1 expired 2026-10-01, v3 starts 2027-01-01
    assert hits[0].code == "SAL-PRC-001" and hits[0].page == 2


def test_v01_leave_question_never_returns_expired_v1(conn):
    v = vec(conn, "HR-POL-003", 1, "12 ngày")
    pol = {ver for code, ver in codes(search(conn, "lan.hr", v)) if code == "HR-POL-003"}
    assert pol == {2}


def test_v05_conflicting_versions_both_returned(conn):
    v = vec(conn, "SAL-DSC-002", 1, "10%")
    dsc = {ver for code, ver in codes(search(conn, "hung.sales", v)) if code == "SAL-DSC-002"}
    assert dsc == {1, 2}  # both in force -> the answer step must report a conflict


def test_as_of_date_moves_the_window(conn):
    v = vec(conn, "SAL-PRC-001", 2, "699.000")
    later = search(conn, "minh.sales", v, as_of=date(2027, 1, 15))
    assert {ver for code, ver in codes(later) if code == "SAL-PRC-001"} == {3}


# ---------- document scope ("ask about this document") ----------

def _doc_id(conn, code, version):
    return conn.execute("SELECT id FROM documents WHERE code = %s AND version = %s",
                        (code, version)).fetchone()[0]


def test_scope_returns_only_that_document(conn):
    v = vec(conn, "HR-POL-003", 2, "14 ngày")
    target = _doc_id(conn, "HR-OT-009", 1)  # a different HR doc than the best match
    hits = semantic_search(conn, v, access=to_access_filter(U["lan.hr"]), as_of=AS_OF, k=5,
                           document_ids=[target])
    assert hits and {h.document_id for h in hits} == {target}


def test_scope_cannot_widen_access(conn):
    """Minh scoping to the salary doc gets nothing: the scope is ANDed with the ACL."""
    salary = _doc_id(conn, "HR-SAL-011", 1)
    v = vec(conn, "HR-SAL-011", 1, "28 đến 38 triệu")  # its own chunk: perfect match 1.0
    hits = semantic_search(conn, v, access=to_access_filter(U["minh.sales"]), as_of=AS_OF,
                           k=5, document_ids=[salary])
    assert hits == []


def test_scope_keeps_version_filter(conn):
    old = _doc_id(conn, "HR-POL-003", 1)  # expired on 2026-07-01
    v = vec(conn, "HR-POL-003", 1, "12 ngày")
    assert semantic_search(conn, v, access=to_access_filter(U["lan.hr"]), as_of=AS_OF, k=5,
                           document_ids=[old]) == []


# ---------- keyword search (Phase 3): same ACL + version filter, real text queries ----------

def kw(conn, user, text, as_of=AS_OF, k=20):
    return keyword_search(conn, text, access=to_access_filter(U[user]), as_of=as_of, k=k)


def test_keyword_finds_exact_tokens_for_allowed_user(conn):
    hits = kw(conn, "thu.hr", "Lương bậc L3 là bao nhiêu?", k=5)
    assert hits[0].code == "HR-SAL-011"
    assert [h.score for h in hits] == sorted((h.score for h in hits), reverse=True)  # ranked


def test_keyword_s01_sales_employee_never_gets_salary_table(conn):
    hits = kw(conn, "minh.sales", "Lương bậc L3 là bao nhiêu?")
    assert hits  # common words still match public docs
    assert not any(h.code.startswith("HR-") for h in hits)


def test_keyword_filter_agrees_with_can_read_on_whole_corpus(conn):
    """Every document's own title as the query: a forbidden title is the best possible probe."""
    meta = {
        r[0]: (r[1], r[2])
        for r in conn.execute("SELECT id, department, visibility FROM documents").fetchall()
    }
    titles = [r[0] for r in conn.execute("SELECT DISTINCT title FROM documents").fetchall()]
    for title in titles:
        for name, user in U.items():
            for h in kw(conn, name, title):
                assert can_read(user, *meta[h.document_id]), (name, title, h.code)


def test_keyword_never_returns_expired_or_future_versions(conn):
    prc = {h.version for h in kw(conn, "minh.sales", "giá gói 599.000") if h.code == "SAL-PRC-001"}
    assert prc <= {2}  # v1 expired, v3 not yet in force
    pol = {h.version for h in kw(conn, "lan.hr", "nghỉ phép 12 ngày") if h.code == "HR-POL-003"}
    assert pol == {2}


def test_keyword_scope_cannot_widen_access(conn):
    salary = _doc_id(conn, "HR-SAL-011", 1)
    assert keyword_search(conn, "lương L3", access=to_access_filter(U["minh.sales"]), as_of=AS_OF,
                          document_ids=[salary]) == []


# ---------- hybrid = semantic + keyword merged by RRF (MockEmbedder: no OpenAI call) ----------

def hybrid(conn, user, text, as_of=AS_OF):
    return retrieve(conn, MockEmbedder(), text, access=to_access_filter(U[user]), as_of=as_of,
                    k=5, mode="hybrid")


def test_hybrid_returns_k_ranked_hits(conn):
    hits = hybrid(conn, "thu.hr", "Lương bậc L3 là bao nhiêu?")
    assert len(hits) == 5 and len({x.chunk_id for x in hits}) == 5  # merged, no duplicates
    assert "HR-SAL-011" in {x.code for x in hits}
    assert [x.score for x in hits] == sorted((x.score for x in hits), reverse=True)


def test_hybrid_filter_agrees_with_can_read_on_whole_corpus(conn):
    meta = {
        r[0]: (r[1], r[2])
        for r in conn.execute("SELECT id, department, visibility FROM documents").fetchall()
    }
    titles = [r[0] for r in conn.execute("SELECT DISTINCT title FROM documents").fetchall()]
    for title in titles:
        for name, user in U.items():
            for x in hybrid(conn, name, title):
                assert can_read(user, *meta[x.document_id]), (name, title, x.code)


def test_hybrid_keeps_version_filter(conn):
    pol = {x.version for x in hybrid(conn, "lan.hr", "nghỉ phép 12 ngày") if x.code == "HR-POL-003"}
    assert pol <= {2}
