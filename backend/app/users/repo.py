"""SQL for the admin users screen. Password hashes never leave this module (UserListRow has none)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import psycopg

from app.db import get_conn

EDITABLE = ("full_name", "department", "role", "password_hash")


class EmailTaken(Exception):
    pass


@dataclass(frozen=True)
class UserListRow:
    id: int
    email: str
    full_name: str
    department: str
    role: str
    created_at: datetime


_COLS = "id, email, full_name, department, role, created_at"


class AdminUsersRepo:
    def list_users(self) -> list[UserListRow]:
        with get_conn() as conn:
            rows = conn.execute(f"SELECT {_COLS} FROM users ORDER BY department, role, full_name")
            return [UserListRow(*r) for r in rows.fetchall()]

    def get_user(self, user_id: int) -> UserListRow | None:
        with get_conn() as conn:
            row = conn.execute(f"SELECT {_COLS} FROM users WHERE id = %s", (user_id,)).fetchone()
        return UserListRow(*row) if row else None

    def count_admins(self) -> int:
        with get_conn() as conn:
            return conn.execute("SELECT count(*) FROM users WHERE role = 'admin'").fetchone()[0]

    def create_user(self, email: str, password_hash: str, full_name: str, department: str,
                    role: str) -> int:
        try:
            with get_conn() as conn:
                row = conn.execute(
                    """INSERT INTO users (email, password_hash, full_name, department, role)
                       VALUES (%s, %s, %s, %s, %s) RETURNING id""",
                    (email, password_hash, full_name, department, role),
                ).fetchone()
                conn.commit()
        except psycopg.errors.UniqueViolation:
            raise EmailTaken(email) from None
        return row[0]

    def update_user(self, user_id: int, changes: dict[str, object]) -> None:
        cols = [c for c in changes if c in EDITABLE]  # whitelist: never interpolate user keys
        if not cols:
            return
        sets = ", ".join(f"{c} = %({c})s" for c in cols)
        with get_conn() as conn:
            conn.execute(f"UPDATE users SET {sets} WHERE id = %(id)s",
                         {**{c: changes[c] for c in cols}, "id": user_id})
            conn.commit()

    def delete_user(self, user_id: int) -> None:
        """One transaction. Chats/messages go with the user (ON DELETE CASCADE), traces keep
        their numbers with user_id NULL; documents they uploaded stay, uploader set to NULL."""
        with get_conn() as conn, conn.transaction():
            conn.execute("UPDATE documents SET uploaded_by = NULL WHERE uploaded_by = %s",
                         (user_id,))
            conn.execute("DELETE FROM users WHERE id = %s", (user_id,))
