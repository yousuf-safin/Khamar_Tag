"""Async engine and the request-scoped session dependency."""

import asyncio
import logging
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings

log = logging.getLogger(__name__)

# A hostname like Neon's resolves to several addresses, and a network that
# filters port 5432 may route to some and not others. asyncpg picks one per
# attempt, so a retry is usually a different address.
CONNECT_ATTEMPTS = 4


def _asyncpg_dsn() -> str:
    return settings.sqlalchemy_url.replace("postgresql+asyncpg://", "postgresql://", 1)


def _asyncpg_kwargs() -> dict[str, object]:
    """`db_connect_args` translated for a direct asyncpg call.

    `prepared_statement_cache_size` is SQLAlchemy's own knob; the asyncpg
    equivalent — the one that actually matters behind PgBouncer — is
    `statement_cache_size`.
    """
    args = dict(settings.db_connect_args)
    args.pop("prepared_statement_cache_size", None)
    if settings.is_pooled_endpoint:
        args["statement_cache_size"] = 0
    return args


async def _connect_with_retry():
    """One connection, retried across the host's other addresses."""
    import asyncpg

    dsn, kwargs = _asyncpg_dsn(), _asyncpg_kwargs()
    last: Exception | None = None

    for attempt in range(1, CONNECT_ATTEMPTS + 1):
        try:
            return await asyncpg.connect(dsn, **kwargs)
        except (TimeoutError, OSError) as exc:
            last = exc
            log.warning(
                "database connection attempt %d/%d failed (%s); retrying",
                attempt,
                CONNECT_ATTEMPTS,
                type(exc).__name__,
            )
            await asyncio.sleep(0.5 * attempt)

    assert last is not None
    raise last


def _make_engine():
    if not settings.is_postgres:
        # SQLite in tests: no addresses to retry, and no asyncpg to call.
        return create_async_engine(settings.sqlalchemy_url, echo=False)

    return create_async_engine(
        settings.sqlalchemy_url,
        echo=False,
        # A serverless branch suspends when idle and drops its connections.
        # pre_ping turns the resulting stale-connection error into a reconnect.
        pool_pre_ping=True,
        pool_recycle=300,
        async_creator=_connect_with_retry,
    )


engine = _make_engine()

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
