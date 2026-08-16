"""
database.py — SQLAlchemy engine, session factory, declarative base, and
              init_db() helper.

Used by:
  • models.py   — imports Base to declare ORM classes
  • main.py     — imports SessionLocal (via get_db dependency) and init_db
  • seed.py     — imports SessionLocal and init_db directly
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# ---------------------------------------------------------------------------
# Database URL — SQLite file stored next to this module so it is easy to
# locate and inspect during development.
# ---------------------------------------------------------------------------
DATABASE_URL = "sqlite:///./taskflow.db"

engine = create_engine(
    DATABASE_URL,
    # check_same_thread=False is required for SQLite when used with FastAPI
    # (multiple threads share the same connection pool).
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""
    pass


def init_db() -> None:
    """Create all tables that are not yet present in the database.

    Safe to call multiple times — SQLAlchemy skips tables that already exist.
    Called once at application startup from main.py's lifespan handler and
    directly from seed.py.
    """
    # Import here (after Base is defined) so that all model classes are
    # registered on Base.metadata before create_all runs.
    from backend import models  # noqa: F401  — side-effect: registers tables

    Base.metadata.create_all(bind=engine)
