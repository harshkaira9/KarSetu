"""Password policy (pure).

Kept separate from the Argon2 hasher so the policy can be unit-tested without the argon2
dependency. P0 policy is intentionally simple and length-based (NIST-aligned: length over
composition rules); it can be extended later.
"""

from __future__ import annotations

from app.platform.errors import ValidationError

MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 128


def validate_password(password: str) -> None:
    """Raise :class:`ValidationError` if ``password`` violates policy; return None if valid."""
    problems: list[str] = []
    if len(password) < MIN_PASSWORD_LENGTH:
        problems.append(f"must be at least {MIN_PASSWORD_LENGTH} characters")
    if len(password) > MAX_PASSWORD_LENGTH:
        problems.append(f"must be at most {MAX_PASSWORD_LENGTH} characters")
    if password.strip() == "":
        problems.append("must not be blank")
    if problems:
        raise ValidationError(
            "Password does not meet policy", details={"password": "; ".join(problems)}
        )
