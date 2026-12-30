"""GET /health: is the DB up, is OpenAI configured, is the index ready?

Returns 200 when the DB answers (so `docker compose up` can be checked),
503 when the DB is down. `index_ready` is false until at least one document is ready;
/chat will use that to return 503 (Phase 2).
"""

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.db import get_conn

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> JSONResponse:
    s = get_settings()
    checks: dict[str, object] = {
        "openai_configured": s.llm_mode == "mock" or bool(s.openai_api_key),
        "llm_mode": s.llm_mode,
    }
    try:
        with get_conn() as conn:
            checks["pgvector"] = (
                conn.execute("SELECT 1 FROM pg_extension WHERE extname = 'vector'").fetchone()
                is not None
            )
            ready = conn.execute("SELECT count(*) FROM documents WHERE status = 'ready'").fetchone()
            checks["ready_documents"] = ready[0] if ready else 0
        checks["db"] = "ok"
    except Exception as exc:  # noqa: BLE001 - report, never crash /health
        checks["db"] = "down"
        checks["error"] = type(exc).__name__  # no connection string or details leaked
        return JSONResponse({"status": "unhealthy", **checks}, status_code=503)

    checks["index_ready"] = checks["ready_documents"] > 0
    return JSONResponse({"status": "ok", **checks}, status_code=200)
