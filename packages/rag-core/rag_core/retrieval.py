"""Query text -> top-k hits. semantic = vectors only; hybrid = vectors + keywords, merged by RRF.

Both modes apply the same AccessFilter + version filter inside SQL (rag_core.store), so the
merge step only ever sees chunks the caller may read.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from typing import Literal

import psycopg

from rag_core.interfaces import AccessFilter, Embedder, require_access
from rag_core.store import SearchHit, keyword_search, semantic_search

RRF_C = 60  # standard constant from the RRF paper: dampens the gap between rank 1 and rank 2
CANDIDATES = 20  # each list contributes its top-20; the merge keeps the best k of the union


def rrf_merge(ranked_lists: Sequence[Sequence[SearchHit]], k: int, c: int = RRF_C) -> list[SearchHit]:
    """Reciprocal Rank Fusion: score(chunk) = sum over lists of 1 / (c + rank), rank from 1.

    Uses ranks only, never raw scores: cosine (0..1) and ts_rank_cd (0..~1, other scale)
    cannot be added directly. A chunk found by BOTH searches beats one found by a single
    search, unless the single one is ranked much higher. Ties: lower chunk_id first (stable).
    """
    scores: dict[int, float] = {}
    first_seen: dict[int, SearchHit] = {}
    for hits in ranked_lists:
        for rank, hit in enumerate(hits, start=1):
            scores[hit.chunk_id] = scores.get(hit.chunk_id, 0.0) + 1.0 / (c + rank)
            first_seen.setdefault(hit.chunk_id, hit)
    order = sorted(scores, key=lambda cid: (-scores[cid], cid))
    return [replace(first_seen[cid], score=scores[cid]) for cid in order[:k]]


def retrieve(
    conn: psycopg.Connection,
    embedder: Embedder,
    query: str,
    *,
    access: AccessFilter,
    as_of: date,
    k: int = 5,
    mode: Literal["semantic", "hybrid"] = "semantic",
    document_ids: Sequence[int] | None = None,
) -> list[SearchHit]:
    access = require_access(access)  # check before spending an embedding call
    if mode not in ("semantic", "hybrid"):
        raise ValueError(f"unknown retrieval mode: {mode!r}")
    query_vector = embedder.embed([query])[0]
    if mode == "semantic":
        return semantic_search(conn, query_vector, access=access, as_of=as_of, k=k,
                               document_ids=document_ids)
    n = max(k, CANDIDATES)
    by_meaning = semantic_search(conn, query_vector, access=access, as_of=as_of, k=n,
                                 document_ids=document_ids)
    by_words = keyword_search(conn, query, access=access, as_of=as_of, k=n,
                              document_ids=document_ids)
    return rrf_merge([by_meaning, by_words], k)
