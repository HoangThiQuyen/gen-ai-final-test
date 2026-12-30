"""SQL for the documents table (ingest side). Each method is one transaction."""

from __future__ import annotations

from dataclasses import dataclass

from app.db import get_conn
from rag_core import store
from rag_core.ingest.pipeline import PreparedDoc

# Close older versions that are still open on the new version's start date.
# effective_from < new.effective_from keeps the CHECK (effective_to > effective_from) true.
SUPERSEDE_SQL = """
    UPDATE documents old SET effective_to = new.effective_from
    FROM documents new
    WHERE new.id = %(id)s AND old.code = new.code AND old.id <> new.id
      AND old.effective_from < new.effective_from
      AND (old.effective_to IS NULL OR old.effective_to > new.effective_from)
"""


@dataclass(frozen=True)
class IngestTarget:
    id: int
    title: str
    file_path: str


class DocumentRepo:
    def get_target(self, doc_id: int) -> IngestTarget | None:
        with get_conn() as conn:
            row = conn.execute(
                "SELECT id, title, file_path FROM documents WHERE id = %s", (doc_id,)
            ).fetchone()
        return IngestTarget(*row) if row else None

    def mark_processing(self, doc_id: int) -> None:
        with get_conn() as conn:
            conn.execute(
                "UPDATE documents SET status = 'processing', error_message = NULL WHERE id = %s",
                (doc_id,),
            )
            conn.commit()

    def finish_ready(self, doc_id: int, prepared: PreparedDoc, *, supersede: bool = False) -> None:
        """Chunks + status in ONE transaction: either the document is ready with all its
        chunks, or nothing changed (no half-ingested documents in search).

        supersede=True (new version uploaded by admin): in the SAME transaction, older versions
        of this code still open on the new effective_from get effective_to = that date.
        Done here, not at upload: if the new file fails, the old version stays in force."""
        with get_conn() as conn, conn.transaction():
            store.replace_chunks(conn, doc_id, prepared.chunks, prepared.vectors)
            conn.execute(
                "UPDATE documents SET status = 'ready', error_message = NULL, page_count = %s"
                " WHERE id = %s",
                (prepared.page_count, doc_id),
            )
            if supersede:
                conn.execute(SUPERSEDE_SQL, {"id": doc_id})

    def mark_failed(self, doc_id: int, message: str) -> None:
        with get_conn() as conn, conn.transaction():
            store.delete_chunks(conn, doc_id)  # never leave stale chunks searchable
            conn.execute(
                "UPDATE documents SET status = 'failed', error_message = %s WHERE id = %s",
                (message, doc_id),
            )
