"""Seed demo data. Safe to run many times (upsert by email).

    # from the host (DB port 5432 exposed by docker compose)
    uv run python data/seed.py
    # or inside the api container
    docker compose exec api python /repo/data/seed.py

1) the 6 accounts from data/COMPANY.md
2) every row of data/docs/manifest.csv -> documents row + ingest (load, chunk, embed).
   Already-ready documents are skipped, failed ones are retried.

    python data/seed.py --users-only   # skip documents (no OpenAI call)
"""

from __future__ import annotations

import csv
import os
import sys
import time
from pathlib import Path

from app.auth.security import hash_password
from app.config import get_settings
from app.db import get_conn
from app.documents.repo import DocumentRepo
from app.documents.service import process_document
from app.providers import get_embedder

MANIFEST = Path(__file__).resolve().parent / "docs" / "manifest.csv"
MIME = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".md": "text/markdown",
    ".txt": "text/plain",
}

# username, full name, department, role  (keep in sync with data/COMPANY.md)
USERS = [
    ("admin", "Trần Quốc Bảo", "IT", "admin"),
    ("thu.hr", "Phạm Minh Thu", "HR", "manager"),
    ("lan.hr", "Nguyễn Thị Lan", "HR", "employee"),
    ("hung.sales", "Lê Văn Hùng", "Sales", "manager"),
    ("minh.sales", "Trần Đức Minh", "Sales", "employee"),
    ("khoa.it", "Võ Đăng Khoa", "IT", "employee"),
]
EMAIL_DOMAIN = "saomai.vn"


def seed_users() -> None:
    password = os.getenv("SEED_PASSWORD", "123456")  # demo only, see README
    with get_conn() as conn:
        for username, full_name, dept, role in USERS:
            conn.execute(
                """
                INSERT INTO users (email, password_hash, full_name, department, role)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (email) DO UPDATE
                SET password_hash = EXCLUDED.password_hash,
                    full_name = EXCLUDED.full_name,
                    department = EXCLUDED.department,
                    role = EXCLUDED.role
                """,
                (f"{username}@{EMAIL_DOMAIN}", hash_password(password), full_name, dept, role),
            )
        conn.commit()
    print(f"seeded {len(USERS)} users (password from SEED_PASSWORD, default 123456)")


def seed_documents() -> None:
    settings = get_settings()
    if settings.llm_mode == "real" and not settings.openai_api_key:
        sys.exit("OPENAI_API_KEY is empty: set it in .env, or use LLM_MODE=mock")
    embedder, repo = get_embedder(), DocumentRepo()
    rows = list(csv.DictReader(MANIFEST.open(encoding="utf-8")))
    with get_conn() as conn:
        admin_id = conn.execute("SELECT id FROM users WHERE role = 'admin' LIMIT 1").fetchone()[0]

    started, counts = time.monotonic(), {"ready": 0, "failed": 0, "skipped": 0}
    for r in rows:
        with get_conn() as conn:
            existing = conn.execute(
                "SELECT id, status FROM documents WHERE code = %s AND version = %s",
                (r["code"], int(r["version"])),
            ).fetchone()
            if existing and existing[1] == "ready":
                counts["skipped"] += 1
                continue
            if existing:
                doc_id = existing[0]
            else:
                doc_id = conn.execute(
                    """
                    INSERT INTO documents (code, title, version, department, visibility,
                        effective_from, effective_to, file_path, mime_type, uploaded_by)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id
                    """,
                    (
                        r["code"], r["title"], int(r["version"]), r["department"],
                        r["visibility"], r["effective_from"], r["effective_to"] or None,
                        f"data/docs/{r['file']}", MIME[Path(r["file"]).suffix.lower()], admin_id,
                    ),
                ).fetchone()[0]
                conn.commit()
        status = process_document(doc_id, repo, embedder, settings.storage_root)
        counts[status] += 1
        print(f"  {status:7} {r['code']} v{r['version']}  {r['file']}")

    with get_conn() as conn:
        n_chunks = conn.execute("SELECT count(*) FROM chunks").fetchone()[0]
    print(
        f"documents: {counts}  chunks in DB: {n_chunks}  "
        f"({time.monotonic() - started:.1f}s, embedder={embedder.model})"
    )


if __name__ == "__main__":
    seed_users()
    if "--users-only" not in sys.argv:
        seed_documents()
