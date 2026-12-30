"""Admin documents API with fake repos (no DB): permissions, validation, background ingest.
Covers eval E-01 (corrupt PDF -> failed + reason) and E-02 (empty -> 400, .xlsx -> 415)."""

import os
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.auth.deps import get_current_user
from app.config import get_settings
from app.documents.admin_repo import DocumentRow, DuplicateVersion, NewDocument
from app.documents.repo import IngestTarget
from app.documents.service import INGEST_MESSAGES
from app.main import app
from app.permissions import Principal
from app.providers import get_embedder
from app.routers.admin_documents import get_admin_repo, get_ingest_repo
from rag_core.providers.mock import MockEmbedder

DATA = Path(__file__).resolve().parents[2] / "data"
ADMIN, EMPLOYEE = Principal(1, "IT", "admin"), Principal(3, "HR", "employee")


class FakeStore:
    """Plays both AdminDocsRepo and DocumentRepo over one in-memory table."""

    def __init__(self):
        self.docs: dict[int, dict] = {}

    # admin side
    def list_documents(self):
        return [self._row(i) for i in self.docs]

    def get_document(self, doc_id):
        return self._row(doc_id) if doc_id in self.docs else None

    def code_exists(self, code):
        return any(d["code"] == code for d in self.docs.values())

    def versions(self, code):
        return [self._row(i) for i, d in self.docs.items() if d["code"] == code]

    def update_document(self, doc_id, changes):
        self.docs[doc_id].update(changes)

    def delete_document(self, doc_id):
        return self.docs.pop(doc_id)["file_path"]

    def insert_document(self, doc):
        doc_id = max(self.docs, default=0) + 1
        self.docs[doc_id] = {**doc.__dict__, "status": "pending", "error_message": None,
                             "page_count": None, "chunk_count": 0}
        return doc_id

    # ingest side
    def get_target(self, doc_id):
        d = self.docs[doc_id]
        return IngestTarget(doc_id, d["title"], d["file_path"])

    def mark_processing(self, doc_id):
        self.docs[doc_id]["status"] = "processing"

    def finish_ready(self, doc_id, prepared, supersede=False):
        new = self.docs[doc_id]
        new.update(status="ready", chunk_count=len(prepared.chunks),
                   page_count=prepared.page_count)
        if supersede:  # same rule as SUPERSEDE_SQL (that SQL is tested on the real DB)
            for i, old in self.docs.items():
                if (i != doc_id and old["code"] == new["code"]
                        and old["effective_from"] < new["effective_from"]
                        and (old["effective_to"] is None
                             or old["effective_to"] > new["effective_from"])):
                    old["effective_to"] = new["effective_from"]

    def mark_failed(self, doc_id, message):
        self.docs[doc_id].update(status="failed", error_message=message, chunk_count=0)

    def _row(self, i):
        d = self.docs[i]
        return DocumentRow(i, d["code"], d["title"], d["version"], d["department"],
                           d["visibility"], d["effective_from"], d["effective_to"], d["status"],
                           d["error_message"], d["page_count"], d["chunk_count"],
                           datetime.now(UTC))


@pytest.fixture
def store(tmp_path):
    s = FakeStore()
    settings = get_settings().model_copy(update={"storage_root": tmp_path, "max_upload_mb": 1})
    app.dependency_overrides.update({
        get_admin_repo: lambda: s,
        get_ingest_repo: lambda: s,
        get_embedder: lambda: MockEmbedder(),
        get_settings: lambda: settings,
        get_current_user: lambda: ADMIN,
    })
    yield s
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    return TestClient(app)


FORM = {"code": "IT-TEST-001", "title": "Tài liệu thử nghiệm", "department": "IT",
        "visibility": "department", "effective_from": "2026-10-01"}


def upload(client, path: Path | None = None, name=None, content=None, **form):
    data = content if content is not None else path.read_bytes()
    files = {"file": (name or path.name, data)}
    return client.post("/admin/documents", data={**FORM, **form}, files=files)


def test_upload_returns_pending_then_background_makes_it_ready(client, store, tmp_path):
    r = upload(client, DATA / "docs" / "IT-BAK-005_v1.md")
    assert r.status_code == 201
    assert r.json()["status"] == "pending"  # response is sent before ingest runs
    doc = store.docs[r.json()["id"]]
    assert doc["status"] == "ready" and doc["chunk_count"] > 0  # background task ran
    saved = tmp_path / doc["file_path"]
    assert saved.exists() and saved.parent.name == "uploads"
    assert "IT-BAK-005" not in saved.name  # client file name never used in the path


