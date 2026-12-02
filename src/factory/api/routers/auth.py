"""Authentication, session management, first-run single-admin setup, and Admin user provisioning."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from factory.api.deps import get_current_user, get_optional_current_user, require_admin
from factory.auth import (
    check_login_rate_limit,
    clear_failed_logins,
    count_users,
    create_user_session,
    hash_password,
    hash_session_token,
    normalize_email,
    record_failed_login,
    revoke_all_user_sessions,
    verify_password,
)
from factory.config import Settings, get_settings
from factory.db.models import User, UserSession
from factory.db.session import get_session
from factory.schemas.auth import (
    AdminCreateUserRequest,
    AdminResetPasswordRequest,
    AdminUpdateUserRequest,
    AuthStatusResponse,
    ChangePasswordRequest,
    LoginRequest,
    SetupAdminRequest,
    UserRead,
)

router = APIRouter(prefix="/auth", tags=["auth"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


def _to_user_read(user: User) -> UserRead:
    return UserRead(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role="admin" if user.role == "admin" else "user",
        is_active=user.is_active,
        must_change_password=user.must_change_password,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


def _set_session_cookie(response: Response, raw_token: str, settings: Settings) -> None:
    response.set_cookie(
        key=settings.auth_session_cookie_name,
        value=raw_token,
        httponly=True,
        samesite="lax",
        secure=settings.auth_cookie_secure,
        path="/",
        max_age=max(1, settings.auth_session_ttl_hours) * 3600,
    )


def _clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=settings.auth_session_cookie_name,
        path="/",
        httponly=True,
        samesite="lax",
        secure=settings.auth_cookie_secure,
    )


@router.get("/status", response_model=AuthStatusResponse)
async def auth_status(
    session: SessionDep,
    settings: SettingsDep,
    current_user: Annotated[User | None, Depends(get_optional_current_user)],
) -> AuthStatusResponse:
    """Public auth discovery endpoint used by SessionProvider on page load."""
    if not settings.auth_enabled:
        return AuthStatusResponse(auth_enabled=False, setup_required=False, user=None)

    total_users = await count_users(session)
    return AuthStatusResponse(
        auth_enabled=True,
        setup_required=(total_users == 0),
        user=_to_user_read(current_user) if current_user else None,
    )


@router.post("/setup-admin", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def setup_first_admin(
    payload: SetupAdminRequest,
    request: Request,
    response: Response,
    session: SessionDep,
    settings: SettingsDep,
) -> UserRead:
    """One-time First-Run Setup Wizard endpoint to create the sole Platform Admin.

    Permanently locks (403 Forbidden) as soon as any user exists.
    """
    if await count_users(session) > 0:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Initial admin setup is already complete and permanently locked.",
        )

    email = normalize_email(payload.email)
    if "@" not in email or "." not in email.split("@", 1)[-1]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Please provide a valid email address.",
        )

    admin = User(
        email=email,
        display_name=payload.display_name.strip(),
        password_hash=hash_password(payload.password),
        role="admin",
        is_active=True,
        must_change_password=False,
    )
    session.add(admin)
    await session.flush()

    raw_token, _ = await create_user_session(
        session, admin, settings, user_agent=request.headers.get("user-agent")
    )
    await session.commit()
    await session.refresh(admin)

    _set_session_cookie(response, raw_token, settings)
    return _to_user_read(admin)


@router.post("/login", response_model=UserRead)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    session: SessionDep,
    settings: SettingsDep,
) -> UserRead:
    """Verify email + Argon2id password and issue an HttpOnly DB-backed session cookie."""
    email = normalize_email(payload.email)
    client_host = request.client.host if request.client else "unknown"
    rate_key = f"{client_host}:{email}"

    if not check_login_rate_limit(rate_key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed login attempts. Please wait a few minutes and try again.",
        )

    user = (await session.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if user is None:
        record_failed_login(rate_key)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    ok, needs_rehash = verify_password(user.password_hash, payload.password)
    if not ok:
        record_failed_login(rate_key)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been suspended by an administrator.",
        )

    clear_failed_logins(rate_key)
    if needs_rehash:
        user.password_hash = hash_password(payload.password)

    raw_token, _ = await create_user_session(
        session, user, settings, user_agent=request.headers.get("user-agent")
    )
    await session.commit()
    await session.refresh(user)

    _set_session_cookie(response, raw_token, settings)
    return _to_user_read(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    response: Response,
    session: SessionDep,
    settings: SettingsDep,
) -> None:
    """Revoke the current session token in DB and clear the HttpOnly cookie."""
    raw_token = request.cookies.get(settings.auth_session_cookie_name)
    if raw_token:
        token_hash = hash_session_token(raw_token)
        await session.execute(
            update(UserSession)
            .where(UserSession.token_hash == token_hash, UserSession.revoked_at.is_(None))
            .values(revoked_at=datetime.now(UTC))
        )
        await session.commit()
    _clear_session_cookie(response, settings)


@router.get("/me", response_model=UserRead)
async def get_me(
    current_user: Annotated[User | None, Depends(get_current_user)],
) -> UserRead:
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication is disabled (local single-operator mode).",
        )
    return _to_user_read(current_user)


@router.post("/change-password", response_model=UserRead)
async def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    session: SessionDep,
    settings: SettingsDep,
    current_user: Annotated[User | None, Depends(get_current_user)],
) -> UserRead:
    """Change the signed-in user's password and revoke all other sessions."""
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password changes require AUTH_ENABLED=true.",
        )

    ok, _ = verify_password(current_user.password_hash, payload.current_password)
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    current_user.password_hash = hash_password(payload.new_password)
    current_user.must_change_password = False

    raw_token = request.cookies.get(settings.auth_session_cookie_name)
    keep_hash = hash_session_token(raw_token) if raw_token else None
    await revoke_all_user_sessions(session, current_user.id, except_token_hash=keep_hash)
    await session.commit()
    await session.refresh(current_user)
    return _to_user_read(current_user)


