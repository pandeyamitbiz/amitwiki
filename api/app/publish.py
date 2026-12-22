"""Turns published wiki content into versioned JSON files that apps read from the CDN.

Layout in R2 (served at cdn.yourhub.com):
  v1/<app>/manifest.json          version, settings, list of files with checksums
  v1/<app>/content/<locale>.json  topics and entities the app's tools draw on
  v1/<app>/datasets/<slug>.json   one file per dataset
Apps fetch manifest.json on launch and download only files whose checksum changed.
"""
import hashlib
import json
from datetime import datetime, timezone

import boto3
import httpx

from .settings import settings


def _dump(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), default=str).encode()


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:16]


async def build_app_bundle(conn, app_slug: str) -> tuple[dict[str, bytes], int, dict]:
    app = await conn.fetchrow("select id, slug, name from apps where slug = $1", app_slug)
    if not app:
        raise LookupError(app_slug)
    sources = await conn.fetch(
        """select s.topic_id, s.entity_type_id, s.dataset_id from tool_sources s
           join tools t on t.id = s.tool_id where t.app_id = $1""", app["id"])
    topic_ids = [r["topic_id"] for r in sources if r["topic_id"]]
    type_ids = [r["entity_type_id"] for r in sources if r["entity_type_id"]]
    dataset_ids = [r["dataset_id"] for r in sources if r["dataset_id"]]

    entities = await conn.fetch(
        """select e.locale, e.slug, e.name, e.summary, e.facts, e.body_md, e.sources,
                  t.slug as topic, et.slug as type, e.version, e.updated_at
           from entities e join topics t on t.id = e.topic_id
           join entity_types et on et.id = e.type_id
           where e.status = 'published'
             and (e.topic_id = any($1::uuid[]) or e.type_id = any($2::uuid[]))
           order by e.name""", topic_ids, type_ids)
    by_locale: dict[str, list] = {}
    for e in entities:
        by_locale.setdefault(e["locale"], []).append({k: e[k] for k in e.keys() if k != "locale"})

    files: dict[str, bytes] = {}
    for locale, items in by_locale.items():
        files[f"content/{locale}.json"] = _dump({"entities": items})
    for d in await conn.fetch("select id, slug, columns, source_url, licence, refreshed_at "
                              "from datasets where id = any($1::uuid[]) "
                              "or topic_id = any($2::uuid[])", dataset_ids, topic_ids):
        rows = await conn.fetch("select row_key, data from dataset_rows where dataset_id = $1 "
                                "order by row_key", d["id"])
        files[f"datasets/{d['slug']}.json"] = _dump({
            "columns": d["columns"], "source": d["source_url"], "licence": d["licence"],
            "refreshed_at": d["refreshed_at"], "rows": [{"key": r["row_key"], **r["data"]} for r in rows]})

    config = {r["key"]: r["value"] for r in
              await conn.fetch("select key, value from app_config where app_id = $1", app["id"])}
    version = (await conn.fetchval(
        "select coalesce(max(version), 0) + 1 from publishes where app_id = $1", app["id"]))
    manifest = {
        "app": app["slug"], "version": version,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "config": config,
        "files": [{"path": p, "sha": _sha(b), "bytes": len(b)} for p, b in sorted(files.items())],
    }
    files["manifest.json"] = _dump(manifest)
    return files, version, dict(app)


def upload_to_r2(prefix: str, files: dict[str, bytes]) -> None:
    if not settings.r2_account_id:
        return  # local runs: skip upload
    s3 = boto3.client(
        "s3", endpoint_url=f"https://{settings.r2_account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=settings.r2_access_key_id,
        aws_secret_access_key=settings.r2_secret_access_key, region_name="auto")
    # manifest last, so apps never see a manifest that points at missing files
    for path in sorted(files, key=lambda p: p == "manifest.json"):
        s3.put_object(Bucket=settings.r2_bucket, Key=f"{prefix}/{path}", Body=files[path],
                      ContentType="application/json",
                      CacheControl="public, max-age=60" if path == "manifest.json"
                      else "public, max-age=300")


async def trigger_site_rebuild() -> None:
    if settings.astro_deploy_hook:
        async with httpx.AsyncClient(timeout=10) as c:
            await c.post(settings.astro_deploy_hook)
