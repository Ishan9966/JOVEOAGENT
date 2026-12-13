"""Deterministic fakes for the LLM and the jobs API, so the graph can be tested offline."""

from __future__ import annotations

import json
import re
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from langchain_core.messages import AIMessage, ToolMessage

from app.analysis.skills import extract_skills_from_text
from app.config import get_settings
from app.jobs_api import SUPPORTED_COUNTRIES, JobsAPIError, SearchResult
from app.llm import LLMError
from app.schemas import (
    BatchExtraction, BriefNarrative, InsightChoice, PostingExtraction, RequestInterpretation, SearchPlan,
)

SKILL_POOL = ["SQL", "Python", "Excel", "Power BI", "Tableau", "Postgres", "PostgreSQL", "AWS", "Statistics"]


def make_settings(**over):
    s = replace(get_settings(), groq_api_key="", adzuna_app_id="", adzuna_app_key="", store_path="")
    return replace(s, **over)


class FakeJobs:
    """Generates `per_query` synthetic postings per (what, where) with realistic messiness."""

    def __init__(self, per_query: int = 60, fail_kind: str | None = None, niche: bool = False,
                 niche_terms: tuple[str, ...] = ()):
        self.per_query = per_query
        self.fail_kind = fail_kind
        self.niche = niche
        self.niche_terms = niche_terms  # queries containing these behave as niche (dev server demo)
        self.calls: list[dict] = []

    def search(self, *, country, what, where="", page=1, max_days_old=30, results_per_page=50):
        self.calls.append(dict(country=country, what=what, where=where, page=page, max_days_old=max_days_old))
        if self.fail_kind:
            raise JobsAPIError(self.fail_kind, f"simulated {self.fail_kind}")
        n_total = self.per_query
        if self.niche or any(t in what.lower() for t in self.niche_terms):  # niche roles: very few results unless the search is broad
            n_total = 3 if where else 6
        start = (page - 1) * results_per_page
        n = max(0, min(results_per_page, n_total - start))
        now = datetime.now(timezone.utc)
        cur = SUPPORTED_COUNTRIES.get(country, "USD")
        out = []
        for i in range(start, start + n):
            k = hash((what, where, i)) % 1000
            hourly = i % 7 == 0
            disclosed = i % 3 != 0
            base = 30 + (k % 20) if hourly else (60_000 + 500 * (k % 80)) * (80 if cur == "INR" else 1)
            out.append({
                "id": f"{what}-{where}-{i}",
                "title": f"{['Senior ', '', 'Lead ', 'Junior '][i % 4]}{what.title()}",
                "company": f"Employer {i % 97}",
                "location": f"{where or 'Nationwide'}, {country.upper()}",
                "area": [],
                "description": f"We need {SKILL_POOL[i % len(SKILL_POOL)]} and {SKILL_POOL[(i + 3) % len(SKILL_POOL)]}."
                               + (" Pay is per hour." if hourly else ""),
                "created": (now - timedelta(days=i % 40)).isoformat(),
                "salary_min": base if disclosed else (55_000 if i % 6 == 0 else None),
                "salary_max": base * 1.1 if disclosed else (65_000 if i % 6 == 0 else None),
                "salary_is_predicted": (not disclosed) and i % 6 == 0,
                "contract_time": "full_time", "contract_type": "permanent" if i % 5 else "contract",
                "category": "IT Jobs", "url": f"https://example.com/{i}", "currency": cur, "source_query": what,
            })
        return SearchResult(total_count=n_total, postings=out)


def _between(text: str, start: str, end: str = "\n") -> str:
    i = text.find(start)
    if i < 0:
        return ""
    j = text.find(end, i + len(start))
    return text[i + len(start): j if j >= 0 else None].strip()


