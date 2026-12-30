"""Password hashing (bcrypt) and JWT encode/decode. No DB, no FastAPI here."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from app.config import get_settings

ALGORITHM = "HS256"
TOKEN_TTL = timedelta(hours=8)  # one working day
COOKIE_NAME = "access_token"

# Used when the email does not exist, so a wrong email costs the same time as a wrong
# password -> attackers cannot tell which emails are real (user enumeration).
_DUMMY_HASH = bcrypt.hashpw(b"dummy-password", bcrypt.gensalt()).decode()


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str | None) -> bool:
    return bcrypt.checkpw(plain.encode(), (hashed or _DUMMY_HASH).encode()) and hashed is not None


def create_token(user_id: int) -> str:
    """Token carries only the user id. Role/department are re-read from the DB per request,
    so an admin changing someone's role takes effect immediately."""
    now = datetime.now(UTC)
    payload = {"sub": str(user_id), "iat": now, "exp": now + TOKEN_TTL}
    return jwt.encode(payload, get_settings().jwt_secret, algorithm=ALGORITHM)


def decode_token(token: str) -> int | None:
    """Return the user id, or None if the token is missing, forged, or expired."""
    try:
        payload = jwt.decode(token, get_settings().jwt_secret, algorithms=[ALGORITHM])
        return int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None
