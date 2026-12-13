"""Deterministic fallbacks used when an LLM call fails twice on both models.

They are intentionally simple: the goal is a usable (clearly-labelled) brief instead of a
crash, not to match the LLM's quality.
"""

from __future__ import annotations

import re

from .jobs_api import normalise_country
from .schemas import BriefNarrative, InsightChoice, RequestInterpretation, SearchPlan

_GENERIC_ROLES = {"engineer", "manager", "analyst", "consultant", "specialist", "associate", "technician", "officer", "developer"}
_CITY_COUNTRY = {
    "bangalore": "in", "bengaluru": "in", "mumbai": "in", "delhi": "in", "pune": "in", "hyderabad": "in", "chennai": "in",
    "london": "gb", "manchester": "gb", "texas": "us", "austin": "us", "new york": "us", "california": "us",
    "san francisco": "us", "seattle": "us", "chicago": "us", "toronto": "ca", "sydney": "au", "berlin": "de",
    "paris": "fr", "singapore": "sg", "amsterdam": "nl",
}
_US_STATES = {"texas", "california", "florida", "new york state", "washington", "illinois", "ohio", "georgia"}


def heuristic_interpretation(raw: str, qa_log: list[dict]) -> RequestInterpretation:
    text = " ".join([raw] + [qa["answer"] for qa in qa_log])
    parts = [p.strip() for p in re.split(r",| in ", raw, maxsplit=1) if p.strip()]
    role = parts[0] if parts else None
    location = parts[1] if len(parts) > 1 else None
    low_loc = (location or "").lower()
    cc = next((c for k, c in _CITY_COUNTRY.items() if k in text.lower()), None)
    role_specific = bool(role) and role.lower() not in _GENERIC_ROLES
    loc_specific = bool(location) and (low_loc not in _US_STATES or bool(qa_log))
    clear = role_specific and loc_specific and bool(cc)
    questions = []
    if not role_specific:
        questions.append(f"Which kind of {role or 'role'} do you mean (e.g. the discipline or specialism)?")
    if not location:
        questions.append("Which city or region should I research?")
    elif not loc_specific:
        questions.append(f"Should I cover all of {location}, or a specific city?")
    return RequestInterpretation(
        role=role, role_is_specific=role_specific, location=location,
        location_scope="state_or_region" if low_loc in _US_STATES else "city" if location else "unknown",
        location_is_specific=loc_specific, country_code=cc, is_clear=clear,
        questions=[] if clear else questions,
        assumptions_if_unanswered=[f"Searching for '{role}' as written."] if role else [],
    )


def heuristic_plan(request: dict, target: int) -> SearchPlan:
    role = request.get("role") or "jobs"
    variants = [role]
    if request.get("seniority"):
        variants.insert(0, f"{request['seniority']} {role}")
    where = (request.get("location") or "").split(",")[0].strip()
    return SearchPlan(
        title_variants=variants, where=where,
        country_code=normalise_country(request.get("country_code")) or "us",
        max_days_old=30, target_postings=target, rationale="Fallback plan built from the request text.",
    )


def heuristic_broaden(plan: SearchPlan, attempt: int) -> SearchPlan:
    """Attempt 1: drop seniority words + widen to the region/state. Attempt 2: whole country, 90 days."""
    core = [re.sub(r"\b(senior|sr|junior|jr|lead|principal|staff)\b\.?", "", v, flags=re.I).strip() for v in plan.title_variants]
    variants = list(dict.fromkeys([*plan.title_variants, *[c for c in core if c]]))
    if attempt == 1:
        where_parts = [p.strip() for p in plan.where.split(",") if p.strip()]
        where = where_parts[-1] if len(where_parts) > 1 else plan.where
        days = max(plan.max_days_old, 60)
        note = "Fallback broadening: dropped seniority words, widened location, extended to 60 days."
    else:
        where, days = "", 90
        note = "Fallback broadening: searched the whole country over 90 days."
    return SearchPlan(
        title_variants=variants, where=where, country_code=plan.country_code,
        max_days_old=days, target_postings=plan.target_postings, rationale=note,
    )


def heuristic_outlook(analysis: dict) -> tuple[str, str]:
    n = analysis.get("n_relevant", 0)
    d = analysis.get("demand", {})
    fresh = d.get("within_14_days", 0)
    if n < 10:
        return "Hard to fill", f"Only {n} relevant postings were found, which points to a niche or thin market."
    if n >= 50 and fresh / max(n, 1) >= 0.4:
        return "Competitive", f"{n} relevant postings from {d.get('distinct_employers', 0)} employers, many published recently."
    return "Favourable", f"{n} relevant postings with no sign of intense competition between employers."


def heuristic_narrative(analysis: dict, role: str, location: str) -> BriefNarrative:
    facts = analysis.get("facts", [])
    pick = [f for f in facts if f["id"] in {"demand_volume", "demand_employers", "pay_range", "pay_disclosure", "skill_1", "skill_2", "skill_3"}]
    titles = analysis.get("top_titles") or [{"title": role}]
    skills = [s["name"] for s in analysis.get("skills", [])[:5]]
    outlook, reason = heuristic_outlook(analysis)
    first = next((f["statement"] for f in facts if f["id"] == "demand_volume"), "")
    pay = next((f["statement"] for f in facts if f["id"] == "pay_range"), "Too few postings disclose pay to give a reliable range.")
    return BriefNarrative(
        summary=f"Market snapshot for {role} in {location}. {first} {pay}".strip(),
        insights=[InsightChoice(fact_id=f["id"], statement=f["statement"]) for f in pick],
        suggested_title=titles[0]["title"], title_rationale="Most common title among the analysed postings.",
        lead_skills=skills, outlook=outlook, outlook_reason=reason,
    )