class FakeLLM:
    """Rule-based stand-in for the model. `fail` makes every structured call raise."""

    def __init__(self, fail: bool = False, tool_calls: bool = True, pages: int = 1):
        self.fail = fail
        self.pages = pages
        self.tool_calls = tool_calls
        self.structured_calls: list[str] = []

    def structured(self, schema, system, user):
        self.structured_calls.append(schema.__name__)
        if self.fail:
            raise LLMError("simulated malformed output")
        return getattr(self, f"_{schema.__name__}")(user), "fake-model"

    # -- schema handlers ---------------------------------------------------------
    def _RequestInterpretation(self, user):
        req = _between(user, "Hiring request:")
        answers = re.findall(r"\nA: (.*)", user)
        role, _, loc = req.partition(",")
        role, loc = role.strip(), loc.strip()
        if "engineer" == role.lower():
            ans = " ".join(answers).lower()
            if not answers:
                return RequestInterpretation(
                    role="Engineer", role_is_specific=False, location=loc, location_scope="state_or_region",
                    location_is_specific=False, country_code="us", is_clear=False,
                    questions=["Which kind of engineer: software, civil, mechanical or electrical?",
                               "Should I cover all of Texas, or a specific city such as Austin, Houston or Dallas?"],
                    assumptions_if_unanswered=["Software engineer", "All of Texas"])
            if "not sure" in ans:
                return RequestInterpretation(
                    role="Engineer", role_is_specific=False, location=loc, location_scope="state_or_region",
                    location_is_specific=False, country_code="us", is_clear=False,
                    questions=["Which discipline: software, civil, mechanical or electrical?"],
                    assumptions_if_unanswered=["Software engineer as the most common reading"])
            disc = "Civil Engineer" if "civil" in ans else "Software Engineer"
            city = "Houston, Texas" if "houston" in ans else "Texas"
            return RequestInterpretation(
                role=disc, role_is_specific=True, location=city, location_scope="city", location_is_specific=True,
                country_code="us", is_clear=True, assumptions=["Interpreted from clarification answers."])
        cc = "in" if any(c in loc.lower() for c in ("bangalore", "pune")) else "us"
        currency = "USD" if "usd" in req.lower() else None
        loc = loc.split(",")[0].strip()
        return RequestInterpretation(
            currency=currency,
            role=role or None, role_is_specific=bool(role), location=loc or None, location_scope="city",
            location_is_specific=bool(loc), country_code=cc, is_clear=bool(role and loc),
            questions=[] if role and loc else ["Which city?"])

    def _SearchPlan(self, user):
        data = json.JSONDecoder().raw_decode(user[user.find("{"):])[0] if "{" in user else {}
        if "Previous plan" in user:  # broaden
            prev = data
            return SearchPlan(title_variants=prev["title_variants"] + ["related role"], where="",
                              country_code=prev["country_code"], max_days_old=90, rationale="whole country, 90 days")
        role = data.get("role") or "jobs"
        loc = (data.get("location") or "").split(",")[0]
        return SearchPlan(title_variants=[role.lower(), f"{role.lower()} specialist"], where=loc,
                          country_code=data.get("country_code") or "us", max_days_old=30, target_postings=150)

    def _BatchExtraction(self, user):
        items = []
        for lid, body in re.findall(r"\[(p\d+)\] (.*?)(?=\n\n\[p\d+\]|\Z)", user, flags=re.S):
            items.append(PostingExtraction(posting_id=lid, relevant="specialist" not in body.lower(),
                                           skills=extract_skills_from_text(body) + (["Postgres"] if "PostgreSQL" in body else []),
                                           seniority="senior" if body.startswith("Senior") else "mid"))
        return BatchExtraction(items=items)

    def _BriefNarrative(self, user):
        facts = json.loads(_between(user, "FACTS:\n", "\n\nTOP TITLES"))
        titles = json.loads(_between(user, "TOP TITLES:"))
        ins = [InsightChoice(fact_id=f["id"], statement=f["statement"]) for f in facts[:6]]
        if ins:  # one fabricated number, which the validator must reject
            ins[0] = InsightChoice(fact_id=ins[0].fact_id, statement="An invented 98765 postings were seen.")
        return BriefNarrative(
            summary="A healthy market with steady demand.", insights=ins,
            suggested_title=titles[0]["title"] if titles else "Role", title_rationale="Most common title.",
            lead_skills=["sql", "Postgres", "NotASkill"], outlook="Competitive", outlook_reason="Many employers are hiring.")

    # -- tool calling ------------------------------------------------------------
    def tool_step(self, messages, tools):
        if not self.tool_calls:
            raise LLMError("tool calling unavailable")
        if any(isinstance(m, ToolMessage) for m in messages):
            return AIMessage(content="Done.")
        plan = json.loads(messages[1].content[messages[1].content.find("{"): messages[1].content.rfind("}") + 1])
        calls = [{"name": "search_jobs", "id": f"c{i}-{pg}", "args": {
            "what": v, "country": plan["country_code"], "where": plan["where"], "page": pg,
            "max_days_old": plan["max_days_old"]}}
            for i, v in enumerate(plan["title_variants"]) for pg in range(1, self.pages + 1)]
        return AIMessage(content="", tool_calls=calls)
