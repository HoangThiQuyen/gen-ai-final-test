"""Library + citation viewer:
  GET /documents                    the documents the caller may read (filtered in SQL)
  GET /documents/{id}/pages/{page}  one page of text
  GET /documents/{id}/file          the original file
  GET /documents/{id}/suggestions   header + starter questions for "ask about this document"

Clicking a citation is NOT proof of access: anyone can type the URL. So both routes re-check
can_read on every call (case S-03). Order matters:
  1. unknown id                -> 404
  2. can_read is False         -> 403 with ONE generic message: no title, code or content
  3. not ready / page missing  -> 404 (only told to people allowed to see the document)
Expired versions stay viewable: an old answer may cite them; the UI shows effective dates.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.auth.deps import CurrentUser
from app.config import Settings, get_settings
from app.documents.validity import InForce, in_force
from app.documents.viewer import (
    DocMeta,
    ViewerRepo,
    page_sections,
    safe_path,
    suggest_questions,
)
from app.permissions import can_read
from rag_core.ingest.loaders import IngestError

router = APIRouter(prefix="/documents", tags=["documents"])

FORBIDDEN = "Bạn không có quyền xem tài liệu này"
NOT_FOUND = "Không tìm thấy tài liệu hoặc trang này"


def get_viewer_repo() -> ViewerRepo:
    return ViewerRepo()


RepoDep = Annotated[ViewerRepo, Depends(get_viewer_repo)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


class SectionOut(BaseModel):
    section: str | None
    text: str


class PageOut(BaseModel):
    document_id: int
    code: str
    title: str
    version: int
    effective_from: date
    effective_to: date | None
    page: int
    page_count: int | None  # None = document without pages (DOCX/MD/TXT)
    in_force: InForce  # vs AS_OF_DATE, for the UI label
    sections: list[SectionOut]


FORMATS = {
    "application/pdf": "PDF",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "DOCX",
    "text/markdown": "MD",
    "text/plain": "TXT",
}


class LibraryItem(BaseModel):
    id: int
    code: str
    title: str
    version: int
    department: str
    visibility: str
    effective_from: date
    effective_to: date | None
    in_force: InForce
    format: str
    page_count: int | None


@router.get("")
def list_library(user: CurrentUser, repo: RepoDep, settings: SettingsDep) -> list[LibraryItem]:
    """All versions (current, expired, upcoming) so the UI can filter; only readable ones."""
    as_of = date.fromisoformat(settings.as_of_date)
    return [
        LibraryItem(
            id=r.id, code=r.code, title=r.title, version=r.version, department=r.department,
            visibility=r.visibility, effective_from=r.effective_from, effective_to=r.effective_to,
            in_force=in_force(r.effective_from, r.effective_to, as_of),
            format=FORMATS.get(r.mime_type, "?"), page_count=r.page_count,
        )
        for r in repo.list_readable(user)
    ]


def _readable_doc(doc_id: int, user, repo: ViewerRepo) -> DocMeta:
    doc = repo.get_meta(doc_id)
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND)
    if not can_read(user, doc.department, doc.visibility):
        raise HTTPException(status.HTTP_403_FORBIDDEN, FORBIDDEN)
    if doc.status != "ready":
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND)
    return doc


@router.get("/{doc_id}/pages/{page}")
def get_page(doc_id: int, page: int, user: CurrentUser, repo: RepoDep,
             settings: SettingsDep) -> PageOut:
    doc = _readable_doc(doc_id, user, repo)
    path = safe_path(settings.storage_root, doc.file_path)
    if path is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND)
    try:
        sections = page_sections(path, page)
    except IngestError:  # file changed/corrupted after ingest
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND) from None
    if sections is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND)
    return PageOut(
        document_id=doc.id, code=doc.code, title=doc.title, version=doc.version,
        effective_from=doc.effective_from, effective_to=doc.effective_to, page=page,
        page_count=doc.page_count, in_force=in_force(doc.effective_from, doc.effective_to,
                                                  date.fromisoformat(settings.as_of_date)),
        sections=[SectionOut(section=s.section, text=s.text) for s in sections],
    )


@router.get("/{doc_id}/file")
def get_file(doc_id: int, user: CurrentUser, repo: RepoDep,
             settings: SettingsDep) -> FileResponse:
    doc = _readable_doc(doc_id, user, repo)
    path = safe_path(settings.storage_root, doc.file_path)
    if path is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND)
    # Download name built from metadata, never from the uploader's original file name.
    return FileResponse(path, media_type=doc.mime_type,
                        filename=f"{doc.code}_v{doc.version}{path.suffix}",
                        content_disposition_type="inline",
                        headers={"Cache-Control": "private, no-store"})


class Suggestions(BaseModel):
    document_id: int
    code: str
    title: str
    version: int
    in_force: InForce
    questions: list[str]


@router.get("/{doc_id}/suggestions")
def get_suggestions(doc_id: int, user: CurrentUser, repo: RepoDep,
                    settings: SettingsDep) -> Suggestions:
    """Same permission rules as the viewer (403 with no title for forbidden documents)."""
    doc = _readable_doc(doc_id, user, repo)
    path = safe_path(settings.storage_root, doc.file_path)
    try:
        questions = suggest_questions(path) if path else []
    except IngestError:
        questions = []
    return Suggestions(
        document_id=doc.id, code=doc.code, title=doc.title, version=doc.version,
        in_force=in_force(doc.effective_from, doc.effective_to,
                          date.fromisoformat(settings.as_of_date)),
        questions=questions,
    )
