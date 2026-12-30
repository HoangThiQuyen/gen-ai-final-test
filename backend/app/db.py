"""Postgres connection pool. FastAPI is the only layer that talks to the DB."""

from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
from psycopg_pool import ConnectionPool

from app.config import get_settings

_pool: ConnectionPool | None = None


def open_pool() -> None:
    global _pool
    if _pool is None:
        # open=False + wait=False: the API still starts if the DB is late; /health reports it.
        _pool = ConnectionPool(get_settings().database_url, min_size=1, max_size=10, open=False)
        _pool.open(wait=False)


def close_pool() -> None:
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None


@contextmanager
def get_conn() -> Iterator[psycopg.Connection]:
    if _pool is None:
        open_pool()
    assert _pool is not None
    with _pool.connection(timeout=3) as conn:
        yield conn
