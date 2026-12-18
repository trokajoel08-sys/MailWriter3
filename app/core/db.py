"""Database asincrono: engine, sessioni per richiesta e base dei modelli."""

from __future__ import annotations

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


def make_engine(url: str) -> AsyncEngine:
    if url.startswith("sqlite"):
        # SQLite: una connessione condivisa, così anche i database in memoria restano coerenti
        return create_async_engine(url, poolclass=StaticPool, connect_args={"check_same_thread": False})
    return create_async_engine(url, pool_pre_ping=True, pool_recycle=1800, pool_size=10, max_overflow=10)


engine: AsyncEngine = make_engine(get_settings().async_database_url)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)


def configure(url: str) -> AsyncEngine:
    """Sostituisce engine e sessioni (test e demo)."""
    global engine
    engine = make_engine(url)
    SessionLocal.configure(bind=engine)
    return engine


async def get_db() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session
