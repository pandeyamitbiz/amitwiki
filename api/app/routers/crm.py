"""CRM screens that need more than one table: overview, app settings, keys, links and the activity log."""
import re
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Body, HTTPException

from ..auth import AdminUser
from ..db import get_pool
from .admin import _audit

router = APIRouter(prefix="/admin", tags=["crm"])


@router.get("/overview")
async def overview(admin: str = AdminUser):
    pool = get_pool()
    topics = await pool.fetch(
        """select t.id, t.name,
             count(e.id) filter (where e.status = 'published') as published,
             count(e.id) filter (where e.status in ('draft','review')) as waiting
           from topics t left join entities e on e.topic_id = t.id
           group by t.id order by t.sort_order, t.name""")
    apps = await pool.fetch(
        """select a.id, a.name, a.status,
             (select count(*) from installs i where i.app_id = a.id) as installs,
             (select count(*) from installs i where i.app_id = a.id and i.last_seen > now() - interval '7 days') as active_7d,
             (select count(*) from installs i where i.app_id = a.id and i.first_seen > now() - interval '7 days') as new_7d,
             (select round(avg(rating), 1)::float from feedback f where f.app_id = a.id) as rating,
             (select count(*) from feedback f where f.app_id = a.id and f.status = 'new') as new_feedback,
             (select count(*) from entitlements n where n.app_id = a.id and n.status in ('active','grace')
                and (n.expires_at is null or n.expires_at > now())) as pro
           from apps a order by a.name""")
    todo = await pool.fetch(
        """select 'entities' as tbl, id, name as label, 'Published without a source' as why from entities
             where status = 'published' and (sources = '[]'::jsonb or sources = '{}'::jsonb)
           union all select 'entities', id, name, 'Published without a summary' from entities
             where status = 'published' and coalesce(summary, '') = ''
           union all select 'tools', t.id, t.name, 'Published but uses no topic or data' from tools t
             where t.status = 'published' and not exists (select 1 from tool_sources s where s.tool_id = t.id)
           union all select 'apps', id, name, 'Live without a Play Store link' from apps
             where status = 'live' and coalesce(play_url, '') = ''
           union all select 'pages', id, title, 'Waiting for review' from pages where status = 'review'
           union all select 'entities', id, name, 'Waiting for review' from entities where status = 'review'
           order by 4, 3 limit 100""")
    return {"topics": [dict(r) for r in topics], "apps": [dict(r) for r in apps], "todo": [dict(r) for r in todo]}


@router.get("/activity")
async def activity(limit: int = 50, offset: int = 0, target_id: UUID | None = None, admin: str = AdminUser):
    rows = await get_pool().fetch(
        """select a.id, a.actor_email, a.action, a.target_table, a.target_id, a.before, a.after, a.at,
             coalesce(e.name, p.title, t.name, ap.name, tl.name, d.name, et.name) as label
           from admin_audit a
           left join entities e on e.id = a.target_id left join pages p on p.id = a.target_id
           left join topics t on t.id = a.target_id left join apps ap on ap.id = a.target_id
           left join tools tl on tl.id = a.target_id left join datasets d on d.id = a.target_id
           left join entity_types et on et.id = a.target_id
           where $3::uuid is null or a.target_id = $3
           order by a.at desc, a.id desc limit $1 offset $2""", max(1, min(limit, 200)), max(0, offset), target_id)
    return [dict(r) for r in rows]


# --- App settings: the names and types that hub_core's RemoteSettings reads -------------------------
def _whole(low: int, high: int):
    return lambda v: isinstance(v, int) and not isinstance(v, bool) and low <= v <= high


def _house_ads(v: Any) -> bool:
    return isinstance(v, list) and len(v) <= 20 and all(
        isinstance(a, dict) and set(a) == {"name", "package", "tagline"}
        and all(isinstance(x, str) and x.strip() for x in a.values()) for a in v)


SETTINGS = {
    "interstitial_cap": (_whole(0, 5), "a whole number from 0 to 5"),
    "interstitial_delay_s": (_whole(30, 3600), "a whole number of seconds from 30 to 3600"),
    "banners_on": (lambda v: isinstance(v, bool), "on or off"),
    "rate_after_sessions": (_whole(1, 100), "a whole number from 1 to 100"),
    "min_version": (lambda v: isinstance(v, str) and bool(re.fullmatch(r"\d+\.\d+\.\d+", v)), "a version such as 1.2.0"),
    "kill_switch": (lambda v: isinstance(v, str) and 0 < len(v.strip()) <= 300, "a message of up to 300 characters"),
    "house_ads": (_house_ads, "a list of apps, each with a name, package and tagline"),
}


@router.get("/apps/{app_id}/config")
async def get_config(app_id: UUID, admin: str = AdminUser):
    return {r["key"]: r["value"] for r in
            await get_pool().fetch("select key, value from app_config where app_id = $1", app_id)}


