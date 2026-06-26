# OWNER: Sher  ·  Phase 0 smoke test. Sher expands the suite in Phase 1 (see §20.1 of the guide).
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}
