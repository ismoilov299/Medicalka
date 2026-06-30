"""Security primitives: password hashing and JWT access tokens.

Password hashing uses ``pwdlib`` with bcrypt. pwdlib is the actively maintained successor
to passlib (which is in maintenance mode), which is why it is preferred here.
"""

import datetime as dt
import uuid
from typing import Any

import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher

from app.core.config import settings

# A single, explicitly-configured hasher instance (bcrypt) reused across the process.
_password_hasher = PasswordHash((BcryptHasher(),))


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return _password_hasher.verify(password, password_hash)


def create_access_token(
    subject: str | uuid.UUID,
    expires_delta: dt.timedelta | None = None,
) -> str:
    """Create a signed JWT access token whose ``sub`` is the user id."""
    now = dt.datetime.now(dt.UTC)
    expire = now + (expires_delta or dt.timedelta(minutes=settings.access_token_expire_minutes))
    payload: dict[str, Any] = {
        "sub": str(subject),
        "iat": now,
        "exp": expire,
        "type": "access",
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT. Raises ``jwt.PyJWTError`` on any problem."""
    return jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