@router.put("/apps/{app_id}/config")
async def set_config(app_id: UUID, data: dict[str, Any], admin: str = AdminUser):
    """Saves the settings sent. A null puts that setting back to the app's own default."""
    for k, v in data.items():
        if k not in SETTINGS:
            raise HTTPException(422, f"unknown setting: {k}")
        ok, what = SETTINGS[k]
        if v is not None and not ok(v):
            raise HTTPException(422, f"{k} must be {what}")
    async with get_pool().acquire() as conn, conn.transaction():
        before = {r["key"]: r["value"] for r in
                  await conn.fetch("select key, value from app_config where app_id = $1 for update", app_id)}
        for k, v in data.items():
            if v is None:
                await conn.execute("delete from app_config where app_id = $1 and key = $2", app_id, k)
            else:
                await conn.execute(
                    """insert into app_config (app_id, key, value) values ($1, $2, $3)
                       on conflict (app_id, key) do update set value = excluded.value, updated_at = now()""",
                    app_id, k, v)
        await _audit(conn, admin, "settings", "app_config", app_id, {k: before.get(k) for k in data}, data)
    return await get_config(app_id, admin)


# --- App keys -----------------------------------------------------------------------------------------
@router.get("/apps/{app_id}/keys")
async def list_keys(app_id: UUID, admin: str = AdminUser):
    return [dict(r) for r in await get_pool().fetch(
        "select id, created_at, revoked_at from app_keys where app_id = $1 order by created_at desc", app_id)]


@router.post("/apps/{app_id}/keys/{key_id}/revoke")
async def revoke_key(app_id: UUID, key_id: UUID, admin: str = AdminUser):
    async with get_pool().acquire() as conn, conn.transaction():
        done = await conn.fetchval(
            "update app_keys set revoked_at = now() where id = $1 and app_id = $2 and revoked_at is null returning id",
            key_id, app_id)
        if not done:
            raise HTTPException(404, "no such working key")
        await _audit(conn, admin, "revoke_key", "app_keys", app_id, None, {"key": str(key_id)})
    return {"ok": True}


# --- Which wiki pages are related, and what a tool draws on ------------------------------------------
@router.get("/entities/{entity_id}/links")
async def list_links(entity_id: UUID, admin: str = AdminUser):
    return [dict(r) for r in await get_pool().fetch(
        """select l.to_id, l.relation, l.sort_order, e.name, t.name as topic from entity_links l
           join entities e on e.id = l.to_id join topics t on t.id = e.topic_id
           where l.from_id = $1 order by l.sort_order, e.name""", entity_id)]


@router.put("/entities/{entity_id}/links")
async def set_links(entity_id: UUID, links: list[dict[str, Any]] = Body(...), admin: str = AdminUser):
    """Replaces the page's related links with this list: [{"to_id", "relation"}], in display order."""
    rows = []
    for i, x in enumerate(links):
        try:
            to = UUID(str(x["to_id"]))
        except (KeyError, ValueError):
            raise HTTPException(422, "each link needs a page")
        if to == entity_id:
            raise HTTPException(422, "a page cannot link to itself")
        rows.append((entity_id, to, str(x.get("relation") or "related")[:40], i))
    if len({(r[1], r[2]) for r in rows}) != len(rows):
        raise HTTPException(422, "the same page is listed twice")
    async with get_pool().acquire() as conn, conn.transaction():
        before = [str(r["to_id"]) for r in await conn.fetch(
            "select to_id from entity_links where from_id = $1 order by sort_order", entity_id)]
        await conn.execute("delete from entity_links where from_id = $1", entity_id)
        await conn.executemany(
            "insert into entity_links (from_id, to_id, relation, sort_order) values ($1, $2, $3, $4)", rows)
        await _audit(conn, admin, "links", "entities", entity_id, {"links": before}, {"links": [str(r[1]) for r in rows]})
    return await list_links(entity_id, admin)


SOURCE_KINDS = {"topics": "topic_id", "entity_types": "entity_type_id", "datasets": "dataset_id"}


@router.get("/tools/{tool_id}/sources")
async def list_sources(tool_id: UUID, admin: str = AdminUser):
    return [dict(r) for r in await get_pool().fetch(
        """select case when s.topic_id is not null then 'topics' when s.entity_type_id is not null
             then 'entity_types' else 'datasets' end as kind,
             coalesce(s.topic_id, s.entity_type_id, s.dataset_id) as target_id,
             coalesce(t.name, y.name, d.name) as name
           from tool_sources s left join topics t on t.id = s.topic_id
           left join entity_types y on y.id = s.entity_type_id left join datasets d on d.id = s.dataset_id
           where s.tool_id = $1 order by 1 desc, 3""", tool_id)]


@router.put("/tools/{tool_id}/sources")
async def set_sources(tool_id: UUID, sources: list[dict[str, Any]] = Body(...), admin: str = AdminUser):
    """Replaces what the tool draws on: [{"kind": "topics" | "entity_types" | "datasets", "target_id"}]."""
    pairs = []
    for s in sources:
        if s.get("kind") not in SOURCE_KINDS or not s.get("target_id"):
            raise HTTPException(422, "each source needs a kind and a target")
        if (s["kind"], s["target_id"]) not in pairs:
            pairs.append((s["kind"], s["target_id"]))
    async with get_pool().acquire() as conn, conn.transaction():
        await conn.execute("delete from tool_sources where tool_id = $1", tool_id)
        for kind, target in pairs:
            await conn.execute(f"insert into tool_sources (tool_id, {SOURCE_KINDS[kind]}) values ($1, $2)", tool_id, target)
        await _audit(conn, admin, "sources", "tools", tool_id, None, {"sources": [list(p) for p in pairs]})
    return await list_sources(tool_id, admin)
