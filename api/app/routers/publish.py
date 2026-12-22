"""Publish one app's bundle to the CDN, or rebuild the wiki site."""
from fastapi import APIRouter, HTTPException

from ..auth import AdminUser
from ..db import get_pool
from ..publish import build_app_bundle, trigger_site_rebuild, upload_to_r2

router = APIRouter(prefix="/admin/publish", tags=["publish"])


@router.post("/app/{app_slug}")
async def publish_app(app_slug: str, admin: str = AdminUser):
    async with get_pool().acquire() as conn, conn.transaction():
        try:
            files, version, app = await build_app_bundle(conn, app_slug)
        except LookupError:
            raise HTTPException(404, "unknown app")
        upload_to_r2(f"v1/{app_slug}", files)
        await conn.execute(
            """insert into publishes (scope, app_id, version, file_path, checksum, created_by)
               values ('app', $1, $2, $3, $4, $5)""",
            app["id"], version, f"v1/{app_slug}/manifest.json",
            str(len(files)), admin)
    return {"app": app_slug, "version": version, "files": sorted(files)}


@router.post("/site")
async def publish_site(admin: str = AdminUser):
    async with get_pool().acquire() as conn:
        await conn.execute(
            "insert into publishes (scope, version, created_by) values ('site', "
            "(select coalesce(max(version), 0) + 1 from publishes where scope = 'site'), $1)", admin)
    await trigger_site_rebuild()
    return {"ok": True}
