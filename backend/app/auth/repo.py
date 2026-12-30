"""User lookups. Kept tiny and separate so tests can swap it for an in-memory fake."""

from __future__ import annotations

from dataclasses import dataclass

from app.db import get_conn


@dataclass(frozen=True)
class UserRow:
    id: int
    email: str
    password_hash: str
    full_name: str
    department: str
    role: str


_COLS = "id, email, password_hash, full_name, department, role"


def get_user_by_email(email: str) -> UserRow | None:
    with get_conn() as conn:
        row = conn.execute(f"SELECT {_COLS} FROM users WHERE email = %s", (email,)).fetchone()
    return UserRow(*row) if row else None


def get_user_by_id(user_id: int) -> UserRow | None:
    with get_conn() as conn:
        row = conn.execute(f"SELECT {_COLS} FROM users WHERE id = %s", (user_id,)).fetchone()
    return UserRow(*row) if row else None
