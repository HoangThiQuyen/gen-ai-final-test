"""Permission policy of Đề 01 — the ONE place that decides who can read which document.

Used by: search (as an SQL predicate, applied BEFORE ranking), opening a citation,
and downloading a file. If you need to explain access control, open only this file.

Rules (plan, "Quy tắc quyền"):
  - admin       -> everything
  - public      -> every logged-in user
  - department  -> same department as the document
  - restricted  -> same department AND role = manager

Design: one rule table (`_OWN_DEPT_VISIBILITY`) feeds BOTH the Python check and the
SQL predicate, so the two can never drift apart. Anything unknown is denied (fail closed).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from rag_core.interfaces import DOC_ALIAS, AccessFilter

Role = Literal["admin", "manager", "employee"]
Department = Literal["HR", "Sales", "IT"]
Visibility = Literal["public", "department", "restricted"]

ROLES: frozenset[str] = frozenset({"admin", "manager", "employee"})
DEPARTMENTS: frozenset[str] = frozenset({"HR", "Sales", "IT"})
VISIBILITIES: frozenset[str] = frozenset({"public", "department", "restricted"})

# Which visibilities a role may read INSIDE its own department.
# (public is readable by everyone; admin bypasses the table.)
_OWN_DEPT_VISIBILITY: dict[str, tuple[str, ...]] = {
    "manager": ("department", "restricted"),
    "employee": ("department",),
}


@dataclass(frozen=True)
class Principal:
    """The logged-in user, as the SERVER knows it (from the JWT + users table).

    Never build this from request body fields: client-sent role/department are not trusted.
    """

    user_id: int
    department: str
    role: str

    def __post_init__(self) -> None:
        # Fail closed: a typo like "Manager" or "hr" must not silently grant or deny wrongly.
        if self.role not in ROLES:
            raise ValueError(f"unknown role: {self.role!r}")
        if self.department not in DEPARTMENTS:
            raise ValueError(f"unknown department: {self.department!r}")

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"


def can_read(user: Principal, doc_department: str, doc_visibility: str) -> bool:
    """Python check, for single-document endpoints (citation page, file download)."""
    if doc_visibility not in VISIBILITIES:
        return False  # unknown visibility -> deny, even for admin
    if user.is_admin:
        return True
    if doc_visibility == "public":
        return True
    allowed_here = _OWN_DEPT_VISIBILITY.get(user.role, ())
    return doc_department == user.department and doc_visibility in allowed_here


def sql_predicate(user: Principal, alias: str = "d") -> tuple[str, dict[str, object]]:
    """SQL version of `can_read`, for search queries.

    Returns (fragment, params) for psycopg named parameters, e.g.
        frag, params = sql_predicate(user)
        cur.execute(f"SELECT ... FROM chunks c JOIN documents d ON ... WHERE {frag}", params)

    Values always go through params (never string-formatted) -> no SQL injection.
    Only `alias` is formatted in, and it is checked to be a plain identifier.
    """
    if not alias.isidentifier():
        raise ValueError(f"bad table alias: {alias!r}")
    if user.is_admin:
        return f"({alias}.visibility IN ('public', 'department', 'restricted'))", {}
    fragment = (
        f"({alias}.visibility = 'public'"
        f" OR ({alias}.department = %(acl_dept)s"
        f" AND {alias}.visibility = ANY(%(acl_own_vis)s)))"
    )
    params = {
        "acl_dept": user.department,
        "acl_own_vis": list(_OWN_DEPT_VISIBILITY.get(user.role, ())),
    }
    return fragment, params


def to_access_filter(user: Principal) -> AccessFilter:
    """Translate this app's policy into rag-core's AccessFilter (the only bridge)."""
    sql, params = sql_predicate(user, alias=DOC_ALIAS)
    return AccessFilter(sql=sql, params=params, label=f"user:{user.user_id}")
