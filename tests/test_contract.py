# OWNER: Sher  ·  Phase 0 contract smoke. Proves the skeleton is alive and the response
# validates against the frozen schema. Reasoning correctness comes later (logic is a stub now).
import json
import pathlib

from fastapi.testclient import TestClient

from app.main import app
from app.schemas import TicketResponse

client = TestClient(app)
SAMPLES = pathlib.Path(__file__).resolve().parent.parent / "samples"


def test_analyze_ticket_returns_valid_schema():
    req = json.loads((SAMPLES / "sample_01_request.json").read_text())
    r = client.post("/analyze-ticket", json=req)
    assert r.status_code == 200
    body = r.json()
    TicketResponse(**body)                      # raises if any field/enum is wrong
    assert body["ticket_id"] == req["ticket_id"]  # ticket_id must be echoed


def test_missing_required_field_is_400():
    r = client.post("/analyze-ticket", json={"ticket_id": "X"})  # no complaint
    assert r.status_code == 400


def test_empty_complaint_is_422():
    r = client.post("/analyze-ticket", json={"ticket_id": "X", "complaint": "   "})
    assert r.status_code == 422
