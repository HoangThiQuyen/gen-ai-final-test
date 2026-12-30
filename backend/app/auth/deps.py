"""FastAPI dependencies: who is calling? Every protected route uses one of these."""

from __future__ import annotations

from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, status

from app.auth import repo
from app.auth.security import COOKIE_NAME, decode_token
from app.permissions import Principal

_UNAUTHORIZED = HTTPException(status.HTTP_401_UNAUTHORIZED, "Bạn cần đăng nhập")


def get_current_user(
    token: str | None = Cookie(default=None, alias=COOKIE_NAME),
) -> Principal:
    """Identity comes ONLY from the httpOnly cookie -> DB. Never from the request body."""
    user_id = decode_token(token) if token else None
    if user_id is None:
        raise _UNAUTHORIZED
    row = repo.get_user_by_id(user_id)
    if row is None:  # user deleted after the token was issued
        raise _UNAUTHORIZED
    return Principal(user_id=row.id, department=row.department, role=row.role)


CurrentUser = Annotated[Principal, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> Principal:
    if not user.is_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ quản trị viên được thực hiện thao tác này")
    return user


AdminUser = Annotated[Principal, Depends(require_admin)]
