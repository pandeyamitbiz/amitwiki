"""Scheduled refreshes, called by Cloud Scheduler with a bearer token.
Each dataset that needs live data gets a small fetcher in REFRESHERS."""
import hmac
from typing import Awaitable, Callable

from fastapi import APIRouter, Header, HTTPException

from ..db import get_pool
from ..settings import settings

router = APIRouter(prefix="/jobs", tags=["jobs"])

# dataset slug -> async function returning {row_key: data}. Add one per live dataset.
REFRESHERS: dict[str, Callable[[], Awaitable[dict[str, dict]]]] = {}


@router.post("/refresh/{dataset_slug}")
async def refresh(dataset_slug: str, authorization: str = Header("")):
    if not settings.jobs_token or not hmac.compare_digest(authorization, f"Bearer {settings.jobs_token}"):
        raise HTTPException(401, "bad token")
    fetch = REFRESHERS.get(dataset_slug)
    if not fetch:
        raise HTTPException(404, "no refresher for this dataset")
    rows = await fetch()
    async with get_pool().acquire() as conn, conn.transaction():
        ds = await conn.fetchval("select id from datasets where slug = $1", dataset_slug)
        if not ds:
            raise HTTPException(404, "unknown dataset")
        await conn.executemany(
            """insert into dataset_rows (dataset_id, row_key, data) values ($1, $2, $3)
               on conflict (dataset_id, row_key) do update set data = excluded.data, updated_at = now()""",
            [(ds, k, v) for k, v in rows.items()])
        await conn.execute("update datasets set refreshed_at = now() where id = $1", ds)
    return {"dataset": dataset_slug, "rows": len(rows)}
