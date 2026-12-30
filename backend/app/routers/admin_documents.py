"""Admin documents: list, upload, new version, edit metadata, delete.

  GET    /admin/documents                 list + status
  POST   /admin/documents                 upload a new document (new code)
  POST   /admin/documents/{id}/versions   upload version n+1 of the same code
  PATCH  /admin/documents/{id}            title / department / visibility / dates
  DELETE /admin/documents/{id}            row + chunks in one transaction (+ uploaded file)

Upload returns 201 at once with status=pending; ingest runs in a BackgroundTask and the
list shows processing -> ready | failed (+ reason). Admin only (AdminUser -> 403 otherwise).
"""

from __future__ import annotations

import re
import uuid
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict, Field

from app.auth.deps import AdminUser
from app.config import Settings, get_settings
from app.documents.admin_repo import AdminDocsRepo, DocumentRow, DuplicateVersion, NewDocument
from app.documents.repo import DocumentRepo
from app.documents.service import process_document
from app.documents.validity import InForce, in_force
from app.providers import get_embedder
from rag_core.interfaces import Embedder

router = APIRouter(prefix="/admin/documents", tags=["admin"])

MIME = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".md": "text/markdown",
    ".txt": "text/plain",
}
CODE_RE = re.compile(r"^[A-Z0-9][A-Z0-9-]{2,39}$")  # e.g. HR-POL-003


def get_admin_repo() -> AdminDocsRepo:
    return AdminDocsRepo()


def get_ingest_repo() -> DocumentRepo:
    return DocumentRepo()


