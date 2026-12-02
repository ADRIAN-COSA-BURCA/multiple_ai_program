"""Authentication & session security utilities (Argon2id + DB-backed opaque sessions).

Implements:
- Argon2id password hashing via argon2-cffi (OWASP recommended)
- 256-bit cryptographically random opaque session tokens (SHA-256 hashed at rest)
- Sliding-window login rate limiter (brute-force protection)
- Headless optional `.env` single-admin bootstrap when users table is empty
"""

from __future__ import annotations

import hashlib
import logging
import secrets
import time
from collections import defaultdict
from datetime import UTC, datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from factory.config import Settings
from factory.db.models import User, UserSession

logger = logging.getLogger(__name__)

_password_hasher = PasswordHasher()

# Simple in-memory sliding-window login failure tracker: key -> list[monotonic_ts]
_FAILED_LOGINS: dict[str, list[float]] = defaultdict(list)
_RATE_WINDOW_SECONDS = 300.0
_RATE_MAX_ATTEMPTS = 10


def normalize_email(email: str) -> str:
    return email.strip().lower()


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(plain_password)


def verify_password(password_hash: str, plain_password: str) -> tuple[bool, bool]:
    """Verify password against Argon2id hash.

    Returns (is_valid, needs_rehash).
    """
    try:
        _password_hasher.verify(password_hash, plain_password)
        return True, _password_hasher.check_needs_rehash(password_hash)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False, False


def generate_session_token() -> str:
    """Generate a 256-bit URL-safe random opaque session token."""
    return secrets.token_urlsafe(32)


def hash_session_token(raw_token: str) -> str:
    """Return the SHA-256 hex digest stored in user_sessions.token_hash."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def check_login_rate_limit(key: str) -> bool:
    """Return True if the caller is allowed to attempt login, False if rate-limited."""
    now = time.monotonic()
    cutoff = now - _RATE_WINDOW_SECONDS
    recent = [ts for ts in _FAILED_LOGINS.get(key, []) if ts >= cutoff]
    _FAILED_LOGINS[key] = recent
    return len(recent) < _RATE_MAX_ATTEMPTS


def record_failed_login(key: str) -> None:
    now = time.monotonic()
    cutoff = now - _RATE_WINDOW_SECONDS
    recent = [ts for ts in _FAILED_LOGINS.get(key, []) if ts >= cutoff]
    recent.append(now)
    _FAILED_LOGINS[key] = recent


def clear_failed_logins(key: str) -> None:
    _FAILED_LOGINS.pop(key, None)


def reset_rate_limiter_for_tests() -> None:
    _FAILED_LOGINS.clear()


async def count_users(session: AsyncSession) -> int:
    stmt = select(func.count(User.id))
    return int((await session.execute(stmt)).scalar_one() or 0)


async def has_any_admin(session: AsyncSession) -> bool:
    stmt = select(func.count(User.id)).where(User.role == "admin")
    return int((await session.execute(stmt)).scalar_one() or 0) > 0


async def create_user_session(
    session: AsyncSession,
    user: User,
    settings: Settings,
    user_agent: str | None = None,
) -> tuple[str, UserSession]:
    """Create a persisted DB session and return (raw_token, UserSession)."""
    raw_token = generate_session_token()
    now = datetime.now(UTC)
    expires_at = now + timedelta(hours=max(1, settings.auth_session_ttl_hours))
    row = UserSession(
        user_id=user.id,
        token_hash=hash_session_token(raw_token),
        expires_at=expires_at,
        user_agent=(user_agent or "")[:300] or None,
    )
    session.add(row)
    await session.flush()
    return raw_token, row


async def revoke_all_user_sessions(
    session: AsyncSession,
    user_id: str,
    *,
    except_token_hash: str | None = None,
) -> None:
    """Revoke all active sessions for a user (optionally keeping one current session)."""
    now = datetime.now(UTC)
    stmt = (
        update(UserSession)
        .where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    if except_token_hash:
        stmt = stmt.where(UserSession.token_hash != except_token_hash)
    await session.execute(stmt)


async def bootstrap_admin_if_configured(session: AsyncSession, settings: Settings) -> bool:
    """Create the initial sole Admin from .env if users table is empty and env vars are provided."""
    if not settings.auth_enabled:
        return False
    email = (settings.bootstrap_admin_email or "").strip().lower()
    password = settings.bootstrap_admin_password or ""
    if not email or len(password) < 10:
        return False
    if await count_users(session) > 0:
        return False

    admin = User(
        email=email,
        display_name="Platform Admin",
        password_hash=hash_password(password),
        role="admin",
        is_active=True,
        must_change_password=False,
    )
    session.add(admin)
    await session.commit()
    logger.info("Bootstrapped initial sole admin account for %s", email)
    return True
