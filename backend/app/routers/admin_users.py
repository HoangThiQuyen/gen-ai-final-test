"""Admin users: list, create, edit (name / department / role / password), delete. Admin only.

Changes take effect on the user's NEXT request: get_current_user re-reads role and
department from the DB every time, and a deleted user's cookie gets 401.

Safety rules (an admin must not lock everyone out):
  - you cannot change your own role or delete yourself
  - the last admin cannot be demoted or deleted
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.auth.deps import AdminUser
from app.auth.security import hash_password
from app.users.repo import AdminUsersRepo, EmailTaken, UserListRow

router = APIRouter(prefix="/admin/users", tags=["admin"])

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
NOT_FOUND = "Không tìm thấy người dùng"
Dept = Literal["HR", "Sales", "IT"]
Role = Literal["admin", "manager", "employee"]


def get_users_repo() -> AdminUsersRepo:
    return AdminUsersRepo()


RepoDep = Annotated[AdminUsersRepo, Depends(get_users_repo)]


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    department: str
    role: str
    created_at: datetime

    @classmethod
    def of(cls, row: UserListRow) -> UserOut:
        return cls(**row.__dict__)


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    email: str = Field(max_length=254)
    full_name: str = Field(min_length=2, max_length=120)
    department: Dept
    role: Role
    password: str = Field(min_length=6, max_length=128)

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        v = v.lower()
        if not EMAIL_RE.match(v):
            raise ValueError("Email không hợp lệ")
        return v


class UserPatch(BaseModel):
    """Only fields sent are changed. `password` set = reset the password."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    department: Dept | None = None
    role: Role | None = None
    password: str | None = Field(default=None, min_length=6, max_length=128)


def _get(repo: AdminUsersRepo, user_id: int) -> UserListRow:
    row = repo.get_user(user_id)
    if row is None:
        raise HTTPException(404, NOT_FOUND)
    return row


def _guard_last_admin(repo: AdminUsersRepo, target: UserListRow) -> None:
    if target.role == "admin" and repo.count_admins() <= 1:
        raise HTTPException(409, "Phải còn ít nhất một quản trị viên trong hệ thống")


@router.get("", response_model=list[UserOut])
def list_users(_: AdminUser, repo: RepoDep) -> list[UserOut]:
    return [UserOut.of(u) for u in repo.list_users()]


@router.post("", response_model=UserOut, status_code=201)
def create_user(body: UserCreate, _: AdminUser, repo: RepoDep) -> UserOut:
    try:
        user_id = repo.create_user(body.email, hash_password(body.password), body.full_name,
                                   body.department, body.role)
    except EmailTaken:
        raise HTTPException(409, f"Email {body.email} đã được dùng") from None
    return UserOut.of(_get(repo, user_id))


@router.patch("/{user_id}", response_model=UserOut)
def patch_user(user_id: int, body: UserPatch, admin: AdminUser, repo: RepoDep) -> UserOut:
    target = _get(repo, user_id)
    changes = {k: getattr(body, k) for k in body.model_fields_set}
    if any(changes.get(k) is None for k in changes):
        raise HTTPException(422, "Không được để trống trường đã gửi")
    if "role" in changes and changes["role"] != target.role:
        if user_id == admin.user_id:
            raise HTTPException(409, "Bạn không thể tự đổi vai trò của chính mình")
        _guard_last_admin(repo, target)
    if "password" in changes:
        changes["password_hash"] = hash_password(changes.pop("password"))
    repo.update_user(user_id, changes)
    return UserOut.of(_get(repo, user_id))


@router.delete("/{user_id}", status_code=204)
def delete_user(user_id: int, admin: AdminUser, repo: RepoDep) -> None:
    target = _get(repo, user_id)
    if user_id == admin.user_id:
        raise HTTPException(409, "Bạn không thể tự xoá tài khoản của chính mình")
    _guard_last_admin(repo, target)
    repo.delete_user(user_id)
