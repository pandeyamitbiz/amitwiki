"""One small asyncpg pool, opened at startup. Use Neon's *pooled* connection string."""
import json

import asyncpg

from .settings import settings

pool: asyncpg.Pool | None = None


async def _init(conn: asyncpg.Connection) -> None:
    for t in ("json", "jsonb"):
        await conn.set_type_codec(t, encoder=json.dumps, decoder=json.loads, schema="pg_catalog")


async def open_pool() -> None:
    global pool
    if settings.database_url:
        # statement_cache_size=0 is needed behind Neon's PgBouncer pooler
        pool = await asyncpg.create_pool(settings.database_url, min_size=0, max_size=5,
                                         statement_cache_size=0, init=_init)


async def close_pool() -> None:
    if pool:
        await pool.close()


def get_pool() -> asyncpg.Pool:
    if pool is None:
        raise RuntimeError("DATABASE_URL is not set")
    return pool
