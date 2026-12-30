"""FastAPI entry point: create app, open DB pool, mount routers."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db import close_pool, open_pool
from app.routers import admin_documents, admin_users, auth, chat, documents, health


@asynccontextmanager
async def lifespan(_: FastAPI):
    open_pool()
    yield
    close_pool()


app = FastAPI(title="Sao Mai Knowledge Assistant", version="0.1.0", lifespan=lifespan)
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(admin_documents.router)
app.include_router(admin_users.router)
app.include_router(chat.router)
app.include_router(documents.router)
