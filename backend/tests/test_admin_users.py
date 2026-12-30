"""Admin users API with a fake repo (no DB). Plus one end-to-end DB test (gated):
role change applies on the next request, deleted user's cookie -> 401."""

import os
from datetime import UTC, datetime

import bcrypt
import pytest
from fastapi.testclient import TestClient

from app.auth.deps import get_current_user
from app.main import app
from app.permissions import Principal
from app.routers.admin_users import get_users_repo
from app.users.repo import EmailTaken, UserListRow

ADMIN, LAN = Principal(1, "IT", "admin"), Principal(3, "HR", "employee")


class FakeUsers:
    def __init__(self):
        self.users = {
            1: {"email": "admin@saomai.vn", "full_name": "Trần Quốc Bảo", "department": "IT", "role": "admin"},
            3: {"email": "lan.hr@saomai.vn", "full_name": "Nguyễn Thị Lan", "department": "HR", "role": "employee"},
        }
        self.hashes: dict[int, str] = {}

    def _row(self, i):
        return UserListRow(i, **self.users[i], created_at=datetime.now(UTC))

    def list_users(self):
        return [self._row(i) for i in self.users]

    def get_user(self, i):
        return self._row(i) if i in self.users else None

    def count_admins(self):
        return sum(u["role"] == "admin" for u in self.users.values())

    def create_user(self, email, password_hash, full_name, department, role):
        if any(u["email"] == email for u in self.users.values()):
            raise EmailTaken(email)
        i = max(self.users) + 1
        self.users[i] = {"email": email, "full_name": full_name, "department": department, "role": role}
        self.hashes[i] = password_hash
        return i

    def update_user(self, i, changes):
        if "password_hash" in changes:
            self.hashes[i] = changes.pop("password_hash")
        self.users[i].update(changes)

    def delete_user(self, i):
        del self.users[i]


@pytest.fixture
def repo():
    r = FakeUsers()
    app.dependency_overrides.update({get_users_repo: lambda: r, get_current_user: lambda: ADMIN})
    yield r
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    return TestClient(app)


NEW = {"email": "  Hoa.Sales@SaoMai.vn ", "full_name": "Đỗ Thị Hoa", "department": "Sales",
       "role": "employee", "password": "123456"}


def test_list_never_returns_password_hash(client, repo):
    body = client.get("/admin/users").json()
    assert {u["email"] for u in body} == {"admin@saomai.vn", "lan.hr@saomai.vn"}
    assert all("password" not in k for u in body for k in u)


def test_create_user_lowercases_email_and_hashes_password(client, repo):
    r = client.post("/admin/users", json=NEW)
    assert r.status_code == 201
    u = r.json()
    assert u["email"] == "hoa.sales@saomai.vn" and u["role"] == "employee"
    h = repo.hashes[u["id"]]
    assert h != "123456" and bcrypt.checkpw(b"123456", h.encode())


def test_duplicate_email_409(client, repo):
    assert client.post("/admin/users", json={**NEW, "email": "lan.hr@saomai.vn"}).status_code == 409


@pytest.mark.parametrize("bad", [
    {"email": "not-an-email"}, {"password": "12345"}, {"role": "superadmin"},
    {"department": "Finance"}, {"full_name": "A"}, {"is_admin": True},
])
def test_create_validation_422(client, repo, bad):
    assert client.post("/admin/users", json={**NEW, **bad}).status_code == 422
    assert len(repo.users) == 2


def test_promote_employee_to_manager_and_move_department(client, repo):
    r = client.patch("/admin/users/3", json={"role": "manager", "department": "Sales"})
    assert r.status_code == 200
    assert (r.json()["role"], r.json()["department"]) == ("manager", "Sales")
    assert r.json()["full_name"] == "Nguyễn Thị Lan"  # untouched


def test_reset_password(client, repo):
    assert client.patch("/admin/users/3", json={"password": "newpass1"}).status_code == 200
    assert bcrypt.checkpw(b"newpass1", repo.hashes[3].encode())


