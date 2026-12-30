# Build context = repo root (needs the uv workspace: rag-core + backend).
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.12.17 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=/opt/venv PATH="/opt/venv/bin:$PATH"
WORKDIR /repo
COPY pyproject.toml uv.lock .python-version ./
COPY packages/rag-core packages/rag-core
COPY backend backend
RUN uv sync --frozen --no-dev --package backend
WORKDIR /repo/backend
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
