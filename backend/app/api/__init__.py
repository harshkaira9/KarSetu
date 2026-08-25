"""HTTP API layer (FastAPI routers, middleware, exception handlers).

Top layer of the modular monolith: ``api -> service -> domain -> infra``. This package may
depend on the platform kernel and feature services, but nothing may depend inward on it.
"""
