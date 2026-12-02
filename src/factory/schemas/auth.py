"""Pydantic schemas for Phase 4 authentication, sessions, and Admin user management."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import Field

from factory.schemas.common import FactoryModel


class UserRead(FactoryModel):
    id: str
    email: str
    display_name: str
    role: Literal["admin", "user"]
    is_active: bool
    must_change_password: bool
    created_at: datetime
    updated_at: datetime


class AuthStatusResponse(FactoryModel):
    auth_enabled: bool
    setup_required: bool
    user: UserRead | None = None


class SetupAdminRequest(FactoryModel):
    email: str = Field(min_length=5, max_length=255)
    display_name: str = Field(default="Platform Admin", min_length=1, max_length=120)
    password: str = Field(min_length=10, max_length=128)


class LoginRequest(FactoryModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class ChangePasswordRequest(FactoryModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=10, max_length=128)


class AdminCreateUserRequest(FactoryModel):
    """Admin-provisioned user creation (Option A, strict single-admin: always creates role='user')."""

    email: str = Field(min_length=5, max_length=255)
    display_name: str = Field(min_length=1, max_length=120)
    temporary_password: str = Field(min_length=10, max_length=128)
    must_change_password: bool = True


class AdminUpdateUserRequest(FactoryModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    is_active: bool | None = None


class AdminResetPasswordRequest(FactoryModel):
    temporary_password: str = Field(min_length=10, max_length=128)
    must_change_password: bool = True
