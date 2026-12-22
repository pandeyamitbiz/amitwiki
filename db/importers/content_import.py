"""Loads the guides and the site's own pages from db/content into the pages table.

Text is Markdown with a short header. {{site}}, {{developer}} and {{contact}} are filled in by the site
build from SITE_NAME, DEVELOPER_NAME and CONTACT_EMAIL, so no name or address is stored here.
A page that was edited in the admin (version above 1) is left alone.

  python content_import.py --sql out.sql
  python content_import.py --database-url "$DATABASE_URL"
"""
import argparse
import re
from pathlib import Path

from holidays_import import q, sid

CONTENT = Path(__file__).parents[1] / "content"
APPS = ["long-weekends", "meeting-time", "golden-hour", "moon-calendar", "work-days", "print-size"]


def read(path: Path) -> dict:
    head, body = re.fullmatch(r"---\n(.*?)\n---\n(.*)", path.read_text(), re.S).groups()
    meta = dict(line.split(": ", 1) for line in head.splitlines())
    return {"slug": path.stem, "kind": meta.get("kind", "guide"), "title": meta["title"],
            "description": meta["description"], "topic": meta.get("topic"), "body": body.strip()}


def build() -> list[dict]:
    return [read(p) for p in sorted(CONTENT.glob("*/*.md"))]


def to_sql(pages: list[dict]) -> list[str]:
    out = []
    for p in pages:
        topic = f"(select id from topics where slug = {q(p['topic'])})" if p["topic"] else "null"
        out.append(
            "insert into pages (id, kind, slug, title, topic_id, body_md, seo, status, published_at) values ("
            f"{q(sid('page', p['kind'], p['slug']))}, {q(p['kind'])}, {q(p['slug'])}, {q(p['title'])}, {topic}, "
            f"{q(p['body'])}, {q({'title': p['title'], 'description': p['description']})}, 'published', now()) "
            "on conflict (kind, slug, locale, coalesce(app_id, '00000000-0000-0000-0000-000000000000'::uuid)) "
            "do update set title = excluded.title, topic_id = excluded.topic_id, body_md = excluded.body_md, "
            "seo = excluded.seo, updated_at = now() where pages.version = 1 and "
            "(pages.title, pages.topic_id, pages.body_md, pages.seo) is distinct from "
            "(excluded.title, excluded.topic_id, excluded.body_md, excluded.seo)")
    # Play needs each app's privacy page to name its package; these match applicationId in flutter/apps.
    for slug in APPS:
        out.append(f"update apps set package_name = {q('com.ameetpandey.' + slug.replace('-', '_'))} "
                   f"where slug = {q(slug)} and package_name is null")
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--sql")
    a.add_argument("--database-url")
    args = a.parse_args()
    stmts = to_sql(build())
    if args.sql:
        Path(args.sql).write_text(";\n".join(stmts) + ";\n")
    if args.database_url:
        import asyncio

        import asyncpg

        async def run():
            conn = await asyncpg.connect(args.database_url, statement_cache_size=0)
            async with conn.transaction():
                for s in stmts:
                    await conn.execute(s)
            await conn.close()
        asyncio.run(run())
    print(f"{len(stmts)} statements")
