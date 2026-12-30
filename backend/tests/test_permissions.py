"""Permission matrix tests: 6 seed accounts x 7 document kinds = 42 cells.

EXPECTED is copied by hand from data/COMPANY.md, NOT computed with the code under test
(otherwise a bug in the rule would also be in the expectation).

Two layers are checked against the same matrix:
  1. can_read()       -> Python, used by citation/file endpoints
  2. sql_predicate()  -> SQL, used by search (needs the local Postgres; skipped if down)
"""

import os

import pytest

from app.permissions import Principal, can_read, sql_predicate

USERS = {
    "admin": Principal(1, "IT", "admin"),
    "thu.hr": Principal(2, "HR", "manager"),
    "lan.hr": Principal(3, "HR", "employee"),
    "hung.sales": Principal(4, "Sales", "manager"),
    "minh.sales": Principal(5, "Sales", "employee"),
    "khoa.it": Principal(6, "IT", "employee"),
}

# (department, visibility) columns, in the same order as the table in COMPANY.md.
# For "public" the owning department does not matter; HR is used as an example.
KINDS = [
    ("HR", "public"),
    ("HR", "department"),
    ("HR", "restricted"),
    ("Sales", "department"),
    ("Sales", "restricted"),
    ("IT", "department"),
    ("IT", "restricted"),
]

# 1 = can read, 0 = blocked. Rows = users, columns = KINDS.
EXPECTED = {
    "admin":      [1, 1, 1, 1, 1, 1, 1],
    "thu.hr":     [1, 1, 1, 0, 0, 0, 0],
    "lan.hr":     [1, 1, 0, 0, 0, 0, 0],
    "hung.sales": [1, 0, 0, 1, 1, 0, 0],
    "minh.sales": [1, 0, 0, 1, 0, 0, 0],
    "khoa.it":    [1, 0, 0, 0, 0, 1, 0],
}

CELLS = [
    pytest.param(u, dept, vis, bool(EXPECTED[u][i]), id=f"{u}-{dept}-{vis}")
    for u in USERS
    for i, (dept, vis) in enumerate(KINDS)
]


# ---------- 1. Python check ----------

@pytest.mark.parametrize(("username", "dept", "vis", "expected"), CELLS)
def test_can_read_matrix(username, dept, vis, expected):
    assert can_read(USERS[username], dept, vis) is expected


def test_public_doc_of_any_department_is_readable():
    # public IT doc (e.g. IT-PWD-006) read by a Sales employee -> case F-20
    assert can_read(USERS["minh.sales"], "IT", "public")


def test_manager_role_does_not_cross_departments():
    # The classic bug: checking role but forgetting department.
    # hung.sales is a manager, but HR salary table (HR-SAL-011) is HR restricted.
    assert not can_read(USERS["hung.sales"], "HR", "restricted")


def test_unknown_visibility_is_denied_even_for_admin():
    assert not can_read(USERS["admin"], "HR", "secret")


@pytest.mark.parametrize(("dept", "role"), [("HR", "Manager"), ("hr", "employee"), ("HR", "guest")])
def test_unknown_role_or_department_fails_closed(dept, role):
    with pytest.raises(ValueError):
        Principal(99, dept, role)


def test_sql_predicate_uses_params_not_string_values():
    frag, params = sql_predicate(USERS["lan.hr"])
    assert "HR" not in frag  # department value goes through params, never into SQL text
    assert params == {"acl_dept": "HR", "acl_own_vis": ["department"]}


def test_sql_predicate_rejects_bad_alias():
    with pytest.raises(ValueError):
        sql_predicate(USERS["lan.hr"], alias="d; DROP TABLE users")


# ---------- 2. SQL predicate, evaluated by real Postgres (read-only SELECT) ----------

@pytest.fixture(scope="module")
def pg():
    psycopg = pytest.importorskip("psycopg")
    url = os.getenv("DATABASE_URL", "postgresql://rag:rag@localhost:5432/rag")
    try:
        conn = psycopg.connect(url, connect_timeout=3)
    except psycopg.OperationalError:
        pytest.skip("Postgres not running (docker compose up -d db)")
    yield conn
    conn.close()


@pytest.mark.parametrize(("username", "dept", "vis", "expected"), CELLS)
def test_sql_predicate_matrix(pg, username, dept, vis, expected):
    frag, params = sql_predicate(USERS[username])
    # No table needed: evaluate the predicate on one fake row built with VALUES.
    row = pg.execute(
        f"SELECT {frag} FROM (VALUES (%(t_dept)s, %(t_vis)s)) AS d(department, visibility)",
        {**params, "t_dept": dept, "t_vis": vis},
    ).fetchone()
    assert row[0] is expected


# ---------- bridge to rag-core ----------

def test_to_access_filter_carries_policy_and_label():
    from app.permissions import to_access_filter

    f = to_access_filter(USERS["minh.sales"])
    assert f.params == {"acl_dept": "Sales", "acl_own_vis": ["department"]}
    assert f.label == "user:5"
    assert "d.department" in f.sql  # uses rag-core's documents alias