AdminRepo = Annotated[AdminDocsRepo, Depends(get_admin_repo)]
IngestRepo = Annotated[DocumentRepo, Depends(get_ingest_repo)]
EmbedderDep = Annotated[Embedder, Depends(get_embedder)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


class DocumentOut(BaseModel):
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
    in_force: InForce  # vs AS_OF_DATE: current | expired | future

    @classmethod
    def of(cls, row: DocumentRow) -> DocumentOut:
        as_of = date.fromisoformat(get_settings().as_of_date)
        fields = {k: getattr(row, k) for k in cls.model_fields if k != "in_force"}
        return cls(**fields, in_force=in_force(row.effective_from, row.effective_to, as_of))


@router.get("", response_model=list[DocumentOut])
def list_documents(_: AdminUser, repo: AdminRepo) -> list[DocumentOut]:
    return [DocumentOut.of(r) for r in repo.list_documents()]


@router.post("", response_model=DocumentOut, status_code=201)
async def upload_document(
    admin: AdminUser,
    repo: AdminRepo,
    ingest_repo: IngestRepo,
    embedder: EmbedderDep,
    settings: SettingsDep,
    background: BackgroundTasks,
    file: Annotated[UploadFile, File()],
    code: Annotated[str, Form()],
    title: Annotated[str, Form(min_length=3, max_length=200)],
    department: Annotated[Literal["HR", "Sales", "IT"], Form()],
    visibility: Annotated[Literal["public", "department", "restricted"], Form()],
    effective_from: Annotated[date, Form()],
    effective_to: Annotated[date | None, Form()] = None,
) -> DocumentOut:
    code = code.strip().upper()
    if not CODE_RE.match(code):
        raise HTTPException(422, "Mã tài liệu chỉ gồm chữ in hoa, số và dấu '-', ví dụ HR-POL-003")
    if effective_to and effective_to <= effective_from:
        raise HTTPException(422, "Ngày hết hiệu lực phải sau ngày bắt đầu hiệu lực")
    _check_extension(file)
    if repo.code_exists(code):
        raise HTTPException(409, f"Mã {code} đã tồn tại. Hãy dùng chức năng tải phiên bản mới.")
    rel_path, mime = await _save_upload(file, settings)

    doc_id = repo.insert_document(
        NewDocument(code, title.strip(), department, visibility, effective_from, effective_to,
                    rel_path, mime, admin.user_id)
    )
    background.add_task(process_document, doc_id, ingest_repo, embedder, settings.storage_root)
    return _row_out(repo, doc_id)


@router.post("/{doc_id}/versions", response_model=DocumentOut, status_code=201)
async def upload_new_version(
    doc_id: int,
    admin: AdminUser,
    repo: AdminRepo,
    ingest_repo: IngestRepo,
    embedder: EmbedderDep,
    settings: SettingsDep,
    background: BackgroundTasks,
    file: Annotated[UploadFile, File()],
    effective_from: Annotated[date, Form()],
    title: Annotated[str | None, Form(min_length=3, max_length=200)] = None,
) -> DocumentOut:
    """New version of the document `doc_id` belongs to (any version id of that code works).
    Department/visibility are inherited: changing who can read is a separate, visible PATCH.
    Older versions are closed (effective_to = effective_from) only once this one is ready."""
    base = repo.get_document(doc_id)
    if base is None:
        raise HTTPException(404, NOT_FOUND)
    versions = repo.versions(base.code)
    latest = max(versions, key=lambda d: d.version)
    if effective_from <= max(d.effective_from for d in versions):
        raise HTTPException(422, "Ngày hiệu lực của bản mới phải sau ngày hiệu lực của các bản cũ")
    _check_extension(file)
    rel_path, mime = await _save_upload(file, settings)
    try:
        new_id = repo.insert_document(NewDocument(
            base.code, (title or latest.title).strip(), latest.department, latest.visibility,
            effective_from, None, rel_path, mime, admin.user_id, version=latest.version + 1,
        ))
    except DuplicateVersion:
        (settings.storage_root / rel_path).unlink(missing_ok=True)
        raise HTTPException(409, "Có người vừa tải phiên bản mới cho tài liệu này, hãy tải lại trang") from None
    background.add_task(process_document, new_id, ingest_repo, embedder, settings.storage_root,
                        supersede=True)
    return _row_out(repo, new_id)


class DocumentPatch(BaseModel):
    """Only the fields sent are changed. effective_to: null re-opens a closed version."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str | None = Field(default=None, min_length=3, max_length=200)
    department: Literal["HR", "Sales", "IT"] | None = None
    visibility: Literal["public", "department", "restricted"] | None = None
    effective_from: date | None = None
    effective_to: date | None = None


@router.patch("/{doc_id}", response_model=DocumentOut)
def patch_document(doc_id: int, body: DocumentPatch, _: AdminUser, repo: AdminRepo) -> DocumentOut:
    """Takes effect on the next search: permissions and dates are read from this row live."""
    row = repo.get_document(doc_id)
    if row is None:
        raise HTTPException(404, NOT_FOUND)
    changes = {k: getattr(body, k) for k in body.model_fields_set}
    for k in ("title", "department", "visibility", "effective_from"):
        if k in changes and changes[k] is None:
            raise HTTPException(422, f"Trường {k} không được để trống")
    start = changes.get("effective_from", row.effective_from)
    end = changes.get("effective_to", row.effective_to)  # key present with None = re-open
    if end is not None and end <= start:
        raise HTTPException(422, "Ngày hết hiệu lực phải sau ngày bắt đầu hiệu lực")
    repo.update_document(doc_id, changes)
    return _row_out(repo, doc_id)


@router.delete("/{doc_id}", status_code=204)
def delete_document(doc_id: int, _: AdminUser, repo: AdminRepo, settings: SettingsDep) -> None:
    row = repo.get_document(doc_id)
    if row is None:
        raise HTTPException(404, NOT_FOUND)
    if row.status in ("pending", "processing"):  # the background task still writes chunks
        raise HTTPException(409, "Tài liệu đang được xử lý, hãy chờ xong rồi xoá")
    file_path = repo.delete_document(doc_id)
    # Remove the file only from the uploads folder; seed files in data/docs are never touched.
    if file_path and Path(file_path).parts[:1] == (settings.upload_dir,):
        (settings.storage_root / file_path).unlink(missing_ok=True)


# ---------- helpers ----------

NOT_FOUND = "Không tìm thấy tài liệu"


def _row_out(repo: AdminDocsRepo, doc_id: int) -> DocumentOut:
    row = repo.get_document(doc_id)
    assert row is not None
    return DocumentOut.of(row)


def _check_extension(file: UploadFile) -> None:
    if Path(file.filename or "").suffix.lower() not in MIME:  # E-02: reject before storing
        raise HTTPException(415, "Định dạng file không được hỗ trợ. Chỉ nhận PDF, DOCX, MD, TXT.")


async def _save_upload(file: UploadFile, settings: Settings) -> tuple[str, str]:
    """Size/empty checks, then save under uploads/<random>.<ext>. -> (relative path, mime)."""
    ext = Path(file.filename or "").suffix.lower()
    data = await _read_limited(file, settings.max_upload_mb * 1024 * 1024)
    if not data:  # case E-02 (empty)
        raise HTTPException(400, "File rỗng, không có nội dung để xử lý.")
    # Never trust the client file name for the path: random name, fixed folder.
    rel_path = Path(settings.upload_dir) / f"{uuid.uuid4().hex}{ext}"
    dest = settings.storage_root / rel_path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    return str(rel_path), MIME[ext]


async def _read_limited(file: UploadFile, limit: int) -> bytes:
    """Read at most `limit` bytes; bigger -> 413 without loading the whole file in memory."""
    buf = bytearray()
    while chunk := await file.read(1024 * 1024):
        buf.extend(chunk)
        if len(buf) > limit:
            raise HTTPException(413, f"File quá lớn (tối đa {limit // (1024 * 1024)} MB).")
    return bytes(buf)
