"""Admin CRUD. Every table and column is on an allow-list; every write is audited."""
import re
from datetime import datetime, timezone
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


# table -> columns the list's search box looks in
SEARCH = {"topics": ["name", "slug"], "entity_types": ["name", "slug"], "entities": ["name", "slug", "summary"],
          "datasets": ["name", "slug"], "pages": ["title", "slug"], "media": ["r2_key", "alt"],
          "apps": ["name", "slug", "package_name"], "tools": ["name", "slug"], "feedback": ["message"]}
FILTERS = {"entities": {"status", "topic_id"}, "datasets": {"topic_id"}, "pages": {"status", "topic_id"},
           "apps": {"status"}, "tools": {"status", "app_id"}, "feedback": {"status", "app_id"}}


@router.get("/options/{table}")
async def options(table: str, admin: str = AdminUser):
    """Every row's id and name, for the pick lists."""
    t = _table(table)
    label = "title" if t == "pages" else "r2_key" if t == "media" else "name"
    if t == "feedback":
        raise HTTPException(404, "no pick list for feedback")
    return [dict(r) for r in await get_pool().fetch(f"select id, {label} as label from {t} order by 2")]


@router.get("/{table}")
async def list_rows(table: str, limit: int = 50, offset: int = 0, q: str = "", status: str = "",
                    topic_id: UUID | None = None, app_id: UUID | None = None, admin: str = AdminUser):
    t = _table(table)
    where, args = [], []
    if q.strip():
        args.append("%" + re.sub(r"([\\%_])", r"\\\1", q.strip()[:80]) + "%")
        where.append("(" + " or ".join(f"{c} ilike ${len(args)}" for c in SEARCH[t]) + ")")
    for col, val in (("status", status), ("topic_id", topic_id), ("app_id", app_id)):
        if val:
            if col not in FILTERS.get(t, set()):
                raise HTTPException(422, f"{t} cannot be filtered by {col}")
            args.append(val)
            where.append(f"{col} = ${len(args)}")
    cond = f" where {' and '.join(where)}" if where else ""
    total = await get_pool().fetchval(f"select count(*) from {t}{cond}", *args)
    rows = await get_pool().fetch(
        f"select * from {t}{cond} order by created_at desc, id limit ${len(args) + 1} offset ${len(args) + 2}",
        *args, max(1, min(limit, 500)), max(0, offset))
    return {"total": total, "rows": [dict(r) for r in rows]}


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
    if t in VERSIONED and data.get("status") == "published":
        data = {**data, "published_at": datetime.now(timezone.utc)}
    cols = list(data)
    sql = (f"insert into {t} ({', '.join(cols)}) values "
           f"({', '.join(f'${i + 1}' for i in range(len(cols)))}) returning *")
    async with get_pool().acquire() as conn, conn.transaction():
        row = dict(await conn.fetchrow(sql, *data.values()))
        await _audit(conn, admin, "create", t, row["id"], None, {k: v for k, v in data.items() if k != "published_at"})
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
            sets.append("published_at = coalesce(published_at, now())")
    async with get_pool().acquire() as conn, conn.transaction():
        before = await conn.fetchrow(f"select * from {t} where id = $1 for update", row_id)
        if not before:
            raise HTTPException(404, "not found")
        row = dict(await conn.fetchrow(
            f"update {t} set {', '.join(sets)} where id = $1 returning *", row_id, *data.values()))
        await _audit(conn, admin, "update", t, row_id,
                     {k: before[k] for k in data}, data)
    return row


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
