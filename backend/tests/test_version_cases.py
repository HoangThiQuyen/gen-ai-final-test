"""Version cases on the REAL database: update a policy -> asking again gets the new version;
delete a document -> asking again finds none of its old text.

WRITES to the DB (throwaway codes TEST-VER-901/902, removed in `finally`). Run manually:
    ALLOW_DB_WRITE_TESTS=1 uv run pytest backend/tests/test_version_cases.py -v
Mock embedder, no OpenAI. Goes through the same code as the app: insert -> process_document
(supersede=True closes the old version) -> retrieve with the version filter.
"""

import os
from datetime import date

import pytest

from app.permissions import Principal, to_access_filter
from rag_core.providers.mock import MockEmbedder
from rag_core.retrieval import retrieve

pytestmark = pytest.mark.skipif(
    os.getenv("ALLOW_DB_WRITE_TESTS") != "1", reason="writes to DB; set ALLOW_DB_WRITE_TESTS=1"
)

AS_OF = date(2026, 11, 1)
KHOA = Principal(6, "IT", "employee")  # reads IT department documents
QUESTION = "Mức phụ cấp thử nghiệm zeta cho mỗi ngày là bao nhiêu?"
OLD, NEW = "111.111 đồng", "222.222 đồng"


def policy(amount: str) -> str:
    return (f"# Phụ cấp thử nghiệm zeta\n\n## 1. Mức phụ cấp\n\n"
            f"Mức phụ cấp thử nghiệm zeta là {amount} cho mỗi ngày làm việc tại văn phòng.\n")


@pytest.fixture
def env(tmp_path):
    """Repos + a helper that inserts and ingests one version. Deletes its codes afterwards."""
    from app.db import get_conn
    from app.documents.admin_repo import AdminDocsRepo, NewDocument
    from app.documents.repo import DocumentRepo
    from app.documents.service import process_document

    repo, ingest, emb = AdminDocsRepo(), DocumentRepo(), MockEmbedder()
    with get_conn() as conn:
        admin_id = conn.execute("SELECT id FROM users WHERE role = 'admin' LIMIT 1").fetchone()[0]

    def add(code: str, version: int, start: date, amount: str) -> int:
        name = f"{code}_v{version}.md"
        (tmp_path / name).write_text(policy(amount), encoding="utf-8")
        doc_id = repo.insert_document(NewDocument(
            code, "Phụ cấp thử nghiệm zeta", "IT", "department", start, None, name,
            "text/markdown", admin_id, version=version))
        status = process_document(doc_id, ingest, emb, tmp_path, supersede=version > 1)
        assert status == "ready"
        return doc_id

    def ask(as_of: date = AS_OF, mode: str = "semantic") -> str:
        """All text the LLM would receive for QUESTION, as Khoa (whole corpus, no scope)."""
        with get_conn() as conn:
            hits = retrieve(conn, emb, QUESTION, access=to_access_filter(KHOA), as_of=as_of,
                            k=5, mode=mode)
        return "\n".join(h.content for h in hits)

    try:
        yield repo, add, ask
    finally:
        with get_conn() as conn:
            conn.execute("DELETE FROM documents WHERE code LIKE 'TEST-VER-90%'")  # chunks cascade
            conn.commit()


@pytest.mark.parametrize("mode", ["semantic", "hybrid"])
def test_update_policy_then_ask_again_gets_new_version(env, mode):
    repo, add, ask = env
    v1 = add("TEST-VER-901", 1, date(2026, 1, 1), OLD)
    assert OLD in ask(mode=mode)  # before the update: the only version answers

    add("TEST-VER-901", 2, date(2026, 10, 1), NEW)
    now = ask(mode=mode)
    assert NEW in now and OLD not in now  # after: only the new figure reaches the LLM
    assert repo.get_document(v1).effective_to == date(2026, 10, 1)  # v1 closed, not deleted
    before = ask(as_of=date(2026, 9, 1), mode=mode)  # history still works on an earlier date
    assert OLD in before and NEW not in before


@pytest.mark.parametrize("mode", ["semantic", "hybrid"])
def test_delete_document_then_ask_again_finds_nothing_of_it(env, mode):
    repo, add, ask = env
    doc_id = add("TEST-VER-902", 1, date(2026, 1, 1), OLD)
    assert OLD in ask(mode=mode)

    repo.delete_document(doc_id)  # the same call DELETE /admin/documents/{id} makes
    assert repo.get_document(doc_id) is None
    assert OLD not in ask(mode=mode)
