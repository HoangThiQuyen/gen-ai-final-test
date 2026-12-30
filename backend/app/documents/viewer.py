"""Read side for the citation viewer: document metadata + the text of one page.

Page text is re-read from the original file (same loader as ingest), not rebuilt from chunks:
chunks overlap, so gluing them would repeat sentences. Documents without pages (DOCX, MD,
TXT) have a single "page 1" holding the whole text.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path

from app.db import get_conn
from app.permissions import Principal, sql_predicate
from rag_core.ingest.loaders import LoadedDoc, Section, load


@dataclass(frozen=True)
class DocMeta:
    id: int
    code: str
    title: str
    version: int
    department: str
    visibility: str
    effective_from: date
    effective_to: date | None
    status: str
    file_path: str
    mime_type: str
    page_count: int | None


@dataclass(frozen=True)
class LibraryRow:
    id: int
    code: str
    title: str
    version: int
    department: str
    visibility: str
    effective_from: date
    effective_to: date | None
    mime_type: str
    page_count: int | None


class ViewerRepo:
    def list_readable(self, user: Principal) -> list[LibraryRow]:
        """Every READY document version this user may read. The permission check is the same
        SQL predicate the search uses, inside WHERE: a forbidden document's title never leaves
        the database (listing titles would already leak "there is a salary table")."""
        acl, params = sql_predicate(user, alias="d")
        with get_conn() as conn:
            rows = conn.execute(
                f"""SELECT d.id, d.code, d.title, d.version, d.department, d.visibility,
                           d.effective_from, d.effective_to, d.mime_type, d.page_count
                    FROM documents d
                    WHERE d.status = 'ready' AND {acl}
                    ORDER BY d.department, d.code, d.version DESC""",
                params,
            ).fetchall()
        return [LibraryRow(*r) for r in rows]

    def get_meta(self, doc_id: int) -> DocMeta | None:
        with get_conn() as conn:
            row = conn.execute(
                """SELECT id, code, title, version, department, visibility, effective_from,
                          effective_to, status, file_path, mime_type, page_count
                   FROM documents WHERE id = %s""",
                (doc_id,),
            ).fetchone()
        return DocMeta(*row) if row else None


def safe_path(storage_root: Path, file_path: str) -> Path | None:
    """Resolve a stored relative path; None if it escapes storage_root or is missing."""
    root = storage_root.resolve()
    p = (root / file_path).resolve()
    if not p.is_relative_to(root) or not p.is_file():
        return None
    return p


@lru_cache(maxsize=32)
def _load_cached(path: str, mtime_ns: int) -> LoadedDoc:  # mtime in the key: file change -> reload
    return load(path)


def page_sections(path: Path, page: int) -> list[Section] | None:
    """Sections on `page` (1-based). None if the page does not exist."""
    doc = _load_cached(str(path), path.stat().st_mtime_ns)
    if doc.page_count is None:  # not paged: page 1 = everything
        return list(doc.sections) if page == 1 else None
    if not 1 <= page <= doc.page_count:
        return None
    return [s for s in doc.sections if s.page == page]


# Headings that make poor questions ("What is the purpose of this document?").
_GENERIC = re.compile(
    r"mục đích|phạm vi|căn cứ|định nghĩa|thuật ngữ|hiệu lực|lịch sử|giới thiệu|tổng quan|"
    r"liên hệ|phụ lục|tài liệu liên quan|thi hành|thay đổi|câu hỏi thường gặp|nguyên tắc chung|"
    r"ví dụ|ghi chú|việc cần làm|thành phần|người tham dự|mã tài liệu",
    re.IGNORECASE,
)
_NUMBER = re.compile(r"^\s*(\d+(\.\d+)*\.?|[IVX]+\.|[-•*])\s*")
_ASKED = re.compile(r"^(hỏi|h|q)\s*:\s*", re.IGNORECASE)
_TOPIC_NOUNS = ("quy định", "quy trình", "chính sách", "hướng dẫn", "bảng", "quy tắc")


def _sentence_case(t: str) -> str:
    return t[:1] + t[1:].lower() if t.isupper() else t


def _lower_first(t: str) -> str:
    # "Số ngày phép" -> "số ngày phép", but keep acronyms like "VPN", "CRM"
    return t[:1].lower() + t[1:] if len(t) > 1 and t[1].islower() else t


def suggest_questions(path: Path, n: int = 3) -> list[str]:
    """Up to n starter questions for ONE document, free (no LLM) and answerable from it:
    1) questions already written in the document (FAQ lines ending with "?");
    2) otherwise built from its biggest, non-generic section headings."""
    doc = _load_cached(str(path), path.stat().st_mtime_ns)
    asked: list[str] = []
    sizes: dict[str, int] = {}
    order: list[str] = []
    for s in doc.sections:
        for line in [s.section or "", *s.text.splitlines()]:
            q = _ASKED.sub("", _NUMBER.sub("", line.strip()))
            if q.endswith("?") and 20 <= len(q) <= 120 and q not in asked:  # <20: "P2 thì sao?"
                asked.append(q)
        if not s.section:
            continue
        title = _sentence_case(_NUMBER.sub("", s.section).strip().rstrip(":"))
        if title.endswith("?") or not 4 <= len(title) <= 80 or _GENERIC.search(title):
            continue
        if title not in sizes:
            order.append(title)
        sizes[title] = sizes.get(title, 0) + len(s.text.split())

    out = asked[:n]
    best = set(sorted(order, key=lambda t: sizes[t], reverse=True)[: n - len(out)])
    for t in (t for t in order if t in best):
        if t.lower().startswith(_TOPIC_NOUNS):
            out.append(f"{t} gồm những nội dung gì?")
        else:
            out.append(f"Tài liệu quy định gì về {_lower_first(t)}?")
    return out
