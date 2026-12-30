"""Ask a full question by hand (retrieve + LLM answer):
    LLM_MODEL=gpt-6-luna uv run python backend/scripts/try_answer.py lan.hr "Phép năm bao nhiêu ngày?"
Costs one embedding + one LLM call. Writes nothing to the DB.
"""

import sys
import time
from datetime import date

from app.auth import repo
from app.config import get_settings
from app.db import get_conn
from app.permissions import Principal, to_access_filter
from app.providers import get_embedder, get_llm
from rag_core.answer import answer_question
from rag_core.retrieval import retrieve


def main(username: str, question: str) -> None:
    row = repo.get_user_by_email(f"{username}@saomai.vn")
    if row is None:
        sys.exit(f"unknown user {username}")
    user = Principal(row.id, row.department, row.role)
    as_of = date.fromisoformat(get_settings().as_of_date)
    t0 = time.monotonic()
    with get_conn() as conn:
        hits = retrieve(conn, get_embedder(), question, access=to_access_filter(user), as_of=as_of)
    res = answer_question(question, hits, get_llm())
    ms = int((time.monotonic() - t0) * 1000)
    print(f"\n{username}: {question}")
    print(f"  status={res.status}  model={res.model}  tokens={res.prompt_tokens}+"
          f"{res.completion_tokens}  {ms} ms  {('reason=' + res.reason) if res.reason else ''}")
    print(f"  {res.text}")
    for c in res.citations:
        where = f"trang {c.page}" if c.page else (c.section or "")
        print(f"    [{c.n}] {c.code} v{c.version} - {where}")


if __name__ == "__main__":
    main(sys.argv[1], " ".join(sys.argv[2:]))
