"""POST /auth/login, POST /auth/logout, GET /me."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response, status
from pydantic import BaseModel, ConfigDict, Field

from app.auth import repo
from app.auth.deps import CurrentUser
from app.auth.security import COOKIE_NAME, TOKEN_TTL, create_token, verify_password
from app.config import get_settings

router = APIRouter(tags=["auth"])


class LoginRequest(BaseModel):
    # extra="forbid": a client sending {"role": "admin"} gets 422 instead of being trusted.
    model_config = ConfigDict(extra="forbid")
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class MeResponse(BaseModel):
    id: int
    email: str
    full_name: str
    department: str
    role: str


@router.post("/auth/login", response_model=MeResponse)
def login(body: LoginRequest, response: Response) -> MeResponse:
    row = repo.get_user_by_email(body.email.strip().lower())
    # Always run bcrypt (dummy hash if no user) and give ONE message for both cases.
    if not verify_password(body.password, row.password_hash if row else None) or row is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Email hoặc mật khẩu không đúng")
    response.set_cookie(
        COOKIE_NAME,
        create_token(row.id),
        max_age=int(TOKEN_TTL.total_seconds()),
        httponly=True,  # JavaScript cannot read it -> an XSS bug cannot steal the token
        samesite="lax",  # not sent on cross-site POSTs -> basic CSRF protection
        secure=get_settings().cookie_secure,
        path="/",
    )
    return MeResponse(**{k: getattr(row, k) for k in MeResponse.model_fields})


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response, _: CurrentUser) -> None:
    response.delete_cookie(COOKIE_NAME, path="/")


@router.get("/me", response_model=MeResponse)
def me(user: CurrentUser) -> MeResponse:
    row = repo.get_user_by_id(user.user_id)
    assert row is not None  # get_current_user already checked
    return MeResponse(**{k: getattr(row, k) for k in MeResponse.model_fields})
