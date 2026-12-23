"""Turns published wiki content into versioned JSON files that apps read from the CDN.

Layout in R2 (served at cdn.yourhub.com):
  v1/<app>/manifest.json          version, settings, list of files with checksums
  v1/<app>/content/<locale>.json  topics and entities the app's tools draw on
  v1/<app>/datasets/<slug>.json   one file per dataset
  v1/<app>/versions/<n>.json      every file of version n in one, kept so it can be put back
Apps fetch manifest.json on launch and download only files whose checksum changed.
"""
import hashlib
import json
from datetime import datetime, timezone

import httpx

from .settings import settings
from .storage import Store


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
    datasets = await conn.fetch("select id, slug, columns, source_url, licence, refreshed_at "
                                "from datasets where id = any($1::uuid[]) "
                                "or topic_id = any($2::uuid[])", dataset_ids, topic_ids)
    rows_of: dict = {}
    for r in await conn.fetch("select dataset_id, row_key, data from dataset_rows "
                              "where dataset_id = any($1::uuid[]) order by dataset_id, row_key",
                              [d["id"] for d in datasets]):
        rows_of.setdefault(r["dataset_id"], []).append({"key": r["row_key"], **r["data"]})
    for d in datasets:
        files[f"datasets/{d['slug']}.json"] = _dump({
            "columns": d["columns"], "source": d["source_url"], "licence": d["licence"],
            "refreshed_at": d["refreshed_at"], "rows": rows_of.get(d["id"], [])})

    config = {r["key"]: r["value"] for r in
              await conn.fetch("select key, value from app_config where app_id = $1", app["id"])}
    version = (await conn.fetchval(
        "select coalesce(max(version), 0) + 1 from publishes where app_id = $1", app["id"]))
    files["manifest.json"] = _dump(_manifest(app["slug"], version, config, files))
    return files, version, dict(app)


def _manifest(slug: str, version: int, config: dict, files: dict[str, bytes]) -> dict:
    return {
        "app": slug, "version": version,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "config": config,
        "files": [{"path": p, "sha": _sha(b), "bytes": len(b)}
                  for p, b in sorted(files.items()) if p != "manifest.json"],
    }


def fingerprint(files: dict[str, bytes]) -> str:
    """Same content and settings give the same value, whatever the version number or time."""
    m = json.loads(files["manifest.json"])
    return _sha(json.dumps([m["config"], [[f["path"], f["sha"]] for f in m["files"]]], sort_keys=True).encode())


def upload_bundle(store: Store, app_slug: str, version: int, files: dict[str, bytes]) -> None:
    prefix = f"v1/{app_slug}"
    archive = {p: b.decode() for p, b in files.items()}
    store.put(f"{prefix}/versions/{version}.json", _dump(archive), 31_536_000)
    # manifest last, so apps never see a manifest that points at missing files
    for path in sorted(files, key=lambda p: p == "manifest.json"):
        store.put(f"{prefix}/{path}", files[path], 60 if path == "manifest.json" else 300)


def restore_bundle(store: Store, app_slug: str, old_version: int, new_version: int) -> dict[str, bytes]:
    """The files of an earlier version, with a new version number so that phones pick them up."""
    archive = json.loads(store.get(f"v1/{app_slug}/versions/{old_version}.json"))
    files = {p: t.encode() for p, t in archive.items() if p != "manifest.json"}
    config = json.loads(archive["manifest.json"])["config"]
    files["manifest.json"] = _dump(_manifest(app_slug, new_version, config, files))
    return files


async def trigger_site_rebuild() -> bool:
    if not settings.astro_deploy_hook:
        return False
    async with httpx.AsyncClient(timeout=10) as c:
        (await c.post(settings.astro_deploy_hook)).raise_for_status()
    return True
