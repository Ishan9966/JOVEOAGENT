"""End-to-end graph tests with fake LLM + fake jobs API (no network, no keys)."""

import uuid

from langgraph.store.memory import InMemoryStore
from langgraph.types import Command

from app.graph import build_graph
from app.nodes import ScoutContext
from app.schemas import MarketBrief

from .fakes import FakeJobs, FakeLLM, make_settings


def run(request, *, llm=None, jobs=None, settings=None, store=None, approval=False, user_id="u1"):
    graph = build_graph(store=store or InMemoryStore())
    ctx = ScoutContext(llm=llm if llm is not None else FakeLLM(), jobs=jobs or FakeJobs(), settings=settings or make_settings())
    cfg = {"configurable": {"thread_id": str(uuid.uuid4())}}
    out = graph.invoke({"raw_request": request, "user_id": user_id, "require_plan_approval": approval}, cfg, context=ctx)
    return graph, ctx, cfg, out


def interrupts(out):
    return [i.value for i in out.get("__interrupt__", [])]


def test_clear_request_goes_straight_through():
    _, _, _, out = run("Data Analyst, Bangalore")
    assert not interrupts(out)
    brief = MarketBrief.model_validate(out["brief"])
    assert brief.run_notes.questions_asked == []
    assert brief.stats["currency"] == "INR"
    assert brief.recommendations.salary_band is not None
    assert {i.dimension for i in brief.insights} >= {"demand", "compensation", "skills"}
    # the fabricated "98765" statement was replaced by the computed wording
    assert all("98765" not in i.statement for i in brief.insights)
    # lead skills are restricted to skills actually counted, with variants merged
    assert "NotASkill" not in brief.recommendations.lead_skills
    assert "Postgres" not in [s["name"] for s in brief.stats["skills"]]
    assert "# Talent market brief" in out["brief_markdown"]


def test_ambiguous_request_pauses_and_resumes():
    graph, ctx, cfg, out = run("Engineer, Texas")
    (pause,) = interrupts(out)
    assert pause["type"] == "clarification" and 1 <= len(pause["questions"]) <= 3
    assert graph.get_state(cfg).next == ("ask_user",)

    out = graph.invoke(Command(resume={"answers": ["Civil", "Houston"]}), cfg, context=ctx)
    assert not interrupts(out)
    brief = out["brief"]
    assert brief["role"] == "Civil Engineer"
    assert [qa["answer"] for qa in brief["run_notes"]["questions_asked"]] == ["Civil", "Houston"]


def test_vague_answer_asks_again_then_proceeds_with_assumptions():
    graph, ctx, cfg, out = run("Engineer, Texas")
    out = graph.invoke(Command(resume="not sure"), cfg, context=ctx)
    (pause,) = interrupts(out)
    assert pause["round"] == 2
    out = graph.invoke(Command(resume="still not sure"), cfg, context=ctx)  # rounds exhausted
    assert not interrupts(out)
    notes = out["brief"]["run_notes"]
    assert len(notes["questions_asked"]) == 3
    assert any("Software engineer" in a for a in notes["assumptions"])


def test_niche_role_broadens_at_most_twice_and_says_so():
    jobs = FakeJobs(niche=True)
    _, _, _, out = run("Underwater Welder, Austin", jobs=jobs)
    assert out["broaden_attempts"] == 2
    assert len(out["brief"]["run_notes"]["search_attempts"]) == 3
    caveats = " ".join(out["brief"]["run_notes"]["data_caveats"])
    assert "directional" in caveats


def test_large_volume_is_batched_in_parallel():
    settings = make_settings(max_analyse_postings=400, batch_size=50, target_postings=400, max_tool_calls_per_fetch=12)
    jobs = FakeJobs(per_query=300)
    _, _, _, out = run("Data Analyst, Bangalore", llm=FakeLLM(pages=3), jobs=jobs, settings=settings)
    assert len(out["postings"]) > 200
    assert len(out["batch_results"]) >= 4
    assert out["brief"]["run_notes"]["postings_analysed"] > 200


def test_jobs_api_auth_failure_does_not_crash():
    _, _, _, out = run("Data Analyst, Bangalore", jobs=FakeJobs(fail_kind="auth"))
    brief = out["brief"]
    assert brief["run_notes"]["postings_relevant"] == 0
    assert out["broaden_attempts"] == 0  # retrying cannot fix bad credentials
    assert "Do not share" in brief["hiring_outlook"]["reason"]


def test_rate_limited_api_still_returns_a_brief():
    _, _, _, out = run("Data Analyst, Bangalore", jobs=FakeJobs(fail_kind="rate_limit"))
    assert out["broaden_attempts"] == 2
    assert any("rate_limit" in e for e in out["brief"]["run_notes"]["errors"])


def test_llm_failure_falls_back_to_deterministic_pipeline():
    _, _, _, out = run("Data Analyst, Bangalore", llm=FakeLLM(fail=True, tool_calls=False))
    brief = MarketBrief.model_validate(out["brief"])
    assert brief.insights and brief.run_notes.errors
    assert brief.stats["skill_extraction"] == "keyword_fallback"


def test_plan_approval_pause_accepts_edits():
    graph, ctx, cfg, out = run("Data Analyst, Bangalore", approval=True)
    (pause,) = interrupts(out)
    assert pause["type"] == "plan_review"
    out = graph.invoke(Command(resume={"action": "edit", "plan": {"max_days_old": 14}}), cfg, context=ctx)
    assert out["search_plan"]["max_days_old"] == 14
    assert any("edited the search plan" in a for a in out["brief"]["run_notes"]["assumptions"])


def test_store_remembers_explicit_currency_across_runs():
    store = InMemoryStore()
    # A derived local currency is not a preference and must not be remembered...
    run("Data Analyst, Bangalore", store=store, user_id="csm-7")
    _, _, _, out = run("Data Analyst, Pune", store=store, user_id="csm-7")
    assert "currency" not in out["preferences"]
    assert out["brief"]["stats"]["currency"] == "INR"
    # ...but an explicitly requested one is, and later runs use it (with FX conversion noted).
    run("Data Analyst, Bangalore, pay in USD", store=store, user_id="csm-7")
    _, _, _, out = run("Data Analyst, Pune", store=store, user_id="csm-7")
    assert out["preferences"]["currency"] == "USD"
    assert out["brief"]["stats"]["currency"] == "USD"
    notes = out["brief"]["run_notes"]
    assert any("saved preferences" in a for a in notes["assumptions"])
    assert any("FX" in c for c in notes["data_caveats"])
