"""Try retrieval by hand:  uv run python backend/scripts/try_search.py minh.sales "lương bậc L3"

Read-only: one embedding call (~0 cost) + one SELECT. Shows what each user is allowed to find.
"""

import sys
from datetime import date

from app.auth import repo
from app.config import get_settings
from app.db import get_conn
from app.permissions import Principal, to_access_filter
from app.providers import get_embedder
from rag_core.retrieval import retrieve


def main(username: str, question: str) -> None:
    row = repo.get_user_by_email(f"{username}@saomai.vn")
    if row is None:
        sys.exit(f"unknown user {username}")
    user = Principal(row.id, row.department, row.role)
    as_of = date.fromisoformat(get_settings().as_of_date)
    with get_conn() as conn:
        hits = retrieve(conn, get_embedder(), question, access=to_access_filter(user), as_of=as_of)
    print(f"{username} ({user.department}/{user.role}) asks: {question!r}  as_of={as_of}")
    for i, h in enumerate(hits, 1):
        where = f"p.{h.page}" if h.page else (h.section or "")[:30]
        print(f"  {i}. {h.score:.3f}  {h.code} v{h.version}  {where:32} {h.content[:60]!r}")


if __name__ == "__main__":
    main(sys.argv[1], " ".join(sys.argv[2:]))
