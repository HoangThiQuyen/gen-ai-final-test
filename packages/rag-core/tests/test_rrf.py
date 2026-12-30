"""RRF merge: pure function, no database."""

from datetime import date

import pytest

from rag_core.interfaces import AccessFilter
from rag_core.providers.mock import MockEmbedder
from rag_core.retrieval import RRF_C, retrieve, rrf_merge
from rag_core.store import SearchHit


def h(cid: int, score: float = 0.0) -> SearchHit:
    return SearchHit(cid, 1, "HR-POL-003", "Nghỉ phép", 2, 1, None, f"chunk {cid}", score)


def ids(hits):
    return [x.chunk_id for x in hits]


def test_found_by_both_beats_top_of_one():
    # chunk 7 is 2nd in both lists; chunk 1 is 1st in semantic only, chunk 9 1st in keyword only
    merged = rrf_merge([[h(1), h(7)], [h(9), h(7)]], k=3)
    assert ids(merged)[0] == 7
    assert merged[0].score == pytest.approx(2 / (RRF_C + 2))


def test_uses_rank_not_raw_score():
    # raw scores on wildly different scales must not matter
    merged = rrf_merge([[h(1, 0.99), h(2, 0.98)], [h(2, 0.0001), h(3, 0.00005)]], k=3)
    assert ids(merged) == [2, 1, 3]


def test_ties_are_stable_by_chunk_id_and_k_truncates():
    merged = rrf_merge([[h(5)], [h(3)]], k=1)  # both rank 1 in one list -> equal score
    assert ids(merged) == [3]


def test_empty_lists():
    assert rrf_merge([[], []], k=5) == []
    assert ids(rrf_merge([[h(4), h(2)], []], k=5)) == [4, 2]  # keyword found nothing: semantic order


def test_unknown_mode_rejected_before_embedding():
    emb = MockEmbedder()
    with pytest.raises(ValueError, match="mode"):
        retrieve(None, emb, "x", access=AccessFilter.unrestricted("t"), as_of=date(2026, 11, 1),
                 mode="fuzzy")
    assert emb.calls == 0
