"""rag-core: reusable RAG building blocks.

Rules (see plan "Thiết kế để dùng lại"):
- No FastAPI imports, no notion of user or department.
- Every search function takes a required AccessFilter.
- LLM and embeddings sit behind small interfaces (OpenAI + mock).

Modules are added in Phase 2.
"""

__version__ = "0.1.0"
