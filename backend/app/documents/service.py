"""Ingest orchestration: pending -> processing -> ready | failed (+ friendly reason).

Runs in a FastAPI BackgroundTask after upload, or synchronously from seed.py.
Never raises: every failure ends as status=failed with a Vietnamese message for the admin
screen. Technical details go to the log, not to the UI.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Protocol

from app.documents.repo import IngestTarget
from rag_core.ingest.loaders import IngestError
from rag_core.ingest.pipeline import PreparedDoc, prepare
from rag_core.interfaces import Embedder, EmbeddingError

log = logging.getLogger(__name__)

INGEST_MESSAGES = {
    "unsupported_format": "Định dạng file không được hỗ trợ. Chỉ nhận PDF, DOCX, MD, TXT.",
    "empty": "File rỗng hoặc không đọc được chữ (có thể là PDF dạng ảnh scan).",
    "corrupt": "File bị hỏng, không mở được. Hãy kiểm tra lại file gốc.",
}
EMBEDDING_FAILED = "Không tạo được chỉ mục do dịch vụ AI đang lỗi. Hãy thử xử lý lại sau."
UNKNOWN_FAILED = "Lỗi không xác định khi xử lý tài liệu. Hãy liên hệ quản trị hệ thống."


class Repo(Protocol):
    def get_target(self, doc_id: int) -> IngestTarget | None: ...
    def mark_processing(self, doc_id: int) -> None: ...
    def finish_ready(
        self, doc_id: int, prepared: PreparedDoc, *, supersede: bool = False
    ) -> None: ...
    def mark_failed(self, doc_id: int, message: str) -> None: ...


def process_document(
    doc_id: int, repo: Repo, embedder: Embedder, storage_root: Path, *, supersede: bool = False
) -> str:
    """Returns the final status ('ready' | 'failed').
    supersede=True: a new version; older versions are closed only if this one becomes ready."""
    target = repo.get_target(doc_id)
    if target is None:
        log.warning("ingest: document %s not found", doc_id)
        return "failed"
    repo.mark_processing(doc_id)
    try:
        prepared = prepare(storage_root / target.file_path, target.title, embedder)
        repo.finish_ready(doc_id, prepared, supersede=supersede)
        log.info("ingest: document %s ready, %d chunks", doc_id, len(prepared.chunks))
        return "ready"
    except IngestError as exc:
        message = INGEST_MESSAGES.get(exc.code, UNKNOWN_FAILED)
        log.info("ingest: document %s failed (%s): %s", doc_id, exc.code, exc)
    except EmbeddingError as exc:
        message = EMBEDDING_FAILED
        log.warning("ingest: document %s embedding failed: %s", doc_id, exc)
    except Exception:
        message = UNKNOWN_FAILED
        log.exception("ingest: document %s crashed", doc_id)
    repo.mark_failed(doc_id, message)
    return "failed"
