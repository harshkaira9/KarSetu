"""Auth orchestration: registration, authentication, sessions, and MFA.

Ties together the pure domain (password hashing, TOTP, RBAC, session tokens), the repositories,
the injectable clock, and the append-only audit writer. Endpoints call this service; the service
never touches HTTP. Security-relevant actions are audited.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy.orm import Session as DbSession

from app.auth.domain import mfa as mfa_domain
from app.auth.domain import passwords as passwords_domain
from app.auth.domain import policy as policy_domain
from app.auth.domain import sessions as sessions_domain
from app.auth.domain.rbac import Role
from app.auth.infra.models import Session, User, UserMfa
from app.auth.infra.repository import MfaRepository, SessionRepository, UserRepository
from app.platform.audit import AuditWriter
from app.platform.clock import Clock, SystemClock
from app.platform.errors import (
    AuthenticationError,
    ConflictError,
    NotFoundError,
    ValidationError,
)


@dataclass(frozen=True, slots=True)
class LoginResult:
    """Outcome of a login attempt.

    ``mfa_required`` is True when the password was correct but a second factor is still needed;
    in that case ``session_token`` is ``None`` and the client must re-submit with a TOTP/recovery
    code.
    """

    user: User
    session_token: str | None
    mfa_required: bool


@dataclass(frozen=True, slots=True)
class MfaEnrollment:
    """Secrets returned once at enrolment; never retrievable again."""

    secret: str
    provisioning_uri: str
    recovery_codes: list[str]


class AuthService:
    def __init__(
        self,
        db: DbSession,
        *,
        session_ttl_seconds: int,
        password_hasher: passwords_domain.PasswordHasherService | None = None,
        clock: Clock | None = None,
        audit: AuditWriter | None = None,
    ) -> None:
        self._db = db
        self._users = UserRepository(db)
        self._sessions = SessionRepository(db)
        self._mfa = MfaRepository(db)
        self._session_ttl = timedelta(seconds=session_ttl_seconds)
        self._password_hasher = password_hasher or passwords_domain.PasswordHasherService()
        self._clock = clock or SystemClock()
        self._audit = audit or AuditWriter(db, clock=self._clock)

    # -- helpers -----------------------------------------------------------------------
    @staticmethod
    def _normalize_email(email: str) -> str:
        return email.strip().lower()

    # -- registration ------------------------------------------------------------------
    def register_user(
        self,
        *,
        email: str,
        password: str,
        full_name: str | None = None,
        role: Role = Role.MEMBER,
    ) -> User:
        email = self._normalize_email(email)
        if not email or "@" not in email:
            raise ValidationError("A valid email is required", details={"email": "invalid"})
        policy_domain.validate_password(password)
        if self._users.get_by_email(email) is not None:
            raise ConflictError("A user with that email already exists")

        user = User(
            email=email,
            password_hash=self._password_hasher.hash(password),
            full_name=full_name,
            role=role.value,
        )
        self._users.add(user)
        self._db.flush()  # assign PK
        self._audit.record(
            action="user.registered", target_type="user", target_id=user.id, summary={"email": email}
        )
        return user

    # -- authentication ----------------------------------------------------------------
    def login(
        self,
        *,
        email: str,
        password: str,
        totp_code: str | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> LoginResult:
        email = self._normalize_email(email)
        user = self._users.get_by_email(email)
        if user is None:
            # Equalize timing so a missing account is indistinguishable from a wrong password.
            self._password_hasher.hash(password)
            raise AuthenticationError("Invalid credentials")
        if not user.is_active or not self._password_hasher.verify(user.password_hash, password):
            self._audit.record(
                action="auth.login_failed", target_type="user", target_id=user.id
            )
            raise AuthenticationError("Invalid credentials")

        # Opportunistically upgrade the stored hash if parameters have changed.
        if self._password_hasher.needs_rehash(user.password_hash):
            user.password_hash = self._password_hasher.hash(password)

        if user.mfa_enabled:
            if totp_code is None:
                return LoginResult(user=user, session_token=None, mfa_required=True)
            if not self._verify_second_factor(user, totp_code):
                self._audit.record(
                    action="auth.mfa_failed", target_type="user", target_id=user.id
                )
                raise AuthenticationError("Invalid MFA code")

        token = self._issue_session(user, ip_address=ip_address, user_agent=user_agent)
        user.last_login_at = self._clock.now()
        self._audit.record(action="auth.login", target_type="user", target_id=user.id)
        return LoginResult(user=user, session_token=token, mfa_required=False)

    def _verify_second_factor(self, user: User, code: str) -> bool:
        record = self._mfa.get_for_user(user.id)
        if record is not None and mfa_domain.verify_totp(record.secret, code):
            return True
        # Fall back to a single-use recovery code.
        code_hash = mfa_domain.hash_recovery_code(code)
        recovery = self._mfa.find_unused_recovery_code(user.id, code_hash)
        if recovery is not None:
            self._mfa.mark_recovery_code_used(recovery, self._clock.now())
            return True
        return False

    # -- sessions ----------------------------------------------------------------------
    def _issue_session(
        self, user: User, *, ip_address: str | None, user_agent: str | None
    ) -> str:
        raw_token = sessions_domain.generate_session_token()
        now = self._clock.now()
        record = Session(
            user_id=user.id,
            token_hash=sessions_domain.hash_session_token(raw_token),
            expires_at=now + self._session_ttl,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self._sessions.add(record)
        self._audit.record(action="session.created", target_type="user", target_id=user.id)
        return raw_token

    def authenticate_session(self, raw_token: str) -> User | None:
        """Resolve a raw session token to an active user, or ``None`` if invalid/expired."""
        if not raw_token:
            return None
        token_hash = sessions_domain.hash_session_token(raw_token)
        record = self._sessions.get_by_token_hash(token_hash)
        if record is None or record.revoked_at is not None:
            return None
        if record.expires_at <= self._clock.now():
            return None
        user = self._users.get_by_id(record.user_id)
        if user is None or not user.is_active:
            return None
        return user

    def revoke_session(self, raw_token: str) -> None:
        token_hash = sessions_domain.hash_session_token(raw_token)
        record = self._sessions.get_by_token_hash(token_hash)
        if record is not None and record.revoked_at is None:
            record.revoked_at = self._clock.now()
            self._audit.record(
                action="session.revoked", target_type="user", target_id=record.user_id
            )

    # -- MFA enrolment -----------------------------------------------------------------
    def enroll_mfa(self, user_id: uuid.UUID) -> MfaEnrollment:
        user = self._users.get_by_id(user_id)
        if user is None:
            raise NotFoundError("User not found")
        secret = mfa_domain.generate_totp_secret()
        existing = self._mfa.get_for_user(user_id)
        if existing is None:
            self._mfa.add(UserMfa(user_id=user_id, secret=secret))
        else:
            existing.secret = secret
            existing.confirmed_at = None
        recovery_codes = mfa_domain.generate_recovery_codes()
        self._mfa.add_recovery_codes(
            user_id, [mfa_domain.hash_recovery_code(c) for c in recovery_codes]
        )
        self._audit.record(action="mfa.enrolled", target_type="user", target_id=user_id)
        return MfaEnrollment(
            secret=secret,
            provisioning_uri=mfa_domain.provisioning_uri(secret, user.email),
            recovery_codes=recovery_codes,
        )

    def confirm_mfa(self, user_id: uuid.UUID, code: str) -> None:
        user = self._users.get_by_id(user_id)
        if user is None:
            raise NotFoundError("User not found")
        record = self._mfa.get_for_user(user_id)
        if record is None or not mfa_domain.verify_totp(record.secret, code):
            raise AuthenticationError("Invalid MFA code")
        record.confirmed_at = self._clock.now()
        user.mfa_enabled = True
        self._audit.record(action="mfa.confirmed", target_type="user", target_id=user_id)
