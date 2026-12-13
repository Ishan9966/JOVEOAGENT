"""Pydantic schemas.

Two families live here:

* **LLM-facing schemas** — what the model must return via structured output
  (``RequestInterpretation``, ``SearchPlan``, ``BatchExtraction``, ``BriefNarrative``).
  They are deliberately small and flat so a 20B model fills them reliably.
* **Output schemas** — the final ``MarketBrief`` handed to a CSM. Numbers in it are
  computed in Python from the fetched postings, never typed by the model.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

Confidence = Literal["High", "Medium", "Low"]
OutlookRating = Literal["Favourable", "Competitive", "Hard to fill"]
LocationScope = Literal["city", "metro", "state_or_region", "country", "remote", "unknown"]
WorkMode = Literal["remote", "onsite", "hybrid", "any"]


# --------------------------------------------------------------------------------------
# LLM-facing schemas
# --------------------------------------------------------------------------------------


class RequestInterpretation(BaseModel):
    """The model's reading of the hiring request (plus any clarification answers)."""

    role: str | None = Field(None, description="Job role/title as the user means it, e.g. 'Software Engineer'. Null if missing.")
    role_is_specific: bool = Field(
        description="False if the role could mean very different jobs (e.g. 'Engineer', 'Manager', 'Analyst' alone)."
    )
    location: str | None = Field(None, description="Location as the user means it, e.g. 'Austin, Texas'. Null if missing.")
    location_scope: LocationScope = Field(description="Granularity of the location.")
    location_is_specific: bool = Field(
        description="False if the location is ambiguous (e.g. a state that could mean statewide or one city, or a city name shared by several places)."
    )
    country_code: str | None = Field(None, description="ISO-3166 alpha-2 code of the country, lowercase, e.g. 'us', 'in', 'gb'.")
    seniority: str | None = Field(None, description="e.g. 'junior', 'mid', 'senior', 'lead'. Null if not stated.")
    work_mode: WorkMode | None = Field(None, description="remote / onsite / hybrid if stated, else null.")
    currency: str | None = Field(None, description="ISO-4217 currency if the user stated one, else null.")
    is_clear: bool = Field(description="True only if role and location are both specific enough to search for.")
    questions: list[str] = Field(
        default_factory=list,
        description="1-3 short, targeted clarifying questions if is_clear is false; empty otherwise.",
    )
    assumptions_if_unanswered: list[str] = Field(
        default_factory=list,
        description="What you would assume for each open question if the user cannot answer.",
    )
    assumptions: list[str] = Field(
        default_factory=list,
        description="Interpretations you made that the user did not state explicitly (e.g. 'Treating Texas as the whole state because the answer was \"anywhere\"').",
    )

    @field_validator("questions")
    @classmethod
    def _max_three(cls, v: list[str]) -> list[str]:
        return [q.strip() for q in v if q and q.strip()][:3]

    @field_validator("country_code")
    @classmethod
    def _lower(cls, v: str | None) -> str | None:
        return v.strip().lower() if v else v

    @field_validator("currency")
    @classmethod
    def _upper(cls, v: str | None) -> str | None:
        return v.strip().upper() if v else v


class SearchPlan(BaseModel):
    """A concrete plan for querying the jobs API."""

    title_variants: list[str] = Field(
        description="2-5 job-title search strings that employers actually use for this role, most specific first."
    )
    where: str = Field(
        "",
        description="Location string for the jobs API (city, region or empty string for the whole country).",
    )
    country_code: str = Field(description="Adzuna country code, lowercase (e.g. 'us', 'in', 'gb').")
    max_days_old: int = Field(30, ge=1, le=365, description="Only postings newer than this many days.")
    target_postings: int = Field(150, ge=10, le=1000, description="How many unique postings to aim for.")
    rationale: str = Field("", description="One sentence on why these choices.")

    @field_validator("title_variants")
    @classmethod
    def _clean_variants(cls, v: list[str]) -> list[str]:
        seen: list[str] = []
        for t in v:
            t = (t or "").strip()
            if t and t.lower() not in {s.lower() for s in seen}:
                seen.append(t)
        if not seen:
            raise ValueError("at least one title variant is required")
        return seen[:6]

    @field_validator("country_code")
    @classmethod
    def _lower_cc(cls, v: str) -> str:
        return v.strip().lower()


