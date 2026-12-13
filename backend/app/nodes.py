"""Graph nodes and routers.

Each node reads the typed state, does one job, and returns only the keys it changes.
Services (LLM, jobs client, settings) arrive through ``runtime.context`` so tests can swap
in fakes; the long-term Store arrives through ``runtime.store``.

Important property of ``interrupt()``: when a paused run resumes, the interrupted node is
re-executed from its first line. So the pause nodes (``ask_user``, ``review_plan``) do no
LLM calls or side effects before ``interrupt()`` — the questions are generated upstream in
``interpret_request`` and simply read from state here.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langgraph.runtime import Runtime
from langgraph.types import Send, interrupt
from pydantic import ValidationError

from . import prompts
from .analysis.postings import dedupe, is_title_relevant
from .analysis.skills import canonical_skill, extract_skills_from_text
from .analysis.stats import build_analysis, uses_only_known_numbers, numbers_in
from .config import Settings
from .fallbacks import heuristic_broaden, heuristic_interpretation, heuristic_narrative, heuristic_plan
from .jobs_api import SUPPORTED_COUNTRIES, JobsClient, normalise_country
from .llm import LLM, LLMError
from .memory import load_prefs, save_prefs
from .render import render_markdown
from .schemas import (
    BatchExtraction, BriefNarrative, EvidenceRef, HiringOutlook, Insight, MarketBrief,
    QAPair, Recommendations, RequestInterpretation, RunNotes, SalaryBand, SearchAttempt, SearchPlan,
)
from .state import BatchTask, ScoutState
from .tools import make_search_jobs_tool

log = logging.getLogger(__name__)


@dataclass
class ScoutContext:
    """Run-scoped dependencies, passed as ``context=`` on every invoke/resume."""

    llm: LLM | None
    jobs: JobsClient
    settings: Settings


Rt = Runtime[ScoutContext]


def _structured(rt: Rt, schema, system: str, user: str, step: str):
    """Call the LLM for a schema; returns (obj | None, updates-for-bookkeeping)."""
    if rt.context.llm is None:
        return None, {"errors": [f"{step}: no LLM configured, used fallback."]}
    try:
        obj, model = rt.context.llm.structured(schema, system, user)
        return obj, {"models_used": [f"{step}: {model}"]}
    except LLMError as e:
        log.warning("%s failed: %s", step, e)
        return None, {"errors": [f"{step}: LLM output unusable after retries and fallback model; used deterministic fallback."]}


def _merge(*updates: dict) -> dict:
    out: dict[str, Any] = {}
    for u in updates:
        for k, v in u.items():
            if isinstance(v, list) and isinstance(out.get(k), list):
                out[k] = out[k] + v
            else:
                out[k] = v
    return out


# ======================================================================================
# 1. Intake
# ======================================================================================


def intake(state: ScoutState, runtime: Rt) -> dict:
    """Normalise the raw request, load long-term preferences, initialise counters."""
    prefs = load_prefs(runtime.store, state.get("user_id", "default"))
    return {
        "raw_request": (state.get("raw_request") or "").strip(),
        "preferences": prefs,
        "clarify_rounds": 0,
        "fetch_attempts": 0,
        "broaden_attempts": 0,
        "postings": [],
        "raw_fetched": 0,
        "relevant_count": 0,
        "fatal_fetch_error": None,
    }


# ======================================================================================
# 2. Clarify (HITL #1)
# ======================================================================================


def interpret_request(state: ScoutState, runtime: Rt) -> dict:
    """LLM reads request + Q&A so far, decides if it is clear, and drafts questions if not."""
    s = runtime.context.settings
    qa = state.get("qa_log", [])
    qa_txt = "\n".join(f"Q (round {x['round']}): {x['question']}\nA: {x['answer']}" for x in qa) or "(none yet)"
    user = (
        f"Hiring request: {state.get('raw_request') or '(empty)'}\n\n"
        f"Clarifying Q&A so far:\n{qa_txt}\n\n"
        f"Clarification rounds used: {state.get('clarify_rounds', 0)} of {s.max_clarify_rounds}."
    )
    interp, book = _structured(runtime, RequestInterpretation, prompts.INTERPRET_SYSTEM, user, "interpret_request")
    if interp is None:
        interp = heuristic_interpretation(state.get("raw_request", ""), qa)

    # Deterministic guards: never let the model wave through a request we cannot search.
    questions = list(interp.questions)
    cc = normalise_country(interp.country_code)
    clear = bool(interp.is_clear and interp.role and interp.location and interp.role_is_specific
                 and interp.location_is_specific and cc)
    if not interp.role and not any("role" in q.lower() for q in questions):
        questions.insert(0, "What role are you hiring for (job title or discipline)?")
    if not interp.location and not any(w in " ".join(questions).lower() for w in ("where", "location", "city")):
        questions.append("Which city or region should I research?")
    if interp.location and not cc and not questions:
        questions.append(
            "My job data covers these countries only: " + ", ".join(sorted(SUPPORTED_COUNTRIES)).upper()
            + ". Which covered market should I research instead?"
        )
    if not clear and not questions:
        questions.append(f"Could you be more specific about the role and location in: '{state.get('raw_request')}'?")
    questions = questions[:3]

    rounds = state.get("clarify_rounds", 0)
    needs = (not clear) and rounds < s.max_clarify_rounds
    request = interp.model_dump()
    request["country_code"] = cc
    updates: dict[str, Any] = {"request": request, "needs_clarification": needs,
                               "pending_questions": questions if needs else []}

    if not needs:
        # Final interpretation: record assumptions and apply remembered preferences once.
        assumptions = list(interp.assumptions)
        if not clear:
            assumptions += interp.assumptions_if_unanswered or [
                f"Clarification rounds exhausted; proceeding with the best reading of '{state.get('raw_request')}'."
            ]
            if not request.get("role"):
                request["role"] = state.get("raw_request") or "unspecified role"
        prefs = state.get("preferences", {})
        if not cc and prefs.get("country_code"):
            request["country_code"] = prefs["country_code"]
            assumptions.append(f"Country '{prefs['country_code']}' taken from your saved preferences.")
        # currency_source records *why* we use a currency, so only an explicit user choice
        # is ever saved back to long-term memory (a derived local currency is not a preference).
        if request.get("currency"):
            request["currency_source"] = "user"
        elif prefs.get("currency"):
            request["currency"], request["currency_source"] = prefs["currency"], "preference"
            assumptions.append(f"Pay reported in {prefs['currency']}, from your saved preferences.")
        elif request.get("country_code") in SUPPORTED_COUNTRIES:
            request["currency"], request["currency_source"] = SUPPORTED_COUNTRIES[request["country_code"]], "local"
            assumptions.append(f"Pay reported in {request['currency']}, the local currency of the postings.")
        updates["assumptions"] = assumptions
    return _merge(updates, book)


def route_after_interpret(state: ScoutState) -> str:
    """Decision 1: is the request clear enough? (rounds are capped inside interpret_request)."""
    return "ask_user" if state.get("needs_clarification") else "plan_search"


def _normalise_answers(value: Any, questions: list[str]) -> list[str]:
    if isinstance(value, dict):
        value = value.get("answers", value.get("answer", ""))
    if isinstance(value, str):
        return [value.strip()] + ["(answered above)"] * (len(questions) - 1)
    if isinstance(value, list):
        answers = [str(a).strip() for a in value]
        return (answers + [""] * len(questions))[: len(questions)]
    return [""] * len(questions)


def ask_user(state: ScoutState) -> dict:
    """PAUSE: show the pending questions; resume with Command(resume=answers)."""
    questions = state.get("pending_questions") or []
    rnd = state.get("clarify_rounds", 0) + 1
    answer = interrupt({
        "type": "clarification",
        "round": rnd,
        "request": state.get("raw_request"),
        "questions": questions,
    })
    answers = _normalise_answers(answer, questions)
    qa = [{"round": rnd, "question": q, "answer": a or "(no answer)"} for q, a in zip(questions, answers)]
    return {"qa_log": qa, "clarify_rounds": rnd, "pending_questions": []}


# ======================================================================================
# 3. Plan (+ optional HITL #2) and fetch
# ======================================================================================


def plan_search(state: ScoutState, runtime: Rt) -> dict:
    s = runtime.context.settings
    req = state.get("request", {})
    user = (
        f"Interpreted request:\n{json.dumps(req, indent=2)}\n\n"
        f"Target number of postings: {s.target_postings}."
    )
    plan, book = _structured(runtime, SearchPlan, prompts.PLAN_SYSTEM, user, "plan_search")
    if plan is None:
        plan = heuristic_plan(req, s.target_postings)
    cc = normalise_country(plan.country_code) or normalise_country(req.get("country_code"))
    plan = plan.model_copy(update={
        "country_code": cc or plan.country_code,
        "target_postings": min(plan.target_postings, s.max_analyse_postings),
    })
    return _merge({"search_plan": plan.model_dump()}, book)


def route_after_plan(state: ScoutState) -> str:
    return "review_plan" if state.get("require_plan_approval") else "fetch_postings"


def review_plan(state: ScoutState) -> dict:
    """PAUSE (optional): the user approves the plan or edits any of its fields."""
    plan = state["search_plan"]
    decision = interrupt({
        "type": "plan_review",
        "plan": plan,
        "message": "Approve this search plan, or edit any field before I fetch postings.",
    })
    if not isinstance(decision, dict) or decision.get("action", "approve") == "approve" and "plan" not in decision:
        return {}
    edits = decision.get("plan") or {}
    try:
        new_plan = SearchPlan.model_validate({**plan, **edits}).model_dump()
    except ValidationError as e:
        return {"errors": [f"Plan edit rejected ({e.error_count()} invalid field(s)); kept the original plan."]}
    changed = [k for k in new_plan if new_plan[k] != plan.get(k)]
    if not changed:
        return {}
    return {"search_plan": new_plan, "assumptions": [f"User edited the search plan: {', '.join(changed)}."]}


def _all_variants(state: ScoutState) -> list[str]:
    seen = list(state.get("search_plan", {}).get("title_variants", []))
    for a in state.get("search_attempts", []):
        seen += a.get("title_variants", [])
    return list(dict.fromkeys(seen))


def fetch_postings(state: ScoutState, runtime: Rt) -> dict:
    """Tool-calling round: the model decides which searches/pages to run within a budget."""
    ctx, s = runtime.context, runtime.context.settings
    plan = SearchPlan.model_validate(state["search_plan"])
    attempt = state.get("fetch_attempts", 0) + 1
    existing = state.get("postings", [])
    errors: list[str] = []
    book: dict = {}

    cc = normalise_country(plan.country_code)
    if not cc:
        msg = f"Country '{plan.country_code}' is not covered by the jobs API."
        return {"fatal_fetch_error": msg, "fetch_attempts": attempt, "errors": [msg]}

    tool = make_search_jobs_tool(ctx.jobs, s.results_per_page)
    artifacts: list[dict] = []
    calls, fatal = 0, None

    def run_call(call: dict) -> ToolMessage:
        nonlocal calls, fatal
        msg = tool.invoke({**call, "type": "tool_call"})
        calls += 1
        art = msg.artifact or {}
        artifacts.append(art)
        if art.get("error") in {"auth", "config"}:
            fatal = art.get("error_message")
        elif art.get("error"):
            errors.append(f"Jobs API {art['error']} on '{call['args'].get('what')}': {art.get('error_message')}")
        return msg

    if ctx.llm is not None:
        relevant_now = sum(1 for p in existing if p.get("prefilter_relevant"))
        messages = [
            SystemMessage(prompts.FETCH_SYSTEM.format(target=plan.target_postings, max_calls=s.max_tool_calls_per_fetch)),
            HumanMessage(
                f"Search plan (attempt {attempt}):\n{json.dumps(plan.model_dump(), indent=2)}\n\n"
                f"Already collected: {len(existing)} unique postings, {relevant_now} look relevant."
            ),
        ]
        try:
            for _ in range(4):
                ai = ctx.llm.tool_step(messages, [tool])
                messages.append(ai)
                if not ai.tool_calls:
                    break
                for tc in ai.tool_calls:
                    if calls >= s.max_tool_calls_per_fetch or fatal:
                        messages.append(ToolMessage('{"error": "budget_exhausted"}', tool_call_id=tc["id"]))
                        continue
                    messages.append(run_call(tc))
                if fatal or calls >= s.max_tool_calls_per_fetch:
                    break
            book = {"models_used": ["fetch_postings: tool calling"]}
        except LLMError as e:
            errors.append(f"fetch_postings: tool-calling model failed ({str(e)[:120]}); used scripted searches.")

    if calls == 0 and not fatal:
        # Deterministic fallback: page 1 of every variant, then page 2 of the first one.
        script = [(v, 1) for v in plan.title_variants] + [(plan.title_variants[0], 2)]
        for i, (what, page) in enumerate(script[: s.max_tool_calls_per_fetch]):
            run_call({"name": tool.name, "id": f"fallback-{attempt}-{i}", "args": {
                "what": what, "country": cc, "where": plan.where, "page": page, "max_days_old": plan.max_days_old}})
            if fatal:
                break

    incoming = [p for a in artifacts for p in a.get("postings", [])]
    merged, added = dedupe(existing, incoming)
    merged = [dict(p) for p in merged]  # never mutate dicts owned by the previous checkpoint
    variants = list(dict.fromkeys(_all_variants(state) + plan.title_variants))
    for p in merged:
        p["prefilter_relevant"] = is_title_relevant(p.get("title", ""), variants)
    relevant = sum(1 for p in merged if p["prefilter_relevant"])
    totals = [a.get("total_count", 0) for a in artifacts if not a.get("error")]

    record = SearchAttempt(
        attempt=attempt, title_variants=plan.title_variants, where=plan.where, country_code=cc,
        max_days_old=plan.max_days_old, api_calls=calls, new_unique_postings=added,
        relevant_after_attempt=relevant, note=plan.rationale,
    ).model_dump()
    updates = {
        "postings": merged,
        "relevant_count": relevant,
        "fetch_attempts": attempt,
        "raw_fetched": state.get("raw_fetched", 0) + len(incoming),
        "search_attempts": [record],
        "adzuna_total": max(totals) if totals else state.get("adzuna_total", 0),
        "errors": errors,
    }
    if fatal:
        updates["fatal_fetch_error"] = fatal
        updates["errors"] = errors + [f"Jobs API unavailable: {fatal}"]
    return _merge(updates, book)


def select_for_analysis(state: ScoutState, settings: Settings) -> list[dict]:
    """Pre-filtered postings, newest first, capped. Deterministic so router and merge agree."""
    rel = [p for p in state.get("postings", []) if p.get("prefilter_relevant")]
    rel.sort(key=lambda p: p.get("created") or "", reverse=True)
    return rel[: settings.max_analyse_postings]


def route_after_fetch(state: ScoutState, runtime: Rt):
    """Decision 2: enough postings? If not (and retries remain), broaden; else fan out analysis."""
    s = runtime.context.settings
    enough = state.get("relevant_count", 0) >= s.min_relevant_postings
    retries_left = state.get("broaden_attempts", 0) < s.max_broaden_retries
    if not enough and retries_left and not state.get("fatal_fetch_error"):
        return "broaden_search"
    return dispatch_batches(state, s)


def dispatch_batches(state: ScoutState, settings: Settings):
    """Fan-out with Send: one analyse_batch task per chunk of postings, run in parallel."""
    selected = select_for_analysis(state, settings)
    if not selected:
        return "merge_analysis"
    role = state.get("request", {}).get("role") or state.get("raw_request", "")
    size = settings.batch_size
    return [
        Send("analyse_batch", BatchTask(batch_id=i // size, role=role, postings=selected[i: i + size]))
        for i in range(0, len(selected), size)
    ]


def broaden_search(state: ScoutState, runtime: Rt) -> dict:
    s = runtime.context.settings
    attempt = state.get("broaden_attempts", 0) + 1
    plan = SearchPlan.model_validate(state["search_plan"])
    user = (
        f"Previous plan:\n{json.dumps(plan.model_dump(), indent=2)}\n\n"
        f"Result: {state.get('relevant_count', 0)} relevant postings; we need at least {s.min_relevant_postings}.\n"
        f"This is broadening attempt {attempt} of {s.max_broaden_retries}. Request: {json.dumps(state.get('request', {}))}"
    )
    new, book = _structured(runtime, SearchPlan, prompts.BROADEN_SYSTEM, user, "broaden_search")
    if new is None or (new.title_variants == plan.title_variants and new.where == plan.where
                       and new.max_days_old == plan.max_days_old):
        new = heuristic_broaden(plan, attempt)
    new = new.model_copy(update={
        "country_code": normalise_country(new.country_code) or plan.country_code,
        "target_postings": plan.target_postings,
    })
    note = (f"Search broadened (attempt {attempt}) after only {state.get('relevant_count', 0)} relevant postings: "
            f"{new.rationale or 'wider titles/location/date range'}")
    return _merge({"search_plan": new.model_dump(), "broaden_attempts": attempt, "assumptions": [note]}, book)


# ======================================================================================
# 4. Analyse (parallel batches) and merge
# ======================================================================================


def _keyword_items(postings: list[dict]) -> list[dict]:
    return [{
        "posting_id": p["id"], "relevant": True, "seniority": "unknown", "method": "keyword",
        "skills": extract_skills_from_text(f"{p.get('title', '')} {p.get('description', '')}"),
    } for p in postings]


def analyse_batch(task: BatchTask, runtime: Rt) -> dict:
    """One parallel task: per-posting relevance, skills and seniority for up to batch_size postings."""
    postings = task["postings"]
    local = {f"p{i + 1}": p for i, p in enumerate(postings)}  # short ids are copied more reliably
    lines = [
        f"[{lid}] {p.get('title')} | {p.get('company')} | {p.get('location')}\n{(p.get('description') or '')[:600]}"
        for lid, p in local.items()
    ]
    user = f"Role being analysed: {task['role']}\n\nPostings ({len(local)}):\n\n" + "\n\n".join(lines)
    out, book = _structured(
        runtime, BatchExtraction, prompts.ANALYSE_SYSTEM.format(role=task["role"]), user,
        f"analyse_batch[{task['batch_id']}]",
    )
    items: list[dict] = []
    if out is not None:
        got = {it.posting_id.strip(): it for it in out.items}
        missing = []
        for lid, p in local.items():
            it = got.get(lid)
            if it is None:
                missing.append(p)
                continue
            items.append({"posting_id": p["id"], "relevant": it.relevant, "skills": it.skills,
                          "seniority": it.seniority, "method": "llm"})
        items += _keyword_items(missing)
    else:
        items = _keyword_items(postings)
    return _merge({"batch_results": [{"batch_id": task["batch_id"], "items": items}]}, book)


def merge_analysis(state: ScoutState, runtime: Rt) -> dict:
    """Fan-in: combine batch extractions and compute every statistic deterministically."""
    s = runtime.context.settings
    selected = select_for_analysis(state, s)
    extractions = [it for b in state.get("batch_results", []) for it in b["items"]]
    req = state.get("request", {})
    plan = state.get("search_plan", {})
    currency = req.get("currency") or SUPPORTED_COUNTRIES.get(plan.get("country_code", ""), "USD")
    analysis = build_analysis(
        selected, extractions, currency=currency,
        adzuna_total=state.get("adzuna_total", 0), max_days_old=plan.get("max_days_old", 30),
    )
    return {"analysis": analysis}


# ======================================================================================
# 5. Write the brief
# ======================================================================================


def _evidence(ids: list[str], by_id: dict[str, dict]) -> list[EvidenceRef]:
    out = []
    for pid in ids[:3]:
        p = by_id.get(pid)
        if p:
            out.append(EvidenceRef(posting_id=pid, title=p.get("title", ""), company=p.get("company", ""), url=p.get("url")))
    return out


def _canon_key(name: str) -> str:
    return canonical_skill(name)[0]


def write_brief(state: ScoutState, runtime: Rt) -> dict:
    s = runtime.context.settings
    analysis = state.get("analysis") or {}
    req = state.get("request", {})
    role = req.get("role") or state.get("raw_request", "")
    location = req.get("location") or (state.get("search_plan", {}).get("where") or "")
    facts = analysis.get("facts", [])
    fact_by_id = {f["id"]: f for f in facts}
    n_rel = analysis.get("n_relevant", 0)
    thin = n_rel < s.min_relevant_postings
    book: dict = {}

    notes_for_llm = []
    if state.get("broaden_attempts"):
        notes_for_llm.append(f"The search was broadened {state['broaden_attempts']} time(s) to find enough postings.")
    if thin:
        notes_for_llm.append(f"Evidence is thin: only {n_rel} relevant postings.")

    narrative: BriefNarrative | None = None
    if facts:
        user = (
            f"Role: {role}\nLocation: {location}\nCurrency: {analysis.get('currency')}\n"
            f"Notes: {' '.join(notes_for_llm) or 'none'}\n\n"
            f"FACTS:\n{json.dumps([{k: f[k] for k in ('id', 'dimension', 'statement', 'support', 'confidence')} for f in facts], indent=1)}\n\n"
            f"TOP TITLES: {json.dumps(analysis.get('top_titles', []))}\n"
            f"Demand signals: {json.dumps(analysis.get('demand', {}))}"
        )
        narrative, book = _structured(runtime, BriefNarrative, prompts.WRITE_SYSTEM, user, "write_brief")
        if narrative is None:
            narrative = heuristic_narrative(analysis, role, location)

    by_id = {p["id"]: p for p in state.get("postings", [])}
    allowed_all: set[float] = set()
    for f in facts:
        allowed_all |= numbers_in(f["statement"])

    insights: list[Insight] = []
    if narrative:
        used: set[str] = set()
        for choice in narrative.insights:
            f = fact_by_id.get(choice.fact_id.strip())
            if not f or f["id"] in used:
                continue
            used.add(f["id"])
            stmt = choice.statement.strip()
            if not stmt or not uses_only_known_numbers(stmt, numbers_in(f["statement"])):
                stmt = f["statement"]  # the model changed a number: fall back to the computed wording
            insights.append(Insight(dimension=f["dimension"], statement=stmt, confidence=f["confidence"],
                                    postings_count=f["support"], evidence=_evidence(f["evidence_ids"], by_id)))
        # Guarantee coverage of the three required dimensions when facts exist for them.
        for fid in ("demand_volume", "pay_range", "pay_disclosure", "skill_1"):
            f = fact_by_id.get(fid)
            dim_covered = any(i.dimension == (f or {}).get("dimension") for i in insights)
            if f and fid not in used and not dim_covered:
                insights.append(Insight(dimension=f["dimension"], statement=f["statement"], confidence=f["confidence"],
                                        postings_count=f["support"], evidence=_evidence(f["evidence_ids"], by_id)))
                used.add(fid)

    # Recommendations
    comp = analysis.get("compensation", {})
    band, salary_note = None, ""
    if comp.get("n_disclosed", 0) >= 5 and comp.get("median"):
        band = SalaryBand(currency=comp["currency"], low=comp["p25"], median=comp["median"], high=comp["p75"],
                          based_on_postings=comp["n_disclosed"])
        salary_note = "Band = middle 50% of disclosed, annualised pay. Advertise near or above the median to compete."
        if comp.get("n_disclosed", 0) < 10:
            salary_note += " Based on fewer than 10 postings: directional only."
    elif n_rel:
        salary_note = (f"Only {comp.get('n_disclosed', 0)} postings disclose pay, too few for a reliable band; "
                       "validate pay with a salary survey or the client's recent offers.")
    else:
        salary_note = "No postings available to estimate pay."

    skill_names = {_canon_key(r["name"]): r["name"] for r in analysis.get("skills", [])}
    lead: list[str] = []
    for sk in (narrative.lead_skills if narrative else []):
        k = _canon_key(sk)
        if k in skill_names and skill_names[k] not in lead:
            lead.append(skill_names[k])
    for r in analysis.get("skills", []):
        if len(lead) >= 3:
            break
        if r["name"] not in lead:
            lead.append(r["name"])

    if narrative:
        title = narrative.suggested_title.strip() or role
        title_why = narrative.title_rationale
        summary = narrative.summary.strip()
        if not uses_only_known_numbers(summary, allowed_all):
            summary = heuristic_narrative(analysis, role, location).summary
        rating, reason = narrative.outlook, narrative.outlook_reason.strip()
        if not uses_only_known_numbers(reason, allowed_all | {float(n_rel)}):
            from .fallbacks import heuristic_outlook
            rating, reason = heuristic_outlook(analysis)
    else:
        title, title_why = role, "No postings were available; using the requested title."
        err = state.get("fatal_fetch_error")
        summary = (f"No relevant postings for {role} in {location} could be retrieved"
                   + (f" because the jobs API was unavailable ({err})." if err else
                      " even after broadening the search. The role may be very niche in this market, or the title may differ locally."))
        rating = "Hard to fill"
        reason = ("No comparable postings were found; treat as hard to fill until verified with other sources."
                  if not err else "Could not assess: no data retrieved. Do not share this outlook.")

    # Run notes
    comp_caveats = []
    if comp.get("n_predicted_excluded"):
        comp_caveats.append(f"{comp['n_predicted_excluded']} posting(s) carried Adzuna-estimated (not advertised) salaries and were excluded from pay figures.")
    if comp.get("n_inconsistent_excluded"):
        comp_caveats.append(f"{comp['n_inconsistent_excluded']} salary value(s) were implausible after normalisation and were excluded.")
    if comp.get("n_annualised_from_other_period"):
        comp_caveats.append(f"{comp['n_annualised_from_other_period']} pay value(s) were converted to annual from hourly/daily/monthly rates (x2080 / x230 / x12).")
    if comp.get("converted_from"):
        comp_caveats.append(f"Pay converted to {comp['currency']} from {', '.join(comp['converted_from'])} using fixed approximate FX rates.")
    caveats = [
        "Adzuna returns description snippets, not full job descriptions, so skills mentioned only in the full text are missed.",
        "Hiring outlook is inferred from demand-side signals (volume, freshness, employer spread, specialisation); candidate supply is not observed.",
        *comp_caveats,
    ]
    if analysis.get("skill_extraction") == "keyword_fallback":
        caveats.append("Some skills came from keyword matching because LLM extraction failed for at least one batch.")
    n_sel = analysis.get("n_analysed", 0)
    if n_sel and n_sel - n_rel > 0:
        caveats.append(f"The LLM judged {n_sel - n_rel} fetched postings irrelevant to the role and excluded them.")
    total_relevant_pre = state.get("relevant_count", 0)
    if total_relevant_pre > n_sel:
        caveats.append(f"Only the {n_sel} most recent of {total_relevant_pre} matching postings were analysed (cost/context cap).")
    if thin:
        caveats.append(f"Fewer than {s.min_relevant_postings} relevant postings after {state.get('broaden_attempts', 0)} broadening attempt(s): findings are directional.")

    notes = RunNotes(
        questions_asked=[QAPair(**qa) for qa in state.get("qa_log", [])],
        postings_fetched=state.get("raw_fetched", 0),
        postings_after_dedupe=len(state.get("postings", [])),
        postings_relevant=n_rel,
        postings_analysed=n_sel,
        search_attempts=[SearchAttempt(**a) for a in state.get("search_attempts", [])],
        assumptions=list(dict.fromkeys(state.get("assumptions", []))),
        data_caveats=caveats,
        errors=list(dict.fromkeys(state.get("errors", []) + book.get("errors", []))),
        models_used=list(dict.fromkeys(state.get("models_used", []) + book.get("models_used", []))),
    )
    brief = MarketBrief(
        role=role, location=location, generated_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        summary=summary, insights=insights,
        recommendations=Recommendations(suggested_title=title, title_rationale=title_why, salary_band=band,
                                        salary_note=salary_note, lead_skills=lead[:6]),
        hiring_outlook=HiringOutlook(rating=rating, reason=reason),
        run_notes=notes,
        stats={k: v for k, v in analysis.items() if k not in {"facts", "relevant_ids"}},
    )

    save_prefs(runtime.store, state.get("user_id", "default"), {
        "currency": req.get("currency") if req.get("currency_source") == "user" else None,
        "country_code": req.get("country_code"),
        "work_mode": req.get("work_mode"),
    })
    data = brief.model_dump()
    return {"brief": data, "brief_markdown": render_markdown(data)}