def test_corrupt_pdf_ends_failed_with_reason_case_e01(client, store):
    r = upload(client, DATA / "broken" / "corrupt.pdf")
    assert r.status_code == 201
    doc = store.docs[r.json()["id"]]
    assert doc["status"] == "failed" and doc["error_message"] == INGEST_MESSAGES["corrupt"]
    listed = client.get("/admin/documents").json()
    assert listed[0]["status"] == "failed" and listed[0]["error_message"]


def test_unsupported_extension_rejected_415_case_e02(client, store):
    r = upload(client, DATA / "broken" / "unsupported.xlsx")
    assert r.status_code == 415 and store.docs == {}  # nothing stored


def test_empty_file_rejected_400_case_e02(client, store):
    r = upload(client, DATA / "broken" / "empty.txt")
    assert r.status_code == 400 and store.docs == {}


def test_too_large_file_rejected_413(client, store):
    r = upload(client, name="big.txt", content=b"a" * (1024 * 1024 + 1))
    assert r.status_code == 413 and store.docs == {}


def test_duplicate_code_conflict_409(client, store):
    assert upload(client, DATA / "docs" / "IT-BAK-005_v1.md").status_code == 201
    assert upload(client, DATA / "docs" / "IT-VPN-001_v1.md").status_code == 409


@pytest.mark.parametrize(
    "bad",
    [{"department": "Finance"}, {"visibility": "secret"}, {"code": "bad code!"},
     {"effective_to": "2026-01-01"}],  # before effective_from
)
def test_invalid_metadata_422(client, store, bad):
    assert upload(client, DATA / "docs" / "IT-BAK-005_v1.md", **bad).status_code == 422


def test_non_admin_gets_403(client, store):
    app.dependency_overrides[get_current_user] = lambda: EMPLOYEE
    assert client.get("/admin/documents").status_code == 403
    assert upload(client, DATA / "docs" / "IT-BAK-005_v1.md").status_code == 403
    assert store.docs == {}


def test_not_logged_in_gets_401(client, store):
    del app.dependency_overrides[get_current_user]
    assert client.get("/admin/documents").status_code == 401


# ---------- new version / PATCH / DELETE (step 5c) ----------

def new_version(client, doc_id, path=None, **form):
    path = path or DATA / "docs" / "IT-BAK-005_v1.md"
    return client.post(f"/admin/documents/{doc_id}/versions",
                       data={"effective_from": "2026-11-01", **form},
                       files={"file": (path.name, path.read_bytes())})


def test_new_version_closes_old_one_when_ready(client, store):
    v1 = upload(client, DATA / "docs" / "IT-BAK-005_v1.md").json()["id"]
    r = new_version(client, v1)
    assert r.status_code == 201
    v2 = r.json()
    assert (v2["code"], v2["version"], v2["department"], v2["visibility"]) == (
        "IT-TEST-001", 2, "IT", "department")  # inherited, not re-typed
    assert store.docs[v2["id"]]["status"] == "ready"
    assert store.docs[v1]["effective_to"] == date(2026, 11, 1)  # v1 closed on v2's start
    assert store.docs[v2["id"]]["effective_to"] is None
    listed = {d["version"]: d["in_force"] for d in client.get("/admin/documents").json()}
    assert listed == {1: "expired", 2: "current"}  # AS_OF_DATE 2026-11-01


def test_failed_new_version_keeps_old_one_in_force(client, store):
    v1 = upload(client, DATA / "docs" / "IT-BAK-005_v1.md").json()["id"]
    r = new_version(client, v1, path=DATA / "broken" / "corrupt.pdf")
    assert r.status_code == 201 and store.docs[r.json()["id"]]["status"] == "failed"
    assert store.docs[v1]["effective_to"] is None  # nobody is left without an answer


def test_new_version_must_start_after_old_ones(client, store):
    v1 = upload(client, DATA / "docs" / "IT-BAK-005_v1.md").json()["id"]  # from 2026-10-01
    assert new_version(client, v1, effective_from="2026-10-01").status_code == 422
    assert len(store.docs) == 1


def test_new_version_of_unknown_doc_404_and_bad_file_415(client, store):
    assert new_version(client, 99).status_code == 404
    v1 = upload(client, DATA / "docs" / "IT-BAK-005_v1.md").json()["id"]
    assert new_version(client, v1, path=DATA / "broken" / "unsupported.xlsx").status_code == 415


def test_patch_changes_visibility_and_reopens_version(client, store):
    doc = upload(client, DATA / "docs" / "IT-BAK-005_v1.md", effective_to="2026-12-01").json()
    r = client.patch(f"/admin/documents/{doc['id']}",
                     json={"visibility": "restricted", "effective_to": None})
    assert r.status_code == 200
    assert r.json()["visibility"] == "restricted" and r.json()["effective_to"] is None
    assert r.json()["title"] == FORM["title"]  # fields not sent are untouched