# ---------------------------------------------------------------------------
# Admin User Provisioning & Management (Option A — Strict Single-Admin)
# ---------------------------------------------------------------------------


@router.get("/users", response_model=list[UserRead])
async def list_users(
    session: SessionDep,
    _: Annotated[User | None, Depends(require_admin)],
) -> list[UserRead]:
    stmt = select(User).order_by(User.created_at.asc())
    users = list((await session.execute(stmt)).scalars().all())
    return [_to_user_read(u) for u in users]


@router.post("/users", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def admin_create_user(
    payload: AdminCreateUserRequest,
    session: SessionDep,
    _: Annotated[User | None, Depends(require_admin)],
) -> UserRead:
    """Provision a new standard user account (Option A, strict single-admin)."""
    email = normalize_email(payload.email)
    if "@" not in email or "." not in email.split("@", 1)[-1]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Please provide a valid email address.",
        )

    existing = (await session.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A user with email '{email}' already exists.",
        )

    user = User(
        email=email,
        display_name=payload.display_name.strip(),
        password_hash=hash_password(payload.temporary_password),
        role="user",  # Strict single-admin invariant: provisioned accounts are always 'user'
        is_active=True,
        must_change_password=payload.must_change_password,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return _to_user_read(user)


@router.patch("/users/{user_id}", response_model=UserRead)
async def admin_update_user(
    user_id: str,
    payload: AdminUpdateUserRequest,
    session: SessionDep,
    _: Annotated[User | None, Depends(require_admin)],
) -> UserRead:
    user = (await session.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if payload.is_active is False and user.role == "admin":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The sole administrator account cannot be suspended.",
        )

    if payload.display_name is not None:
        user.display_name = payload.display_name.strip()
    if payload.is_active is not None:
        user.is_active = payload.is_active
        if not payload.is_active:
            await revoke_all_user_sessions(session, user.id)

    await session.commit()
    await session.refresh(user)
    return _to_user_read(user)


@router.post("/users/{user_id}/reset-password", response_model=UserRead)
async def admin_reset_user_password(
    user_id: str,
    payload: AdminResetPasswordRequest,
    session: SessionDep,
    _: Annotated[User | None, Depends(require_admin)],
) -> UserRead:
    user = (await session.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    user.password_hash = hash_password(payload.temporary_password)
    user.must_change_password = payload.must_change_password
    await revoke_all_user_sessions(session, user.id)

    await session.commit()
    await session.refresh(user)
    return _to_user_read(user)


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def admin_delete_user(
    user_id: str,
    session: SessionDep,
    _: Annotated[User | None, Depends(require_admin)],
) -> None:
    user = (await session.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if user.role == "admin":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The sole administrator account cannot be deleted.",
        )

    await session.delete(user)
    await session.commit()
