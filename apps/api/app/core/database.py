"""Async engine and the request-scoped session dependency."""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings

engine = create_async_engine(
    # Normalised: see Settings.sqlalchemy_url. The driver arguments the URL
    # cannot carry (SSL, the PgBouncer prepared-statement rule) come from
    # db_connect_args.
    settings.sqlalchemy_url,
    echo=False,
    # A serverless Postgres suspends an idle branch and drops its connections.
    # pre_ping turns the stale-connection error into a transparent reconnect.
    pool_pre_ping=True,
    pool_recycle=300,
    connect_args=settings.db_connect_args,
)

SessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency. Commits on success, rolls back on any exception."""
    async with SessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