@pytest.mark.parametrize("body", [
    {"code": "HACK-001"}, {"status": "ready"}, {"version": 9},   # not editable -> extra field
    {"visibility": "secret"}, {"department": None}, {"title": "ab"},
    {"effective_to": "2026-09-01"},                              # before effective_from
])
def test_patch_rejects_bad_or_forbidden_fields_422(client, store, body):
    doc_id = upload(client, DATA / "docs" / "IT-BAK-005_v1.md").json()["id"]
    before = dict(store.docs[doc_id])
    assert client.patch(f"/admin/documents/{doc_id}", json=body).status_code == 422
    assert store.docs[doc_id] == before


def test_delete_removes_row_and_uploaded_file(client, store, tmp_path):
    doc_id = upload(client, DATA / "docs" / "IT-BAK-005_v1.md").json()["id"]
    saved = tmp_path / store.docs[doc_id]["file_path"]
    assert saved.exists()
    assert client.delete(f"/admin/documents/{doc_id}").status_code == 204
    assert store.docs == {} and not saved.exists()
    assert client.delete(f"/admin/documents/{doc_id}").status_code == 404


def test_delete_never_touches_seed_files(client, store):
    store.docs[7] = {**FORM, "version": 1, "effective_from": date(2026, 1, 1),
                     "effective_to": None, "status": "ready", "error_message": None,
                     "page_count": None, "chunk_count": 3,
                     "file_path": "data/docs/IT-BAK-005_v1.md"}
    assert client.delete("/admin/documents/7").status_code == 204
    assert (DATA / "docs" / "IT-BAK-005_v1.md").exists()


def test_delete_while_processing_is_409(client, store):
    doc_id = upload(client, DATA / "docs" / "IT-BAK-005_v1.md").json()["id"]
    store.docs[doc_id]["status"] = "processing"
    assert client.delete(f"/admin/documents/{doc_id}").status_code == 409
    assert doc_id in store.docs


def test_employee_cannot_version_patch_or_delete(client, store):
    doc_id = upload(client, DATA / "docs" / "IT-BAK-005_v1.md").json()["id"]
    app.dependency_overrides[get_current_user] = lambda: EMPLOYEE
    assert new_version(client, doc_id).status_code == 403
    assert client.patch(f"/admin/documents/{doc_id}", json={"title": "Đổi tên"}).status_code == 403
    assert client.delete(f"/admin/documents/{doc_id}").status_code == 403
    assert len(store.docs) == 1 and store.docs[doc_id]["title"] == FORM["title"]


# ---------- real DB (writes!) — run manually: ALLOW_DB_WRITE_TESTS=1 uv run pytest ... ----------

@pytest.mark.skipif(os.getenv("ALLOW_DB_WRITE_TESTS") != "1",
                    reason="writes to DB; set ALLOW_DB_WRITE_TESTS=1")
def test_real_db_supersede_and_delete():
    """SUPERSEDE_SQL + delete_document on Postgres, with a throwaway code. Cleans up."""
    from app.db import get_conn
    from app.documents.admin_repo import AdminDocsRepo
    from app.documents.repo import DocumentRepo
    from app.documents.service import process_document

    repo, ingest = AdminDocsRepo(), DocumentRepo()
    with get_conn() as conn:
        admin_id = conn.execute("SELECT id FROM users WHERE role = 'admin' LIMIT 1").fetchone()[0]
    src, root = "data/docs/IT-BAK-005_v1.md", DATA.parent
    mk = lambda v, start: repo.insert_document(NewDocument(
        "TEST-VER-999", "Thử phiên bản", "IT", "department", start, None, src,
        "text/markdown", admin_id, version=v))
    ids = []
    try:
        ids.append(mk(1, date(2026, 1, 1)))
        assert process_document(ids[0], ingest, MockEmbedder(), root) == "ready"
        ids.append(mk(2, date(2026, 6, 1)))
        assert process_document(ids[1], ingest, MockEmbedder(), root, supersede=True) == "ready"
        v1, v2 = (repo.get_document(i) for i in ids)
        assert v1.effective_to == date(2026, 6, 1) and v2.effective_to is None
        with pytest.raises(DuplicateVersion):
            mk(2, date(2026, 7, 1))
        assert repo.delete_document(ids[1]) == src
        with get_conn() as conn:
            left = conn.execute("SELECT count(*) FROM chunks WHERE document_id = %s", (ids[1],))
            assert left.fetchone()[0] == 0
    finally:
        with get_conn() as conn:
            conn.execute("DELETE FROM documents WHERE code = 'TEST-VER-999'")
            conn.commit()
