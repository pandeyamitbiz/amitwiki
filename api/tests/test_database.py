"""Runs the API against a real Postgres. Needs TEST_DATABASE_URL: an empty database on this machine.
CI starts one; without it these tests are skipped."""
import asyncio
import json
import os
import uuid
from pathlib import Path
from urllib.parse import urlparse

import asyncpg
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.settings import settings

URL = os.environ.get("TEST_DATABASE_URL", "")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL is not set")
DB = Path(__file__).parents[2] / "db"
HEATHROW, JFK = "01900000-0000-7000-8000-000000000020", "01900000-0000-7000-8000-000000000021"
TOPIC, APP, TOOL = (f"01900000-0000-7000-8000-0000000000{n}" for n in ("02", "40", "50"))


async def _reset():
    assert urlparse(URL).hostname in ("localhost", "127.0.0.1"), "these tests wipe the database they are given"
    conn = await asyncpg.connect(URL)
    await conn.execute("drop schema public cascade; create schema public")
    if await conn.fetchval("show server_version_num") < "180000":  # uuidv7() arrived in Postgres 18
        await conn.execute("create function uuidv7() returns uuid language sql volatile as 'select gen_random_uuid()'")
    for f in [*sorted((DB / "migrations").glob("*.sql")), DB / "seed_dev.sql"]:
        await conn.execute(f.read_text())
    await conn.close()


@pytest.fixture
def api(monkeypatch, tmp_path):
    asyncio.run(_reset())
    monkeypatch.setattr(settings, "database_url", URL)
    monkeypatch.setattr(settings, "publish_dir", str(tmp_path))
    with TestClient(app) as c:
        yield c


def test_list_search_filter_and_paging(api):
    r = api.get("/admin/entities", params={"q": "heath"}).json()
    assert r["total"] == 1 and r["rows"][0]["slug"] == "heathrow"
    assert api.get("/admin/entities", params={"q": "%"}).json()["total"] == 0  # a real percent sign, not a wildcard
    assert api.get("/admin/entities", params={"limit": 1}).json()["total"] == 2
    assert api.get("/admin/entities", params={"status": "draft"}).json()["total"] == 0
    assert api.get("/admin/topics", params={"status": "draft"}).status_code == 422
    assert {o["label"] for o in api.get("/admin/options/topics").json()} == {"Travel", "Airports"}


def test_create_edit_and_activity(api):
    page = {"title": "How delays work", "slug": "delays", "kind": "guide", "status": "published"}
    made = api.post("/admin/pages", json=page).json()
    assert made["published_at"]
    again = api.post("/admin/pages", json=page)
    assert again.status_code == 409 and "already exists" in again.json()["detail"]
    assert api.post("/admin/pages", json={"title": "x", "slug": "y"}).json()["detail"] == "'kind' is needed."
    assert api.post("/admin/pages", json={**page, "slug": "z", "kind": "poem"}).status_code == 422
    edited = api.patch(f"/admin/pages/{made['id']}", json={"title": "New", "status": "published"}).json()
    assert edited["version"] == 2 and edited["published_at"] == made["published_at"]
    log = api.get("/admin/activity", params={"target_id": made["id"]}).json()
    assert [x["action"] for x in log] == ["update", "create"]
    assert log[0]["before"]["title"] == "How delays work" and log[0]["label"] == "New"


def test_settings_are_checked_and_reset(api):
    url = f"/admin/apps/{APP}/config"
    good = {"interstitial_cap": 2, "min_version": "1.2.0", "banners_on": False}
    assert api.put(url, json=good).json() == good
    for bad in ({"interstitial_cap": 99}, {"interstitial_cap": True}, {"min_version": "2"}, {"nope": 1},
                {"house_ads": [{"name": "x"}]}, {"kill_switch": " "}):
        assert api.put(url, json=bad).status_code == 422, bad
    assert api.put(url, json={"min_version": None}).json() == {"interstitial_cap": 2, "banners_on": False}


def test_keys_app_calls_and_overview(api):
    key = api.post(f"/admin/apps/{APP}/keys").json()["app_key"]
    head = {"X-App-Key": key}
    install = str(uuid.uuid4())
    assert api.post("/v1/installs", json={"install_id": install, "country": "GB"}, headers=head).status_code == 204
    assert api.post("/v1/feedback", json={"install_id": install, "rating": 4, "message": "Nice"}, headers=head).status_code == 204
    row = next(a for a in api.get("/admin/overview").json()["apps"] if a["id"] == APP)
    assert (row["installs"], row["active_7d"], row["rating"], row["new_feedback"]) == (1, 1, 4.0, 1)
    fb = api.get("/admin/feedback", params={"app_id": APP}).json()["rows"][0]
    assert api.patch(f"/admin/feedback/{fb['id']}", json={"status": "done"}).json()["status"] == "done"
    k = api.get(f"/admin/apps/{APP}/keys").json()[0]["id"]
    assert api.post(f"/admin/apps/{APP}/keys/{k}/revoke").status_code == 200
    assert api.post("/v1/installs", json={"install_id": install}, headers=head).status_code == 401


