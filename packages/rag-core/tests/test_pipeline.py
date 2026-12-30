"""prepare() = load -> chunk -> embed, on real files with the mock embedder (no DB, no cost)."""

from pathlib import Path

import pytest

from rag_core.ingest.loaders import IngestError
from rag_core.ingest.pipeline import prepare
from rag_core.interfaces import EmbeddingError
from rag_core.providers.mock import MockEmbedder
from rag_core.store import vector_literal

DATA = Path(__file__).resolve().parents[3] / "data"


def test_prepare_real_pdf_aligns_chunks_and_vectors():
    emb = MockEmbedder()
    doc = prepare(DATA / "docs" / "HR-POL-003_v2.pdf", "Chính sách nghỉ phép", emb)
    assert doc.page_count == 5
    assert len(doc.vectors) == len(doc.chunks) > 0
    assert all(len(v) == 1536 for v in doc.vectors)
    assert emb.calls == 1  # one batched call per document, not one per chunk


def test_prepare_embedding_outage_raises_and_returns_nothing():
    with pytest.raises(EmbeddingError):
        prepare(DATA / "docs" / "IT-BAK-005_v1.md", "Sao lưu", MockEmbedder(fail=True))


def test_prepare_broken_file_raises_before_embedding():
    emb = MockEmbedder()
    with pytest.raises(IngestError):
        prepare(DATA / "broken" / "corrupt.pdf", "x", emb)
    assert emb.calls == 0  # no money spent on a broken file


def test_vector_literal_format():
    assert vector_literal([0.5, -1.0, 1e-9]) == "[0.5,-1,1e-09]"
