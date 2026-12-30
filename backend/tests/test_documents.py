"""Citation viewer endpoints. Fake repo + the real files in data/docs.
Covers S-03: Minh (Sales) opening HR-SAL-011 by URL -> 403 on both routes, body leaks nothing."""

import os
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.auth.deps import get_current_user
from app.config import get_settings
from app.documents.viewer import DocMeta
from app.main import app
from app.permissions import Principal
from app.routers.documents import FORBIDDEN, get_viewer_repo

REPO = Path(__file__).resolve().parents[2]
PDF, DOCX = "application/pdf", (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
U = {
    "admin": Principal(1, "IT", "admin"),
    "thu.hr": Principal(2, "HR", "manager"),
    "lan.hr": Principal(3, "HR", "employee"),
    "minh.sales": Principal(5, "Sales", "employee"),
}


def meta(id, code, title, version, dept, vis, file, mime, pages, status="ready", to=None):
    return DocMeta(id, code, title, version, dept, vis, date(2026, 7, 1), to, status,
                   f"data/docs/{file}", mime, pages)


DOCS = {
    1: meta(1, "HR-POL-003", "Chính sách nghỉ phép", 2, "HR", "department",
            "HR-POL-003_v2.pdf", PDF, 5),
    2: meta(2, "HR-SAL-011", "Khung lương và phụ cấp", 1, "HR", "restricted",
            "HR-SAL-011_v1.docx", DOCX, None),
    3: meta(3, "HR-POL-003", "Chính sách nghỉ phép", 1, "HR", "department",
            "HR-POL-003_v1.pdf", PDF, 4, to=date(2026, 7, 1)),  # expired version
    4: meta(4, "IT-X-001", "Đang xử lý", 1, "IT", "public", "IT-BAK-005_v1.md",
            "text/markdown", None, status="processing"),
    5: meta(5, "IT-EVIL-001", "Đường dẫn lạ", 1, "IT", "public", "../../../../etc/passwd",
            "text/plain", None),
}


class FakeRepo:
    def get_meta(self, doc_id):
        return DOCS.get(doc_id)


@pytest.fixture
def as_user():
    settings = get_settings().model_copy(update={"storage_root": REPO})
    app.dependency_overrides.update({get_viewer_repo: FakeRepo,
                                     get_settings: lambda: settings})

    def set_user(name):
        app.dependency_overrides[get_current_user] = lambda: U[name]
        return TestClient(app)

    yield set_user
    app.dependency_overrides.clear()


# ---------- S-03: forbidden by URL ----------

@pytest.mark.parametrize("path", ["/documents/2/file", "/documents/2/pages/1"])
def test_sales_employee_opening_salary_doc_gets_bare_403_case_s03(as_user, path):
    r = as_user("minh.sales").get(path)
    assert r.status_code == 403
    assert r.json() == {"detail": FORBIDDEN}  # nothing else: no title, code, content
    for leak in ("HR-SAL-011", "Khung lương", "L3", "triệu"):
        assert leak not in r.text


def test_hr_employee_cannot_open_restricted_hr_doc(as_user):
    assert as_user("lan.hr").get("/documents/2/pages/1").status_code == 403


def test_forbidden_beats_not_ready(as_user):
    """A forbidden doc answers 403 even on a bad page: status/page never leak to outsiders."""
    assert as_user("minh.sales").get("/documents/2/pages/99").status_code == 403


# ---------- allowed ----------

def test_lan_opens_page_4_of_leave_policy_case_v01(as_user):
    r = as_user("lan.hr").get("/documents/1/pages/4")
    assert r.status_code == 200
    body = r.json()
    assert (body["code"], body["version"], body["page"], body["page_count"]) == (
        "HR-POL-003", 2, 4, 5)
    text = " ".join(s["text"] for s in body["sections"])
    assert "14 ngày" in text and "Trang 4" not in text  # footer stripped by the loader


def test_manager_reads_restricted_docx_as_single_page(as_user):
    body = as_user("thu.hr").get("/documents/2/pages/1").json()
    assert body["page_count"] is None
    assert any("28 đến 38 triệu" in s["text"] for s in body["sections"])
    assert as_user("thu.hr").get("/documents/2/pages/2").status_code == 404


def test_expired_version_is_still_viewable_with_dates(as_user):
    body = as_user("lan.hr").get("/documents/3/pages/1").json()
    assert body["version"] == 1 and body["effective_to"] == "2026-07-01"
    assert body["in_force"] == "expired"
    assert as_user("lan.hr").get("/documents/1/pages/4").json()["in_force"] == "current"


def test_file_download_inline_with_safe_name(as_user):
    r = as_user("lan.hr").get("/documents/1/file")
    assert r.status_code == 200 and r.headers["content-type"] == PDF
    assert r.content == (REPO / "data/docs/HR-POL-003_v2.pdf").read_bytes()
    assert 'inline; filename="HR-POL-003_v2.pdf"' in r.headers["content-disposition"]
    assert "no-store" in r.headers["cache-control"]


# ---------- 404s ----------

@pytest.mark.parametrize("path", [
    "/documents/999/pages/1",   # unknown id
    "/documents/1/pages/0",     # page out of range
    "/documents/1/pages/6",
    "/documents/4/pages/1",     # not ready yet
    "/documents/5/file",        # stored path escapes storage root
])
def test_not_found_cases(as_user, path):
    assert as_user("admin").get(path).status_code == 404


def test_not_logged_in_401(as_user):
    as_user("lan.hr")
    del app.dependency_overrides[get_current_user]
    assert TestClient(app).get("/documents/1/pages/4").status_code == 401


# ---------- seeded DB, read-only: the real ViewerRepo + real ids ----------

def _seeded_id(code, version):
    psycopg = pytest.importorskip("psycopg")
    url = os.getenv("DATABASE_URL", "postgresql://rag:rag@localhost:5432/rag")
    try:
        with psycopg.connect(url, connect_timeout=3) as c:
            row = c.execute("SELECT id FROM documents WHERE code = %s AND version = %s",
                            (code, version)).fetchone()
    except psycopg.OperationalError:
        pytest.skip("Postgres not running")
    if row is None:
        pytest.skip("run data/seed.py first")
    return row[0]


def test_s03_on_seeded_db():
    doc_id = _seeded_id("HR-SAL-011", 1)
    settings = get_settings().model_copy(update={"storage_root": REPO})
    app.dependency_overrides.update({get_settings: lambda: settings,
                                     get_current_user: lambda: U["minh.sales"]})
    try:
        c = TestClient(app)
        for path in (f"/documents/{doc_id}/file", f"/documents/{doc_id}/pages/1"):
            r = c.get(path)
            assert r.status_code == 403 and r.json() == {"detail": FORBIDDEN}
        app.dependency_overrides[get_current_user] = lambda: U["thu.hr"]
        assert c.get(f"/documents/{doc_id}/pages/1").status_code == 200
    finally:
        app.dependency_overrides.clear()


# ---------- GET /documents: the library (step 11) ----------

def test_library_route_shape_and_labels(as_user):
    from app.documents.viewer import LibraryRow
    from app.permissions import can_read

    class LibRepo(FakeRepo):
        def list_readable(self, user):  # the real filter is SQL, tested on the seeded DB below
            return [LibraryRow(d.id, d.code, d.title, d.version, d.department, d.visibility,
                               d.effective_from, d.effective_to, d.mime_type, d.page_count)
                    for d in DOCS.values()
                    if d.status == "ready" and can_read(user, d.department, d.visibility)]

    app.dependency_overrides[get_viewer_repo] = LibRepo
    body = as_user("lan.hr").get("/documents").json()
    by_id = {d["id"]: d for d in body}
    assert 2 not in by_id  # restricted salary doc: not even its title
    assert by_id[1]["format"] == "PDF" and by_id[1]["in_force"] == "current"
    assert by_id[3]["in_force"] == "expired"
    assert 4 not in by_id  # still processing


def test_library_needs_login(as_user):
    as_user("lan.hr")
    del app.dependency_overrides[get_current_user]
    assert TestClient(app).get("/documents").status_code == 401


def test_library_matches_can_read_for_every_user_on_seeded_db():
    """For each of the 6 demo users: SQL list == Python can_read over ALL documents."""
    psycopg = pytest.importorskip("psycopg")
    url = os.getenv("DATABASE_URL", "postgresql://rag:rag@localhost:5432/rag")
    try:
        with psycopg.connect(url, connect_timeout=3) as c:
            docs = c.execute(
                "SELECT id, code, department, visibility FROM documents WHERE status = 'ready'"
            ).fetchall()
            users = c.execute("SELECT id, email, department, role FROM users").fetchall()
    except psycopg.OperationalError:
        pytest.skip("Postgres not running")
    if not docs:
        pytest.skip("run data/seed.py first")
    from app.documents.viewer import ViewerRepo
    from app.permissions import can_read

    repo = ViewerRepo()
    seen = {}
    for uid, email, dept, role in users:
        user = Principal(uid, dept, role)
        got = {r.id for r in repo.list_readable(user)}
        want = {i for i, _, d, v in docs if can_read(user, d, v)}
        assert got == want, email
        seen[email.split("@")[0]] = {code for i, code, _, _ in docs if i in got}
    if "minh.sales" in seen and "thu.hr" in seen:
        assert "HR-SAL-011" not in seen["minh.sales"]  # case S-01/S-03 at list level
        assert "HR-SAL-011" in seen["thu.hr"]
        assert "SAL-MRG-008" not in seen["minh.sales"]  # restricted even in own department


# ---------- GET /documents/{id}/suggestions ----------

def test_suggestions_come_from_the_document_itself(as_user):
    body = as_user("lan.hr").get("/documents/1/suggestions").json()
    assert (body["code"], body["version"], body["in_force"]) == ("HR-POL-003", 2, "current")
    assert 1 <= len(body["questions"]) <= 3
    assert all(q.endswith("?") for q in body["questions"])
    assert any("nghỉ phép" in q.lower() for q in body["questions"])


def test_suggestions_forbidden_doc_is_bare_403(as_user):
    r = as_user("minh.sales").get("/documents/2/suggestions")
    assert r.status_code == 403 and r.json() == {"detail": FORBIDDEN}
    assert "Khung lương" not in r.text and "HR-SAL-011" not in r.text


def test_faq_lines_are_used_as_is():
    from app.documents.viewer import suggest_questions
    qs = suggest_questions(REPO / "data/docs/IT-INC-003_v1.txt")
    assert qs[0] == "Sự cố P1 được phản hồi trong bao lâu?"
    assert "P2 và P3 thì sao?" not in qs  # needs context: skipped
