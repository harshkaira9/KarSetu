"""KarSetu platform kernel.

The shared, dependency-root layer that every feature module builds on. Nothing in
``app.platform`` may import a feature module (enforced by import-linter).

Sub-packages:
    money     Integer-paise money value object (no floating point, ever).
    ids       Application-generated, time-ordered UUIDs.
    clock     Injectable clock for reproducible, testable time.
    config    Typed settings with fail-fast validation.
    errors    Domain/error types + the "insufficient data" first-class state.
    logging   Structured JSON logging with correlation IDs and redaction.
    db        Engine/session management and the base repository.
    tenancy   Org-scope context and per-transaction RLS GUC handling.
    events    In-process event bus.
    audit     Append-only audit writer.
"""
