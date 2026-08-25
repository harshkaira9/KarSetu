"""Authentication & authorization feature module.

Layered as ``router -> service -> domain``/``infra`` on top of the platform kernel:

* ``domain``  — pure security logic (RBAC matrix, password hashing, TOTP MFA, session tokens).
                No FastAPI/SQLAlchemy imports (enforced by import-linter).
* ``infra``   — SQLAlchemy models and repositories.
* ``service`` — orchestration (register, authenticate, session lifecycle, MFA enrolment).
* ``router``  — FastAPI endpoints and request/response schemas.

P0 scope: user identity, Argon2id passwords, server-side sessions, MFA foundation, and an
RBAC/permission foundation. Organization membership and hierarchy are P1 and intentionally not
implemented here — the role model is kept simple so P1 can build on it.
"""
