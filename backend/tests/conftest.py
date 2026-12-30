"""Test settings: never depend on the developer's .env (env vars override .env)."""

import os

os.environ["JWT_SECRET"] = "test-only-secret-0123456789abcdef-0123456789"
os.environ["LLM_MODE"] = "mock"
os.environ["OPENAI_API_KEY"] = ""
