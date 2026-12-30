"""Search contract checks that need no database."""

from datetime import date

import pytest

from rag_core.interfaces import AccessFilter
from rag_core.providers.mock import MockEmbedder
from rag_core.retrieval import retrieve
from rag_core.store import keyword_search, semantic_search

AS_OF = date(2026, 11, 1)


def test_search_without_access_filter_fails_before_touching_db():
    with pytest.raises(TypeError):
        semantic_search(None, [0.0], access=None, as_of=AS_OF)


def test_retrieve_checks_access_before_paying_for_embedding():
    emb = MockEmbedder()
    with pytest.raises(TypeError):
        retrieve(None, emb, "lương L3", access=None, as_of=AS_OF)
    assert emb.calls == 0


def test_access_param_name_clash_is_rejected():
    bad = AccessFilter(sql="TRUE", params={"rc_as_of": "2000-01-01"})  # would override as_of!
    with pytest.raises(ValueError, match="clash"):
        semantic_search(None, [0.0], access=bad, as_of=AS_OF)


@pytest.mark.parametrize("k", [0, 51])
def test_k_bounds(k):
    with pytest.raises(ValueError):
        semantic_search(None, [0.0], access=AccessFilter.unrestricted("test"), as_of=AS_OF, k=k)


def test_empty_document_scope_is_an_error_not_unscoped():
    # [] must not silently mean "everything": callers pass None for no scope
    with pytest.raises(ValueError, match="document_ids"):
        semantic_search(None, [0.0], access=AccessFilter.unrestricted("test"), as_of=AS_OF,
                        document_ids=[])


def test_document_scope_param_cannot_be_hijacked_by_app_params():
    bad = AccessFilter(sql="TRUE", params={"rc_doc_ids": [1]})
    with pytest.raises(ValueError, match="clash"):
        semantic_search(None, [0.0], access=bad, as_of=AS_OF, document_ids=[2])


# ---------- keyword_search: same contract as semantic_search ----------

def test_keyword_search_requires_access_filter():
    with pytest.raises(TypeError):
        keyword_search(None, "lương L3", access=None, as_of=AS_OF)


def test_keyword_search_rejects_param_clash():
    bad = AccessFilter(sql="TRUE", params={"rc_text": "x"})  # would replace the query text
    with pytest.raises(ValueError, match="clash"):
        keyword_search(None, "lương L3", access=bad, as_of=AS_OF)


@pytest.mark.parametrize("k", [0, 51])
def test_keyword_k_bounds(k):
    with pytest.raises(ValueError):
        keyword_search(None, "x", access=AccessFilter.unrestricted("test"), as_of=AS_OF, k=k)


def test_keyword_search_no_words_returns_empty_without_db():
    assert keyword_search(None, " ?!… ", access=AccessFilter.unrestricted("test"), as_of=AS_OF) == []
