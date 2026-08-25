"""Auth HTTP endpoints.

Mounted under ``/v1/auth``. Sessions are delivered as an HttpOnly cookie; the raw token never
appears in a response body. ``Secure`` follows settings (always true in staging/production).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response, status

from app.auth.deps import get_auth_service, get_current_user
from app.auth.infra.models import User
from app.auth.schemas import (
    LoginRequest,
    LoginResponse,
    MessageResponse,
    MfaConfirmRequest,
    MfaEnrollResponse,
    RegisterRequest,
    UserResponse,
)
from app.auth.service.service import AuthService
from app.platform.config import Settings

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_session_cookie(response: Response, settings: Settings, token: str) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=settings.session_ttl_seconds,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
    )


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest, service: AuthService = Depends(get_auth_service)
) -> UserResponse:
    user = service.register_user(
        email=payload.email, password=payload.password, full_name=payload.full_name
    )
    return UserResponse.model_validate(user)


@router.post("/login", response_model=LoginResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    service: AuthService = Depends(get_auth_service),
) -> LoginResponse:
    result = service.login(
        email=payload.email,
        password=payload.password,
        totp_code=payload.totp_code,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    if result.mfa_required:
        return LoginResponse(mfa_required=True, user=None)
    assert result.session_token is not None  # narrowed by mfa_required is False
    _set_session_cookie(response, request.app.state.settings, result.session_token)
    return LoginResponse(mfa_required=False, user=UserResponse.model_validate(result.user))


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    response: Response,
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    cookie_name = request.app.state.settings.session_cookie_name
    token = request.cookies.get(cookie_name)
    if token:
        service.revoke_session(token)
    response.delete_cookie(cookie_name, path="/")
    return MessageResponse(detail="logged out")


@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(user)


@router.post("/mfa/enroll", response_model=MfaEnrollResponse)
def mfa_enroll(
    user: User = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> MfaEnrollResponse:
    enrollment = service.enroll_mfa(user.id)
    return MfaEnrollResponse(
        secret=enrollment.secret,
        provisioning_uri=enrollment.provisioning_uri,
        recovery_codes=enrollment.recovery_codes,
    )


@router.post("/mfa/confirm", response_model=MessageResponse)
def mfa_confirm(
    payload: MfaConfirmRequest,
    user: User = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    service.confirm_mfa(user.id, payload.code)
    return MessageResponse(detail="mfa enabled")
