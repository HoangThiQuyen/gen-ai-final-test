"""load -> chunk -> embed, with NO database access.

Keeping this pure means: the app decides transactions and status, and tests can run it
with MockEmbedder on the real sample files without a DB.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from rag_core.ingest.chunker import Chunk, chunk_sections
from rag_core.ingest.loaders import IngestError, load
from rag_core.interfaces import Embedder, EmbeddingError


@dataclass(frozen=True)
class PreparedDoc:
    chunks: list[Chunk]
    vectors: list[list[float]]
    page_count: int | None


def prepare(path: str | Path, title: str, embedder: Embedder, **chunk_opts) -> PreparedDoc:
    """Raises IngestError (bad file) or EmbeddingError (provider down). Never partial."""
    doc = load(path)
    chunks = chunk_sections(doc.sections, **chunk_opts)
    if not chunks:
        raise IngestError("empty", "no text left after chunking")
    vectors = embedder.embed([c.embed_text(title) for c in chunks])  # one batched call
    if len(vectors) != len(chunks):
        raise EmbeddingError("embedder returned a different number of vectors")
    return PreparedDoc(chunks, vectors, doc.page_count)