def test_patch_rejects_null_and_unknown_fields(client, repo):
    assert client.patch("/admin/users/3", json={"role": None}).status_code == 422
    assert client.patch("/admin/users/3", json={"email": "x@y.vn"}).status_code == 422  # not editable
    assert repo.users[3]["role"] == "employee"


def test_admin_cannot_demote_or_delete_self(client, repo):
    assert client.patch("/admin/users/1", json={"role": "employee"}).status_code == 409
    assert client.delete("/admin/users/1").status_code == 409
    assert repo.users[1]["role"] == "admin"
    assert client.patch("/admin/users/1", json={"full_name": "Bảo Trần"}).status_code == 200


def test_last_admin_cannot_be_demoted_or_deleted_by_another_admin(client, repo):
    # admin #1 is the only admin; pretend a second admin session (id 99) tries to remove them
    app.dependency_overrides[get_current_user] = lambda: Principal(99, "IT", "admin")
    assert client.patch("/admin/users/1", json={"role": "manager"}).status_code == 409
    assert client.delete("/admin/users/1").status_code == 409
    # with two admins, demoting one is fine
    repo.users[3]["role"] = "admin"
    assert client.patch("/admin/users/1", json={"role": "manager"}).status_code == 200


def test_delete_user(client, repo):
    assert client.delete("/admin/users/3").status_code == 204
    assert 3 not in repo.users
    assert client.delete("/admin/users/3").status_code == 404


def test_non_admin_403_and_anonymous_401(client, repo):
    app.dependency_overrides[get_current_user] = lambda: LAN
    assert client.get("/admin/users").status_code == 403
    assert client.post("/admin/users", json=NEW).status_code == 403
    assert client.patch("/admin/users/3", json={"role": "admin"}).status_code == 403  # no self-promo
    assert client.delete("/admin/users/1").status_code == 403
    del app.dependency_overrides[get_current_user]
    assert client.get("/admin/users").status_code == 401


# ---------- real DB (writes!) — run manually: ALLOW_DB_WRITE_TESTS=1 uv run pytest ... ----------

@pytest.mark.skipif(os.getenv("ALLOW_DB_WRITE_TESTS") != "1",
                    reason="writes to DB; set ALLOW_DB_WRITE_TESTS=1")
def test_real_db_role_change_applies_next_request_and_delete_logs_out():
    from app.db import get_conn
    from app.users.repo import AdminUsersRepo

    repo, email = AdminUsersRepo(), "test.user999@saomai.vn"
    with get_conn() as conn:
        admin_id = conn.execute("SELECT id FROM users WHERE email = 'admin@saomai.vn'").fetchone()[0]
    as_admin = TestClient(app)
    as_admin.post("/auth/login", json={"email": "admin@saomai.vn", "password": os.getenv("SEED_PASSWORD", "123456")})
    try:
        r = as_admin.post("/admin/users", json={"email": email, "full_name": "Người Thử",
                                                "department": "Sales", "role": "employee",
                                                "password": "secret99"})
        assert r.status_code == 201, r.text
        uid = r.json()["id"]
        user = TestClient(app)
        assert user.post("/auth/login", json={"email": email, "password": "secret99"}).status_code == 200
        assert user.get("/me").json()["role"] == "employee"
        assert user.get("/admin/users").status_code == 403
        assert as_admin.patch(f"/admin/users/{uid}", json={"role": "admin"}).status_code == 200
        assert user.get("/admin/users").status_code == 200  # same cookie, new role, no re-login
        assert as_admin.delete(f"/admin/users/{uid}").status_code == 204
        assert user.get("/me").status_code == 401  # deleted -> old cookie is useless
        assert repo.get_user(admin_id) is not None
    finally:
        with get_conn() as conn:
            conn.execute("DELETE FROM users WHERE email = %s", (email,))
            conn.commit()
