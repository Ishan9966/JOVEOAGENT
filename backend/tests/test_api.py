"""API smoke test: start -> clarification pause -> resume -> brief, over NDJSON streams."""

import json

import pytest
from fastapi.testclient import TestClient
from langgraph.store.memory import InMemoryStore

import app.api as api
from app.service import ScoutService

from .fakes import FakeJobs, FakeLLM, make_settings


@pytest.fixture
def client(monkeypatch):
    svc = ScoutService(make_settings(), llm=FakeLLM(), jobs=FakeJobs(), store=InMemoryStore())
    monkeypatch.setattr(api, "service", svc)
    return TestClient(api.app)


def events(resp):
    return [json.loads(line) for line in resp.text.splitlines() if line.strip()]


def test_pause_and_resume_over_http(client):
    ev = events(client.post("/api/runs", json={"request": "Engineer, Texas"}))
    assert ev[0]["event"] == "started" and ev[-1]["event"] == "awaiting_input"
    tid = ev[0]["thread_id"]
    assert client.get(f"/api/runs/{tid}").json()["event"] == "awaiting_input"

    ev = events(client.post(f"/api/runs/{tid}/resume", json={"value": ["Software", "Austin"]}))
    assert any(e["event"] == "progress" and e["node"] == "fetch_postings" for e in ev)
    assert ev[-1]["event"] == "complete" and ev[-1]["brief"]["role"] == "Software Engineer"
    # resuming a finished run is rejected
    assert client.post(f"/api/runs/{tid}/resume", json={"value": "x"}).status_code == 409
