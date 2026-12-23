from fastapi.testclient import TestClient

from app.main import app
from app.settings import Settings, settings


def test_admin_is_locked_unless_dev_is_asked_for(monkeypatch):
    monkeypatch.delenv("ENV")
    assert Settings(_env_file=None).env == "production"
    monkeypatch.setattr(settings, "env", "production")
    c = TestClient(app)
    assert c.get("/admin/entities").status_code == 503  # Cloudflare Access not set up
    monkeypatch.setattr(settings, "cf_access_aud", "aud")
    monkeypatch.setattr(settings, "cf_access_team_domain", "t.cloudflareaccess.com")
    assert c.get("/admin/entities").status_code == 401  # no token
    assert c.get("/admin/overview").status_code == 401
    assert c.post("/admin/publish/app/x").status_code == 401
