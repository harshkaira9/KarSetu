"""Database engine and session factory construction.

Kept separate from application wiring so tests can build an engine against a throwaway database
without importing the FastAPI app. ``pool_pre_ping`` avoids handing out dead connections after a
database restart; ``expire_on_commit=False`` lets objects stay usable after the request's
transaction closes.
"""

from __future__ import annotations

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker


def create_db_engine(database_url: str, *, echo: bool = False) -> Engine:
    """Create a SQLAlchemy engine for the given URL (expects the ``postgresql+psycopg`` driver)."""
    return create_engine(
        database_url,
        echo=echo,
        pool_pre_ping=True,
        future=True,
    )


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create a session factory bound to ``engine``."""
    return sessionmaker(bind=engine, class_=Session, expire_on_commit=False, future=True)
