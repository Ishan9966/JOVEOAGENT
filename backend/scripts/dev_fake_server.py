"""Development only: serve the API backed by the offline fakes (no API keys, synthetic data).

    cd backend && .venv/bin/python scripts/dev_fake_server.py

Useful for working on the UI. Never use its output as a real market brief.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import uvicorn  # noqa: E402
from langgraph.store.memory import InMemoryStore  # noqa: E402

import app.api as api  # noqa: E402
from app.service import ScoutService  # noqa: E402
from tests.fakes import FakeJobs, FakeLLM, make_settings  # noqa: E402

api.service = ScoutService(make_settings(adzuna_min_interval_s=0), llm=FakeLLM(), jobs=FakeJobs(niche_terms=("welder",)), store=InMemoryStore())
api.service.demo = True  # the UI labels everything as synthetic demo data

if __name__ == "__main__":
    uvicorn.run(api.app, host="127.0.0.1", port=8000)
