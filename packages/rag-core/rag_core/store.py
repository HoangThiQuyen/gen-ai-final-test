"""pgvector storage: write chunks (ingest) and search them (retrieval).

Functions take an open psycopg connection and never commit: the CALLER owns the
transaction, so "save chunks + mark document ready" can succeed or fail as one unit.

Core columns used:
  documents(id, code, title, version, status, effective_from, effective_to)
  chunks(id, document_id, chunk_index, page, section, content, embedding)
App-specific columns (department, visibility ...) are only touched by the AccessFilter.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

import psycopg

from rag_core.ingest.chunker import Chunk
from rag_core.interfaces import DOC_ALIAS, AccessFilter, require_access


def vector_literal(vec: Sequence[float]) -> str:
    """pgvector text format '[0.1,0.2,...]' (no numpy / adapter registration needed)."""
    return "[" + ",".join(f"{x:.7g}" for x in vec) + "]"


def replace_chunks(
    conn: psycopg.Connection,
    document_id: int,
    chunks: Sequence[Chunk],
    vectors: Sequence[Sequence[float]],
) -> int:
    """Delete this document's old chunks and insert the new ones (re-ingest safe)."""
    if len(chunks) != len(vectors):
        raise ValueError("chunks and vectors must have the same length")
    conn.execute("DELETE FROM chunks WHERE document_id = %s", (document_id,))
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO chunks (document_id, chunk_index, page, section, content, embedding)"
            " VALUES (%s, %s, %s, %s, %s, %s::vector)",
            [
                (document_id, c.index, c.page, c.section, c.content, vector_literal(v))
                for c, v in zip(chunks, vectors, strict=True)
            ],
        )
    return len(chunks)


def delete_chunks(conn: psycopg.Connection, document_id: int) -> None:
    conn.execute("DELETE FROM chunks WHERE document_id = %s", (document_id,))


# ---------- search ----------

@dataclass(frozen=True)
class SearchHit:
    chunk_id: int
    document_id: int
    code: str
    title: str
    version: int
    page: int | None
    section: str | None
    content: str
    score: float  # semantic: cosine (1 = identical); keyword: ts_rank_cd; hybrid: RRF


_D = DOC_ALIAS
# Shared WHERE clause: only searchable documents (ready + in force on as_of).
# The app's AccessFilter is ANDed in. Both are applied BEFORE ranking, inside SQL,
# so blocked or outdated chunks never leave the database.
_VERSION_FILTER = (
    f"{_D}.status = 'ready'"
    f" AND {_D}.effective_from <= %(rc_as_of)s"
    f" AND ({_D}.effective_to IS NULL OR {_D}.effective_to > %(rc_as_of)s)"
)
_HIT_COLUMNS = (
    f"c.id, c.document_id, {_D}.code, {_D}.title, {_D}.version, c.page, c.section, c.content"
)


def _params(access: AccessFilter, own: dict[str, object]) -> dict[str, object]:
    clash = set(access.params) & set(own)
    if clash:  # an app param named like ours would silently change the query
        raise ValueError(f"AccessFilter params clash with rag-core params: {sorted(clash)}")
    return {**access.params, **own}


def _scope(own: dict[str, object], document_ids: Sequence[int] | None) -> str:
    """Optional "only these documents" clause. ANDed with access + version: narrows only."""
    if document_ids is None:
        return ""
    ids = [int(i) for i in document_ids]
    if not ids:
        raise ValueError("document_ids must not be empty (use None for no scope)")
    own["rc_doc_ids"] = ids
    return f" AND {_D}.id = ANY(%(rc_doc_ids)s)"


def semantic_search(
    conn: psycopg.Connection,
    query_vector: Sequence[float],
    *,
    access: AccessFilter,
    as_of: date,
    k: int = 5,
    document_ids: Sequence[int] | None = None,
) -> list[SearchHit]:
    """Top-k chunks by cosine similarity among chunks the caller may see, in force on as_of.

    `access` and `as_of` are keyword-only with no default: forgetting them is an error.
    `document_ids` (optional) NARROWS the search to those documents ("ask about this
    document"). It is ANDed with the access and version filters, so it can never widen what
    the caller sees: a forbidden id simply yields no hits.
    """
    access = require_access(access)
    if not 1 <= k <= 50:
        raise ValueError("k must be between 1 and 50")
    own: dict[str, object] = {"rc_qvec": vector_literal(query_vector), "rc_as_of": as_of, "rc_k": k}
    scope = _scope(own, document_ids)
    params = _params(access, own)
    sql = (
        f"SELECT {_HIT_COLUMNS}, 1 - (c.embedding <=> %(rc_qvec)s::vector) AS score"
        f" FROM chunks c JOIN documents {_D} ON {_D}.id = c.document_id"
        f" WHERE {_VERSION_FILTER} AND ({access.sql}){scope}"
        f" ORDER BY c.embedding <=> %(rc_qvec)s::vector"
        f" LIMIT %(rc_k)s"
    )
    with conn.transaction():
        # HNSW + WHERE: without this, the index returns ~40 nearest chunks and the filter
        # runs afterwards -> a Sales user could get 0-2 hits instead of 5. iterative_scan
        # keeps walking the index until k rows pass the filter (pgvector >= 0.8).
        conn.execute("SET LOCAL hnsw.iterative_scan = relaxed_order")
        conn.execute("SET LOCAL hnsw.ef_search = 100")
        rows = conn.execute(sql, params).fetchall()
    hits = [SearchHit(*r[:8], score=float(r[8])) for r in rows]
    # relaxed_order may return rows slightly out of order -> sort in Python
    return sorted(hits, key=lambda h: h.score, reverse=True)


def keyword_search(
    conn: psycopg.Connection,
    query: str,
    *,
    access: AccessFilter,
    as_of: date,
    k: int = 20,
    document_ids: Sequence[int] | None = None,
) -> list[SearchHit]:
    """Top-k chunks by Postgres full-text rank, same access + version filters as semantic.

    Words are OR-ed, not AND-ed: the 'simple' config splits Vietnamese into syllables
    ("nghỉ", "phép"), and a question rarely contains every syllable of the passage.
    ts_rank_cd rewards chunks where many query words appear close together; flag 1
    divides by log(length) so a long chunk does not win just by being long.
    Strong where vectors are weak: codes and exact tokens (HR-SAL-011, L3, P1, 64%).
    """
    access = require_access(access)
    if not 1 <= k <= 50:
        raise ValueError("k must be between 1 and 50")
    if not any(ch.isalnum() for ch in query):
        return []  # "???" -> empty tsquery: nothing to match, skip the round trip
    own: dict[str, object] = {"rc_text": query, "rc_as_of": as_of, "rc_k": k}
    scope = _scope(own, document_ids)
    params = _params(access, own)
    sql = (
        "WITH q AS (SELECT replace(plainto_tsquery('simple', %(rc_text)s)::text,"
        " ' & ', ' | ')::tsquery AS tsq)"
        f" SELECT {_HIT_COLUMNS}, ts_rank_cd(c.tsv, q.tsq, 1) AS score"
        f" FROM chunks c JOIN documents {_D} ON {_D}.id = c.document_id CROSS JOIN q"
        f" WHERE c.tsv @@ q.tsq AND {_VERSION_FILTER} AND ({access.sql}){scope}"
        " ORDER BY score DESC, c.id"  # c.id: stable order on ties
        " LIMIT %(rc_k)s"
    )
    rows = conn.execute(sql, params).fetchall()
    return [SearchHit(*r[:8], score=float(r[8])) for r in rows]
