"""File -> list of Sections (text + page + section heading), ready for the chunker.

Citations need to point somewhere precise, so loaders keep:
  - page    : PDF page number (1-based). None for MD/TXT/DOCX (no real pages).
  - section : nearest heading above the text, e.g. "4.1. Số ngày phép năm".

Errors are raised as IngestError with a stable `code`, so the app can show a friendly,
translated message (status=failed + error_message) instead of a stack trace.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from rag_core.interfaces import RagCoreError

SUPPORTED = {".pdf", ".docx", ".md", ".txt"}

# "4. Tiêu đề", "4.1. Tiêu đề" (dot required: "14 ngày phép" must NOT look like a heading)
_NUMBERED_HEADING = re.compile(r"^\d+(\.\d+)*\.\s+\S.{0,120}$")
_MD_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")


class IngestError(RagCoreError):
    """code: unsupported_format | empty | corrupt"""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Section:
    text: str
    page: int | None = None
    section: str | None = None


@dataclass(frozen=True)
class LoadedDoc:
    sections: list[Section]
    page_count: int | None = None


def load(path: str | Path) -> LoadedDoc:
    p = Path(path)
    ext = p.suffix.lower()
    if ext not in SUPPORTED:
        raise IngestError("unsupported_format", f"unsupported file type: {ext or 'none'}")
    if not p.exists() or p.stat().st_size == 0:
        raise IngestError("empty", "file is empty")
    loader = {".pdf": _load_pdf, ".docx": _load_docx, ".md": _load_md, ".txt": _load_txt}[ext]
    doc = loader(p)
    if not any(s.text.strip() for s in doc.sections):
        raise IngestError("empty", "no text could be extracted (scanned PDF or empty file?)")
    return doc


# ---------- PDF: one Section per page ----------

def _load_pdf(p: Path) -> LoadedDoc:
    import pymupdf  # local import: only needed for PDFs

    try:
        pdf = pymupdf.open(p)
    except Exception as exc:  # PyMuPDF raises several types for broken files
        raise IngestError("corrupt", f"cannot open PDF: {type(exc).__name__}") from exc
    if pdf.page_count == 0:  # PyMuPDF "repairs" broken files into 0 pages instead of failing
        pdf.close()
        raise IngestError("corrupt", "PDF has no readable pages (file is damaged)")
    sections: list[Section] = []
    current: str | None = None  # heading carried over from the previous page
    try:
        for i, page in enumerate(pdf, start=1):
            lines = [ln for ln in page.get_text().splitlines() if ln.strip()]
            lines = [ln for ln in lines if not re.fullmatch(r"\s*Trang \d+\s*", ln)]  # footer
            parts, current = _split_with_state("\n".join(lines), _txt_heading, current)
            sections.extend(Section(x.text, page=i, section=x.section) for x in parts)
        count = pdf.page_count
    except Exception as exc:
        raise IngestError("corrupt", f"cannot read PDF: {type(exc).__name__}") from exc
    finally:
        pdf.close()
    return LoadedDoc(sections, page_count=count)


# ---------- DOCX: split at Heading styles, keep tables in reading order ----------

def _load_docx(p: Path) -> LoadedDoc:
    import docx
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    try:
        d = docx.Document(str(p))
    except Exception as exc:
        raise IngestError("corrupt", f"cannot open DOCX: {type(exc).__name__}") from exc

    sections: list[Section] = []
    heading: str | None = None
    buf: list[str] = []

    def flush() -> None:
        if any(x.strip() for x in buf):
            sections.append(Section("\n".join(buf).strip(), section=heading))
        buf.clear()

    for child in d.element.body.iterchildren():  # body order = reading order
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            para = Paragraph(child, d)
            text = para.text.strip()
            style = (para.style.name if para.style is not None else "") or ""
            if text and (style.startswith("Heading") or style == "Title"):
                flush()
                heading = text
                buf.append(text)
            elif text:
                buf.append(text)
        elif tag == "tbl":
            for row in Table(child, d).rows:  # a row becomes "cell | cell | cell"
                cells = [c.text.strip() for c in row.cells]
                if any(cells):
                    buf.append(" | ".join(cells))
    flush()
    return LoadedDoc(sections)


# ---------- Markdown / TXT: split at headings ----------

def _read_text(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise IngestError("corrupt", "file is not valid UTF-8 text") from exc


def _load_md(p: Path) -> LoadedDoc:
    return LoadedDoc(_split(_read_text(p), _md_heading))


def _load_txt(p: Path) -> LoadedDoc:
    return LoadedDoc(_split(_read_text(p), _txt_heading))


def _md_heading(line: str) -> str | None:
    m = _MD_HEADING.match(line.strip())
    return m.group(2).strip() if m else None


def _txt_heading(line: str) -> str | None:
    s = line.strip()
    if _NUMBERED_HEADING.match(s) and len(s) <= 80 and not s.endswith((".", ":", ";")):
        return s
    if 3 <= len(s) <= 80 and s.isupper() and any(ch.isalpha() for ch in s):
        return s
    return None


def _split(text: str, heading_of) -> list[Section]:
    return _split_with_state(text, heading_of, None)[0]


def _split_with_state(
    text: str, heading_of, heading: str | None
) -> tuple[list[Section], str | None]:
    """Cut text at heading lines. Returns sections + the last heading (for the next page)."""
    sections: list[Section] = []
    buf: list[str] = []
    for line in text.splitlines():
        h = heading_of(line)
        if h is not None:
            if "".join(buf).strip():
                sections.append(Section("\n".join(buf).strip(), section=heading))
            # keep the heading words in the text too: a mis-detected heading never loses content
            buf, heading = [h], h
        else:
            buf.append(line)
    if "".join(buf).strip():
        sections.append(Section("\n".join(buf).strip(), section=heading))
    return sections, heading
