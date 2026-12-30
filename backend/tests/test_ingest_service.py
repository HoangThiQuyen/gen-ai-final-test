"""Ingest status flow with a fake repo (no DB). Covers eval cases E-01, E-02, E-03."""

import os
import shutil
from pathlib import Path

import pytest

from app.documents.repo import IngestTarget
from app.documents.service import (
    EMBEDDING_FAILED,
    INGEST_MESSAGES,
    UNKNOWN_FAILED,
    process_document,
)
from rag_core.providers.mock import MockEmbedder

REPO_ROOT = Path(__file__).resolve().parents[2]


class FakeRepo:
    def __init__(self, file_path: str, crash_on_save: bool = False):
        self.target = IngestTarget(1, "Tài liệu test", file_path)
        self.events: list[str] = []
        self.saved_chunks = 0
        self.error: str | None = None
        self.crash_on_save = crash_on_save

    def get_target(self, doc_id):
        return self.target if doc_id == 1 else None

    def mark_processing(self, doc_id):
        self.events.append("processing")

    def finish_ready(self, doc_id, prepared, supersede=False):
        if self.crash_on_save:
            raise RuntimeError("db connection lost")
        self.saved_chunks = len(prepared.chunks)
        self.events.append("ready")

    def mark_failed(self, doc_id, message):
        self.error = message
        self.events.append("failed")


def run(repo, embedder=None):
    return process_document(1, repo, embedder or MockEmbedder(), REPO_ROOT)


def test_good_file_becomes_ready_with_chunks():
    repo = FakeRepo("data/docs/HR-POL-003_v2.pdf")
    assert run(repo) == "ready"
    assert repo.events == ["processing", "ready"] and repo.saved_chunks > 0


@pytest.mark.parametrize(
    ("path", "code"),
    [
        ("data/broken/corrupt.pdf", "corrupt"),  # E-01
        ("data/broken/empty.txt", "empty"),  # E-02
        ("data/broken/unsupported.xlsx", "unsupported_format"),  # E-02
    ],
)
def test_broken_files_fail_with_friendly_message(path, code):
    repo = FakeRepo(path)
    assert run(repo) == "failed"
    assert repo.events == ["processing", "failed"]
    assert repo.error == INGEST_MESSAGES[code]
    assert repo.saved_chunks == 0


def test_embedding_outage_fails_without_saving_any_chunk():  # E-03
    repo = FakeRepo("data/docs/IT-BAK-005_v1.md")
    assert run(repo, MockEmbedder(fail=True)) == "failed"
    assert repo.error == EMBEDDING_FAILED
    assert "ready" not in repo.events and repo.saved_chunks == 0


def test_unexpected_crash_is_caught_and_hides_details():
    repo = FakeRepo("data/docs/IT-BAK-005_v1.md", crash_on_save=True)
    assert run(repo) == "failed"
    assert repo.error == UNKNOWN_FAILED
    assert "db connection" not in repo.error  # technical detail stays in logs


def test_missing_document_id():
    assert process_document(999, FakeRepo("x"), MockEmbedder(), REPO_ROOT) == "failed"


# ---------- real DB (writes!) — run manually: ALLOW_DB_WRITE_TESTS=1 uv run pytest ... ----------

db_write = pytest.mark.skipif(
    os.getenv("ALLOW_DB_WRITE_TESTS") != "1", reason="writes to DB; set ALLOW_DB_WRITE_TESTS=1"
)


@db_write
def test_repo_ready_then_failed_is_atomic(tmp_path):
    from app.db import get_conn
    from app.documents.repo import DocumentRepo

    src = REPO_ROOT / "data" / "docs" / "IT-BAK-005_v1.md"
    rel = Path("uploads") / "pytest-tmp.md"
    (REPO_ROOT / rel).parent.mkdir(exist_ok=True)
    shutil.copy(src, REPO_ROOT / rel)
    with get_conn() as conn:
        doc_id = conn.execute(
            "INSERT INTO documents (code, title, department, visibility, effective_from,"
            " file_path, mime_type) VALUES ('PYTEST-TMP', 'tmp', 'IT', 'department',"
            " '2026-01-01', %s, 'text/markdown') RETURNING id",
            (str(rel),),
        ).fetchone()[0]
        conn.commit()
    repo = DocumentRepo()
    try:
        assert process_document(doc_id, repo, MockEmbedder(), REPO_ROOT) == "ready"
        with get_conn() as conn:
            n = conn.execute("SELECT count(*) FROM chunks WHERE document_id=%s", (doc_id,))
            assert n.fetchone()[0] > 0
        repo.mark_failed(doc_id, "x")
        with get_conn() as conn:
            n = conn.execute("SELECT count(*) FROM chunks WHERE document_id=%s", (doc_id,))
            assert n.fetchone()[0] == 0  # failed -> no searchable leftovers
    finally:
        with get_conn() as conn:
            conn.execute("DELETE FROM documents WHERE id = %s", (doc_id,))  # cascades chunks
            conn.commit()
        (REPO_ROOT / rel).unlink(missing_ok=True)