class PostingExtraction(BaseModel):
    posting_id: str
    relevant: bool = Field(description="True if this posting is genuinely for the target role (not a different job that shares a word).")
    skills: list[str] = Field(
        default_factory=list,
        description="Concrete skills/tools/certifications explicitly asked for in this posting. Canonical names, no duplicates.",
    )
    seniority: Literal["intern", "junior", "mid", "senior", "lead", "unknown"] = "unknown"


class BatchExtraction(BaseModel):
    items: list[PostingExtraction]


class InsightChoice(BaseModel):
    fact_id: str = Field(description="id of the fact this insight is based on, copied exactly.")
    statement: str = Field(description="One-sentence insight for a client. Only use numbers that appear in that fact.")


class BriefNarrative(BaseModel):
    """The only free-text the model writes for the brief; every number comes from the facts."""

    summary: str = Field(description="2-3 sentences on the market for this role and location. Only use numbers from the facts.")
    insights: list[InsightChoice] = Field(description="4-7 of the most useful facts, rephrased for a client.")
    suggested_title: str = Field(description="Job title to advertise, chosen from the most common titles provided.")
    title_rationale: str = Field(description="One short sentence on why this title.")
    lead_skills: list[str] = Field(description="3-6 skills to lead the job description with, chosen from the skill facts.")
    outlook: OutlookRating
    outlook_reason: str = Field(description="One line justifying the outlook with the evidence.")


# --------------------------------------------------------------------------------------
# Output schemas (the market brief)
# --------------------------------------------------------------------------------------


class EvidenceRef(BaseModel):
    posting_id: str
    title: str
    company: str
    url: str | None = None


class Insight(BaseModel):
    dimension: Literal["demand", "compensation", "skills", "other"]
    statement: str
    confidence: Confidence
    postings_count: int = Field(description="Number of postings this finding is based on.")
    evidence: list[EvidenceRef] = Field(default_factory=list, description="Sample postings that support the finding.")


class SalaryBand(BaseModel):
    currency: str
    period: Literal["annual"] = "annual"
    low: float = Field(description="25th percentile of disclosed, annualised pay.")
    median: float
    high: float = Field(description="75th percentile of disclosed, annualised pay.")
    based_on_postings: int


class Recommendations(BaseModel):
    suggested_title: str
    title_rationale: str
    salary_band: SalaryBand | None = None
    salary_note: str = ""
    lead_skills: list[str]


class HiringOutlook(BaseModel):
    rating: OutlookRating
    reason: str


class QAPair(BaseModel):
    round: int
    question: str
    answer: str


class SearchAttempt(BaseModel):
    attempt: int
    title_variants: list[str]
    where: str
    country_code: str
    max_days_old: int
    api_calls: int
    new_unique_postings: int
    relevant_after_attempt: int
    note: str = ""


class RunNotes(BaseModel):
    questions_asked: list[QAPair] = Field(default_factory=list)
    postings_fetched: int = 0
    postings_after_dedupe: int = 0
    postings_relevant: int = 0
    postings_analysed: int = 0
    search_attempts: list[SearchAttempt] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    data_caveats: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    models_used: list[str] = Field(default_factory=list)


class MarketBrief(BaseModel):
    role: str
    location: str
    generated_at: str
    summary: str
    insights: list[Insight]
    recommendations: Recommendations
    hiring_outlook: HiringOutlook
    run_notes: RunNotes
    stats: dict = Field(default_factory=dict, description="The computed statistics every number above is drawn from.")