def test_overview_lists_what_needs_attention(api):
    todo = api.get("/admin/overview").json()["todo"]
    assert ("JFK" in json.dumps(todo)) and any(t["why"] == "Live without a Play Store link" for t in todo)


def test_links_and_sources(api):
    url = f"/admin/entities/{HEATHROW}/links"
    assert [x["to_id"] for x in api.get(url).json()] == [JFK]
    assert api.put(url, json=[{"to_id": HEATHROW}]).status_code == 422
    assert api.put(url, json=[]).json() == []
    assert api.put(url, json=[{"to_id": JFK, "relation": "route"}]).json()[0]["relation"] == "route"
    src = f"/admin/tools/{TOOL}/sources"
    assert len(api.get(src).json()) == 2
    assert api.put(src, json=[{"kind": "topics", "target_id": TOPIC}]).json()[0]["name"] == "Airports"
    assert api.put(src, json=[{"kind": "topics", "target_id": str(uuid.uuid4())}]).status_code == 422
    assert len(api.get(src).json()) == 1  # the failed save changed nothing


def test_publish_change_and_rollback(api, tmp_path):
    def app_status():
        return next(a for a in api.get("/admin/publish/status").json()["apps"] if a["slug"] == "flight-delay")

    def live(name):
        return json.loads((tmp_path / "v1/flight-delay" / name).read_text())

    assert app_status()["changed"] and app_status()["last"] is None
    assert api.post("/admin/publish/app/flight-delay").json()["version"] == 1
    assert not app_status()["changed"]
    assert {r["key"] for r in live("datasets/lhr-delays.json")["rows"]} == {"T2", "T5"}

    api.patch(f"/admin/entities/{HEATHROW}", json={"name": "Heathrow (wrong)"})
    assert app_status()["changed"]
    assert api.post("/admin/publish/app/flight-delay").json()["version"] == 2
    assert "Heathrow (wrong)" in json.dumps(live("content/en.json"))

    assert api.post("/admin/publish/app/flight-delay/rollback/1").json()["version"] == 3
    assert "wrong" not in json.dumps(live("content/en.json")) and live("manifest.json")["version"] == 3
    assert api.post("/admin/publish/app/flight-delay/rollback/99").status_code == 404
    assert [h["version"] for h in api.get("/admin/publish/history/flight-delay").json()] == [3, 2, 1]
    assert api.post("/admin/publish/app/nope").status_code == 404


def test_publish_says_when_it_is_not_set_up(api, monkeypatch):
    monkeypatch.setattr(settings, "publish_dir", "")
    assert api.post("/admin/publish/app/flight-delay").status_code == 503
    assert api.post("/admin/publish/site").status_code == 503
    assert api.get("/admin/publish/history/flight-delay").json() == []


def test_csv_import_and_search(api):
    ds = "01900000-0000-7000-8000-000000000030"
    r = api.post(f"/admin/datasets/{ds}/rows", json={"csv": "terminal,avg_min\nT3,7\n", "key_column": "terminal", "replace": True})
    assert r.json()["rows"] == 1
    assert [x["row_key"] for x in api.get(f"/admin/datasets/{ds}/rows").json()] == ["T3"]
    assert api.get("/v1/search", params={"q": "heath"}).json()[0]["slug"] == "heathrow"


def test_purchase_webhook_grants_and_ends_pro(api, monkeypatch):
    monkeypatch.setattr(settings, "revenuecat_webhook_secret", "s")
    key = api.post(f"/admin/apps/{APP}/keys").json()["app_key"]

    def event(kind):
        body = {"event": {"type": kind, "app_user_id": "u1", "product_id": "pro"}}
        return api.post("/hooks/revenuecat/flight-delay", json=body, headers={"Authorization": "s"}).status_code

    def is_pro():
        return api.get("/v1/entitlements", params={"subject": "u1"}, headers={"X-App-Key": key}).json()["pro"]

    assert event("INITIAL_PURCHASE") == 204 and is_pro()
    assert event("EXPIRATION") == 204 and not is_pro()
