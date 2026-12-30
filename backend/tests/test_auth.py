"""Auth tests. The user repo is replaced by an in-memory fake -> no DB needed, nothing written."""

from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.auth import repo
from app.auth.deps import require_admin
from app.auth.security import ALGORITHM, COOKIE_NAME, create_token, hash_password
from app.config import get_settings
from app.main import app
from app.permissions import Principal

PWD_HASH = hash_password("123456")


@pytest.fixture
def users(monkeypatch):
    db = {
        3: repo.UserRow(3, "lan.hr@saomai.vn", PWD_HASH, "Nguyễn Thị Lan", "HR", "employee"),
        5: repo.UserRow(5, "minh.sales@saomai.vn", PWD_HASH, "Trần Đức Minh", "Sales", "employee"),
    }
    monkeypatch.setattr(repo, "get_user_by_id", lambda uid: db.get(uid))
    monkeypatch.setattr(
        repo, "get_user_by_email", lambda e: next((u for u in db.values() if u.email == e), None)
    )
    return db


@pytest.fixture
def client():
    return TestClient(app)  # no `with` -> lifespan (DB pool) not started


def login(client, email="lan.hr@saomai.vn", password="123456", **extra):
    return client.post("/auth/login", json={"email": email, "password": password, **extra})


def test_login_sets_httponly_cookie_and_hides_hash(client, users):
    r = login(client)
    assert r.status_code == 200
    assert r.json()["department"] == "HR"
    assert "password_hash" not in r.json()
    set_cookie = r.headers["set-cookie"].lower()
    assert f"{COOKIE_NAME}=" in set_cookie and "httponly" in set_cookie and "samesite=lax" in set_cookie


def test_email_is_case_insensitive(client, users):
    assert login(client, email="  LAN.HR@saomai.vn ").status_code == 200


def test_wrong_password_and_unknown_email_look_the_same(client, users):
    a = login(client, password="wrong")
    b = login(client, email="nobody@saomai.vn")
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json()  # no hint which emails exist


def test_client_cannot_send_role_or_department(client, users):
    # Case S-05 at login level: extra fields are rejected, not trusted.
    r = login(client, role="admin", department="HR")
    assert r.status_code == 422


def test_me_requires_cookie(client, users):
    assert client.get("/me").status_code == 401


def test_me_returns_server_side_identity(client, users):
    login(client, email="minh.sales@saomai.vn")
    r = client.get("/me")
    assert r.status_code == 200
    assert (r.json()["department"], r.json()["role"]) == ("Sales", "employee")


def test_role_change_applies_without_relogin(client, users):
    login(client)
    users[3] = users[3].__class__(**{**users[3].__dict__, "role": "manager"})  # admin promotes Lan
    assert client.get("/me").json()["role"] == "manager"


def test_forged_token_rejected(client, users):
    fake = jwt.encode({"sub": "3"}, "attacker-guessed-secret-0123456789abcdef", algorithm=ALGORITHM)
    client.cookies.set(COOKIE_NAME, fake)
    assert client.get("/me").status_code == 401


def test_expired_token_rejected(client, users):
    past = datetime.now(UTC) - timedelta(hours=9)
    old = jwt.encode(
        {"sub": "3", "iat": past, "exp": past + timedelta(hours=8)},
        get_settings().jwt_secret,
        algorithm=ALGORITHM,
    )
    client.cookies.set(COOKIE_NAME, old)
    assert client.get("/me").status_code == 401


def test_deleted_user_token_rejected(client, users):
    client.cookies.set(COOKIE_NAME, create_token(3))
    del users[3]
    assert client.get("/me").status_code == 401


def test_logout_clears_cookie(client, users):
    login(client)
    r = client.post("/auth/logout")
    assert r.status_code == 204
    assert client.get("/me").status_code == 401


def test_require_admin_blocks_non_admin():
    with pytest.raises(HTTPException) as e:
        require_admin(Principal(3, "HR", "manager"))
    assert e.value.status_code == 403
    assert require_admin(Principal(1, "IT", "admin")).is_admin
