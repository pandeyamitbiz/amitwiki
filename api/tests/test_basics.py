import asyncio
import json
import uuid

from fastapi.testclient import TestClient

from app.main import app
from app.publish import build_app_bundle


def test_health_and_routes():
    c = TestClient(app)
    assert c.get("/health").json() == {"ok": True}
    # the publish route is reached (it then fails only because no database is set here)
    c2 = TestClient(app, raise_server_exceptions=False)
    assert c2.get("/admin/publish/status").status_code == 500
    assert c2.get("/admin/not_a_table").status_code == 404


def test_app_endpoints_need_key():
    c = TestClient(app)
    assert c.post("/v1/installs", json={"install_id": str(uuid.uuid4())}).status_code == 422


class FakeConn:
    """Answers the queries build_app_bundle makes, in order."""
    def __init__(self):
        self.app_id = uuid.uuid4()

    async def fetchrow(self, sql, *a):
        return {"id": self.app_id, "slug": "flight-delay", "name": "Flight Delay"}

    async def fetch(self, sql, *a):
        if "from tool_sources" in sql:
            return [{"topic_id": uuid.uuid4(), "entity_type_id": None, "dataset_id": uuid.uuid4()}]
        if "from entities" in sql:
            return [FakeRow(locale="en", slug="lhr", name="Heathrow", summary="London airport",
                            facts={"iata": "LHR"}, body_md="", sources=[], topic="airports",
                            type="airport", version=1, updated_at="2026-12-22")]
        if "from datasets" in sql:
            return [{"id": 7, "slug": "delays", "columns": ["avg_min"],
                     "source_url": None, "licence": "CC-BY", "refreshed_at": None}]
        if "from dataset_rows" in sql:
            return [{"dataset_id": 7, "row_key": "LHR", "data": {"avg_min": 14}}]
        if "from app_config" in sql:
            return [{"key": "interstitial_cap", "value": 1}]
        return []

    async def fetchval(self, sql, *a):
        return 3


class FakeRow(dict):
    pass


def test_bundle_shape():
    files, version, app_row = asyncio.run(build_app_bundle(FakeConn(), "flight-delay"))
    assert version == 3
    manifest = json.loads(files["manifest.json"])
    assert manifest["config"] == {"interstitial_cap": 1}
    assert {f["path"] for f in manifest["files"]} == {"content/en.json", "datasets/delays.json"}
    assert json.loads(files["datasets/delays.json"])["rows"] == [{"key": "LHR", "avg_min": 14}]
    assert json.loads(files["content/en.json"])["entities"][0]["facts"]["iata"] == "LHR"
