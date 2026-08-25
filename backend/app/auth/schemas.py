"""Request/response schemas for the auth API (Pydantic)."""

from __future__ import annotations

import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)
    full_name: str | None = Field(default=None, max_length=200)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    totp_code: str | None = Field(default=None, max_length=32)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str | None
    role: str
    mfa_enabled: bool


class LoginResponse(BaseModel):
    mfa_required: bool
    user: UserResponse | None = None


class MfaConfirmRequest(BaseModel):
    code: str = Field(min_length=1, max_length=32)


class MfaEnrollResponse(BaseModel):
    secret: str
    provisioning_uri: str
    recovery_codes: list[str]


class MessageResponse(BaseModel):
    detail: str
