"""Endpoints the Flutter apps call. Most reads come from CDN files instead."""
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..auth import CallingApp
from ..db import get_pool

router = APIRouter(prefix="/v1", tags=["apps"])


class InstallIn(BaseModel):
    install_id: UUID
    platform: str = "android"
    country: str | None = Field(None, max_length=2)
    locale: str | None = Field(None, max_length=10)
    app_version: str | None = Field(None, max_length=20)


@router.post("/installs", status_code=204)
async def register_install(body: InstallIn, app: dict = CallingApp):
    await get_pool().execute(
        """insert into installs (id, app_id, platform, country, locale, app_version)
           values ($1, $2, $3, $4, $5, $6)
           on conflict (id) do update set last_seen = now(),
             app_version = excluded.app_version, locale = excluded.locale
           where installs.app_id = excluded.app_id""",
        body.install_id, app["id"], body.platform, body.country, body.locale, body.app_version,
    )


class FeedbackIn(BaseModel):
    install_id: UUID | None = None
    rating: int | None = Field(None, ge=1, le=5)
    message: str | None = Field(None, max_length=2000)
    app_version: str | None = None


@router.post("/feedback", status_code=204)
async def send_feedback(body: FeedbackIn, app: dict = CallingApp):
    if body.rating is None and not body.message:
        raise HTTPException(422, "send a rating or a message")
    await get_pool().execute(
        """insert into feedback (app_id, install_id, rating, message, app_version)
           values ($1, (select id from installs where id = $2 and app_id = $1), $3, $4, $5)""",
        app["id"], body.install_id, body.rating, body.message, body.app_version,
    )


@router.get("/entitlements")
async def entitlements(subject: str, app: dict = CallingApp):
    rows = await get_pool().fetch(
        """select product_id, status, expires_at from entitlements
           where app_id = $1 and subject = $2 and status in ('active', 'grace')""",
        app["id"], subject,
    )
    return {"pro": bool(rows), "items": [dict(r) for r in rows]}


@router.get("/live/{dataset_slug}")
async def live_dataset(dataset_slug: str, app: dict = CallingApp):
    """Only for data that changes within minutes; Cloudflare caches this for 60 s."""
    rows = await get_pool().fetch(
        """select r.row_key, r.data from dataset_rows r join datasets d on d.id = r.dataset_id
           where d.slug = $1 limit 5000""",
        dataset_slug,
    )
    return {"dataset": dataset_slug, "rows": [{"key": r["row_key"], **r["data"]} for r in rows]}


@router.get("/search")
async def search(q: str, locale: str = "en", limit: int = 20):
    """Public wiki search for the site and apps (no key needed)."""
    rows = await get_pool().fetch(
        """select e.name, e.summary, t.slug as topic, e.slug
           from entities e join topics t on t.id = e.topic_id
           where e.status = 'published' and e.locale = $2
             and (e.name ilike '%' || $1 || '%' or e.summary ilike '%' || $1 || '%')
           order by e.name limit $3""",
        q[:80], locale, min(limit, 50),
    )
    return [dict(r) for r in rows]
