"""Auth repositories.

Thin data-access objects over the auth tables. They build queries and nothing else — no hashing,
no policy, no HTTP. Because identity/session tables are global, these use a plain session (not the
org-scoped repository base).
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app.auth.infra.models import MfaRecoveryCode, Session, User, UserMfa


class UserRepository:
    def __init__(self, session: DbSession) -> None:
        self.session = session

    def add(self, user: User) -> User:
        self.session.add(user)
        return user

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return self.session.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email)
        return self.session.scalars(stmt).first()


class SessionRepository:
    def __init__(self, session: DbSession) -> None:
        self.session = session

    def add(self, record: Session) -> Session:
        self.session.add(record)
        return record

    def get_by_token_hash(self, token_hash: str) -> Session | None:
        stmt = select(Session).where(Session.token_hash == token_hash)
        return self.session.scalars(stmt).first()

    def list_active_for_user(self, user_id: uuid.UUID) -> Sequence[Session]:
        stmt = select(Session).where(
            Session.user_id == user_id, Session.revoked_at.is_(None)
        )
        return self.session.scalars(stmt).all()


class MfaRepository:
    def __init__(self, session: DbSession) -> None:
        self.session = session

    def get_for_user(self, user_id: uuid.UUID) -> UserMfa | None:
        stmt = select(UserMfa).where(UserMfa.user_id == user_id)
        return self.session.scalars(stmt).first()

    def add(self, record: UserMfa) -> UserMfa:
        self.session.add(record)
        return record

    def add_recovery_codes(
        self, user_id: uuid.UUID, code_hashes: Sequence[str]
    ) -> list[MfaRecoveryCode]:
        records = [MfaRecoveryCode(user_id=user_id, code_hash=h) for h in code_hashes]
        self.session.add_all(records)
        return records

    def find_unused_recovery_code(
        self, user_id: uuid.UUID, code_hash: str
    ) -> MfaRecoveryCode | None:
        stmt = select(MfaRecoveryCode).where(
            MfaRecoveryCode.user_id == user_id,
            MfaRecoveryCode.code_hash == code_hash,
            MfaRecoveryCode.used_at.is_(None),
        )
        return self.session.scalars(stmt).first()

    def mark_recovery_code_used(self, record: MfaRecoveryCode, when: datetime) -> None:
        record.used_at = when
