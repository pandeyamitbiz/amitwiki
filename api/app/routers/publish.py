"""Publish one app's bundle to the CDN, put an earlier version back, or rebuild the wiki site."""
from fastapi import APIRouter, HTTPException

from ..auth import AdminUser
from ..db import get_pool
from ..publish import build_app_bundle, fingerprint, restore_bundle, trigger_site_rebuild, upload_bundle
from ..storage import get_store

router = APIRouter(prefix="/admin/publish", tags=["publish"])


def _store():
    store = get_store()
    if store is None:
        raise HTTPException(503, "Publishing is not set up yet: add the R2 settings (or PUBLISH_DIR for local tests).")
    return store


async def _record(conn, app_id, slug: str, version: int, files: dict[str, bytes], admin: str) -> None:
    await conn.execute(
        """insert into publishes (scope, app_id, version, file_path, checksum, created_by)
           values ('app', $1, $2, $3, $4, $5)""",
        app_id, version, f"v1/{slug}/manifest.json", fingerprint(files), admin)


@router.get("/status")
async def status(admin: str = AdminUser):
    """For each app: what is live, and whether the content or settings have changed since."""
    out = []
    async with get_pool().acquire() as conn:
        for a in await conn.fetch("select id, slug, name, status from apps order by name"):
            last = await conn.fetchrow(
                """select version, checksum, created_by, created_at from publishes
                   where scope = 'app' and app_id = $1 order by version desc limit 1""", a["id"])
            files, _, _ = await build_app_bundle(conn, a["slug"])
            out.append({"slug": a["slug"], "name": a["name"], "status": a["status"],
                        "files": len(files) - 1, "bytes": sum(len(b) for b in files.values()),
                        "last": dict(last) if last else None,
                        "changed": not last or last["checksum"] != fingerprint(files)})
        site = await conn.fetchrow(
            """select version, created_by, created_at from publishes where scope = 'site'
               order by version desc limit 1""")
    return {"apps": out, "site": dict(site) if site else None, "ready": get_store() is not None}


@router.get("/history/{app_slug}")
async def history(app_slug: str, admin: str = AdminUser):
    return [dict(r) for r in await get_pool().fetch(
        """select p.version, p.created_by, p.created_at from publishes p join apps a on a.id = p.app_id
           where p.scope = 'app' and a.slug = $1 order by p.version desc limit 50""", app_slug)]


@router.post("/app/{app_slug}")
async def publish_app(app_slug: str, admin: str = AdminUser):
    store = _store()
    async with get_pool().acquire() as conn, conn.transaction():
        # Two publishes of one app at once would take the same version number.
        await conn.execute("select 1 from apps where slug = $1 for update", app_slug)
        try:
            files, version, app = await build_app_bundle(conn, app_slug)
        except LookupError:
            raise HTTPException(404, "unknown app")
        upload_bundle(store, app_slug, version, files)
        await _record(conn, app["id"], app_slug, version, files, admin)
    return {"app": app_slug, "version": version, "files": sorted(files)}


@router.post("/app/{app_slug}/rollback/{version}")
async def rollback_app(app_slug: str, version: int, admin: str = AdminUser):
    """Puts an earlier version's files back under a new version number. Neon's content is not changed."""
    store = _store()
    async with get_pool().acquire() as conn, conn.transaction():
        app_id = await conn.fetchval("select id from apps where slug = $1 for update", app_slug)
        if not app_id:
            raise HTTPException(404, "unknown app")
        new = await conn.fetchval("select max(version) + 1 from publishes where app_id = $1", app_id)
        try:
            files = restore_bundle(store, app_slug, version, new or 1)
        except FileNotFoundError:
            raise HTTPException(404, f"version {version} is not stored")
        upload_bundle(store, app_slug, new, files)
        await _record(conn, app_id, app_slug, new, files, admin)
    return {"app": app_slug, "version": new, "restored": version}


@router.post("/site")
async def publish_site(admin: str = AdminUser):
    if not await trigger_site_rebuild():
        raise HTTPException(503, "Site rebuilds are not set up yet: add ASTRO_DEPLOY_HOOK.")
    await get_pool().execute(
        "insert into publishes (scope, version, created_by) values ('site', "
        "(select coalesce(max(version), 0) + 1 from publishes where scope = 'site'), $1)", admin)
    return {"ok": True}
