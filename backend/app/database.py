from typing import Generator
# pyrefly: ignore [missing-import]
from sqlmodel import create_engine, Session, SQLModel
from app.config import settings

# Configure engine kwargs dynamically based on database type (SQLite vs PostgreSQL)
engine_kwargs = {"echo": False}

if settings.DATABASE_URL.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    # Production-grade PostgreSQL connection pooling
    engine_kwargs["pool_pre_ping"] = True
    engine_kwargs["pool_size"] = 10
    engine_kwargs["max_overflow"] = 20

engine = create_engine(
    settings.DATABASE_URL,
    **engine_kwargs
)


def init_db() -> None:
    """Initialize database tables."""
    SQLModel.metadata.create_all(engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI Dependency for database sessions."""
    with Session(engine) as session:
        yield session
