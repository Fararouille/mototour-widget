"""
Authentication module for the IONOS Mototour Widget API.
Handles admin authentication with JWT tokens.
"""
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt

import bcrypt

from app.config import settings
from app.database import query_one, query_insert, get_database

logger = logging.getLogger(__name__)

# bcrypt rounds / cost factor (default 12)
BCRYPT_ROUNDS = 12

# Bearer token scheme
security = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    hashed = bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt(rounds=BCRYPT_ROUNDS),
    )
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against a bcrypt hash."""
    if not plain_password or not hashed_password:
        return False
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except ValueError:
        # Treat any malformed hash as a failed verification.
        return False


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(hours=settings.jwt_expiration_hours)
    )
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return encoded_jwt


def decode_access_token(token: str) -> Optional[dict]:
    """Decode and validate a JWT token."""
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        return payload
    except JWTError as exc:
        logger.warning("JWT decode error: %s", exc)
        return None


def ensure_default_admin():
    """Create the default admin user if it doesn't exist."""
    existing = query_one(
        "SELECT id FROM admins WHERE username = ?",
        (settings.admin_username,)
    )
    if not existing:
        password_hash = hash_password(settings.admin_password)
        query_insert(
            "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
            (settings.admin_username, password_hash)
        )
        logger.info("Created default admin user: %s", settings.admin_username)


def authenticate_admin(username: str, password: str) -> Optional[dict]:
    """Authenticate an admin user. Returns user dict or None."""
    admin = query_one(
        "SELECT id, username, password_hash FROM admins WHERE username = ?",
        (username,)
    )
    if not admin:
        return None
    if not verify_password(password, admin["password_hash"]):
        return None
    return {"id": admin["id"], "username": admin["username"]}


async def get_current_admin(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> dict:
    """FastAPI dependency to get the current authenticated admin."""
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    username = payload.get("sub")
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )
    admin = query_one("SELECT id, username FROM admins WHERE username = ?", (username,))
    if not admin:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin not found",
        )
    return {"id": admin["id"], "username": admin["username"]}
