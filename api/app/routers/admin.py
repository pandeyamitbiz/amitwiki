"""Admin CRUD. Every table and column is on an allow-list; every write is audited."""
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Body, HTTPException

from ..auth import AdminUser, hash_key
from ..csv_import import parse_csv
from ..db import get_pool

router = APIRouter(prefix="/admin", tags=["admin"])

# table -> columns the admin may write
EDITABLE: dict[str, set[str]] = {
    "topics": {"parent_id", "slug", "name", "intro_md", "sort_order", "seo"},
    "entity_types": {"slug", "name", "fields_schema"},
    "entities": {"type_id", "topic_id", "slug", "locale", "name", "summary", "facts", "body_md",
                 "sources", "seo", "status"},
    "datasets": {"slug", "name", "topic_id", "entity_id", "columns", "source_url", "licence",
                 "refresh_cron", "file_key"},
    "pages": {"kind", "slug", "locale", "app_id", "topic_id", "title", "body_md", "seo", "status"},
    "media": {"r2_key", "alt", "credit", "licence", "width", "height"},
    "apps": {"slug", "name", "package_name", "primary_topic_id", "is_hero", "admob_app_id",
             "play_url", "status", "listing", "policy_checklist"},
    "tools": {"slug", "name", "app_id", "config", "status"},
    "feedback": {"status"},
}
TOUCHES_UPDATED_AT = {"topics", "entities", "pages", "apps", "tools"}
VERSIONED = {"entities", "pages"}


def _table(name: str) -> str:
    if name not in EDITABLE:
        raise HTTPException(404, "unknown table")
    return name


def _clean(table: str, data: dict[str, Any]) -> dict[str, Any]:
    bad = set(data) - EDITABLE[table]
    if bad:
        raise HTTPException(422, f"not editable: {sorted(bad)}")
    if not data:
        raise HTTPException(422, "nothing to save")
    return data


async def _audit(conn, actor: str, action: str, table: str, target_id, before, after):
    await conn.execute(
        """insert into admin_audit (actor_email, action, target_table, target_id, before, after)
           values ($1, $2, $3, $4, $5, $6)""",
        actor, action, table, target_id, before, after,
    )


@router.post("/datasets/{dataset_id}/rows")
async def import_dataset_csv(dataset_id: UUID, body: dict[str, Any] = Body(...), admin: str = AdminUser):
    """Body: {"csv": "<text>", "key_column": "code", "replace": false}.
    Upserts rows by the key column; with replace=true, rows not in the file are removed."""
    try:
        columns, rows = parse_csv(body.get("csv", ""), body.get("key_column", ""))
    except ValueError as e:
        raise HTTPException(422, str(e))
    async with get_pool().acquire() as conn, conn.transaction():
        if not await conn.fetchval("select 1 from datasets where id = $1", dataset_id):
            raise HTTPException(404, "unknown dataset")
        if body.get("replace"):
            await conn.execute("delete from dataset_rows where dataset_id = $1 and not (row_key = any($2::text[]))",
                               dataset_id, list(rows))
        await conn.executemany(
            """insert into dataset_rows (dataset_id, row_key, data) values ($1, $2, $3)
               on conflict (dataset_id, row_key) do update set data = excluded.data, updated_at = now()""",
            [(dataset_id, k, v) for k, v in rows.items()])
        await conn.execute("update datasets set columns = $2, refreshed_at = now() where id = $1",
                           dataset_id, columns)
        await _audit(conn, admin, "csv_import", "datasets", dataset_id, None,
                     {"rows": len(rows), "replace": bool(body.get("replace"))})
    return {"rows": len(rows), "columns": columns}


@router.get("/datasets/{dataset_id}/rows")
async def list_dataset_rows(dataset_id: UUID, limit: int = 200, admin: str = AdminUser):
    rows = await get_pool().fetch(
        "select row_key, data, updated_at from dataset_rows where dataset_id = $1 order by row_key limit $2",
        dataset_id, min(limit, 1000))
    return [dict(r) for r in rows]


@router.get("/{table}")
async def list_rows(table: str, limit: int = 100, offset: int = 0, admin: str = AdminUser):
    t = _table(table)
    rows = await get_pool().fetch(
        f"select * from {t} order by created_at desc limit $1 offset $2", min(limit, 500), offset)
    return [dict(r) for r in rows]


@router.get("/{table}/{row_id}")
async def get_row(table: str, row_id: UUID, admin: str = AdminUser):
    t = _table(table)
    row = await get_pool().fetchrow(f"select * from {t} where id = $1", row_id)
    if not row:
        raise HTTPException(404, "not found")
    return dict(row)


@router.post("/{table}", status_code=201)
async def create_row(table: str, data: dict[str, Any], admin: str = AdminUser):
    t = _table(table)
    data = _clean(t, data)
    cols = list(data)
    sql = (f"insert into {t} ({', '.join(cols)}) values "
           f"({', '.join(f'${i + 1}' for i in range(len(cols)))}) returning *")
    async with get_pool().acquire() as conn, conn.transaction():
        row = dict(await conn.fetchrow(sql, *data.values()))
        await _audit(conn, admin, "create", t, row["id"], None, data)
    return row


@router.patch("/{table}/{row_id}")
async def update_row(table: str, row_id: UUID, data: dict[str, Any], admin: str = AdminUser):
    t = _table(table)
    data = _clean(t, data)
    sets = [f"{c} = ${i + 2}" for i, c in enumerate(data)]
    if t in TOUCHES_UPDATED_AT:
        sets.append("updated_at = now()")
    if t in VERSIONED:
        sets.append("version = version + 1")
        if data.get("status") == "published":
            sets.append("published_at = now()")
    async with get_pool().acquire() as conn, conn.transaction():
        before = await conn.fetchrow(f"select * from {t} where id = $1 for update", row_id)
        if not before:
            raise HTTPException(404, "not found")
        row = dict(await conn.fetchrow(
            f"update {t} set {', '.join(sets)} where id = $1 returning *", row_id, *data.values()))
        await _audit(conn, admin, "update", t, row_id,
                     {k: before[k] for k in data}, data)
    return row


@router.put("/apps/{app_id}/config/{key}")
async def set_app_config(app_id: UUID, key: str, value: Any = Body(...), admin: str = AdminUser):
    async with get_pool().acquire() as conn, conn.transaction():
        await conn.execute(
            """insert into app_config (app_id, key, value) values ($1, $2, $3)
               on conflict (app_id, key) do update set value = excluded.value, updated_at = now()""",
            app_id, key, value)
        await _audit(conn, admin, "config", "app_config", app_id, None, {key: value})
    return {"ok": True}


@router.post("/apps/{app_id}/keys", status_code=201)
async def new_app_key(app_id: UUID, admin: str = AdminUser):
    """Makes a new app key. The raw key is shown once; only its hash is stored."""
    import secrets
    raw = "hk_" + secrets.token_urlsafe(24)
    async with get_pool().acquire() as conn, conn.transaction():
        await conn.execute("insert into app_keys (app_id, key_hash) values ($1, $2)",
                           app_id, hash_key(raw))
        await _audit(conn, admin, "new_key", "app_keys", app_id, None, None)
    return {"app_key": raw}
