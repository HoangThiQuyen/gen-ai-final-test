"""SQL for the admin documents screen (list + create). Separate from ingest repo so
tests can fake each side independently."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

import psycopg

from app.db import get_conn
from rag_core import store

# Columns an admin may change with PATCH. code/version/status/file are never editable.
EDITABLE = ("title", "department", "visibility", "effective_from", "effective_to")


class DuplicateVersion(Exception):
    """(code, version) already exists: two admins uploaded a new version at the same time."""


@dataclass(frozen=True)
class NewDocument:
    code: str
    title: str
    department: str
    visibility: str
    effective_from: date
    effective_to: date | None
    file_path: str
    mime_type: str
    uploaded_by: int
    version: int = 1


@dataclass(frozen=True)
class DocumentRow:
    id: int
    code: str
    title: str
    version: int
    department: str
    visibility: str
    effective_from: date
    effective_to: date | None
    status: str
    error_message: str | None
    page_count: int | None
    chunk_count: int
    created_at: datetime


class AdminDocsRepo:
    def list_documents(self) -> list[DocumentRow]:
        with get_conn() as conn:
            rows = conn.execute(
                """
                SELECT d.id, d.code, d.title, d.version, d.department, d.visibility,
                       d.effective_from, d.effective_to, d.status, d.error_message,
                       d.page_count, count(c.id) AS chunk_count, d.created_at
                FROM documents d LEFT JOIN chunks c ON c.document_id = d.id
                GROUP BY d.id
                ORDER BY d.code, d.version
                """
            ).fetchall()
        return [DocumentRow(*r) for r in rows]

    def get_document(self, doc_id: int) -> DocumentRow | None:
        return next((d for d in self.list_documents() if d.id == doc_id), None)

    def code_exists(self, code: str) -> bool:
        with get_conn() as conn:
            row = conn.execute("SELECT 1 FROM documents WHERE code = %s LIMIT 1", (code,))
            return row.fetchone() is not None

    def versions(self, code: str) -> list[DocumentRow]:
        return [d for d in self.list_documents() if d.code == code]

    def insert_document(self, doc: NewDocument) -> int:
        try:
            return self._insert(doc)
        except psycopg.errors.UniqueViolation:
            raise DuplicateVersion(doc.code, doc.version) from None

    def update_document(self, doc_id: int, changes: dict[str, object]) -> None:
        cols = [c for c in changes if c in EDITABLE]  # whitelist: never interpolate user keys
        if not cols:
            return
        sets = ", ".join(f"{c} = %({c})s" for c in cols)
        with get_conn() as conn:
            conn.execute(f"UPDATE documents SET {sets} WHERE id = %(id)s",
                         {**{c: changes[c] for c in cols}, "id": doc_id})
            conn.commit()

    def delete_document(self, doc_id: int) -> str | None:
        """Chunks + row in ONE transaction (search can never see chunks of a deleted doc).
        Returns the stored file_path so the caller can remove the file after commit."""
        with get_conn() as conn, conn.transaction():
            store.delete_chunks(conn, doc_id)
            row = conn.execute(
                "DELETE FROM documents WHERE id = %s RETURNING file_path", (doc_id,)
            ).fetchone()
        return row[0] if row else None

    def _insert(self, doc: NewDocument) -> int:
        with get_conn() as conn:
            row = conn.execute(
                """
                INSERT INTO documents (code, title, version, department, visibility,
                    effective_from, effective_to, file_path, mime_type, uploaded_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id
                """,
                (doc.code, doc.title, doc.version, doc.department, doc.visibility,
                 doc.effective_from, doc.effective_to, doc.file_path, doc.mime_type,
                 doc.uploaded_by),
            ).fetchone()
            conn.commit()
        return row[0]
