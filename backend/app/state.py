"""Typed graph state.

Values are plain JSON-friendly dicts/lists (Pydantic models are ``model_dump()``-ed
before being written) so checkpoints serialise cleanly and the API can return the
state as-is. Fields annotated with ``operator.add`` are *append-only* channels:
nodes return only the new items and LangGraph concatenates them. That matters for
``batch_results``, which several parallel ``analyse_batch`` tasks write to at once.
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict


class ScoutState(TypedDict, total=False):
    # ---- Input --------------------------------------------------------------------
    raw_request: str              # The hiring request exactly as the user typed it.
    user_id: str                  # Key for long-term preferences in the Store.
    require_plan_approval: bool   # If True, pause a second time so the user can approve/edit the plan.

    # ---- Intake & clarification (HITL #1) -------------------------------------------
    preferences: dict[str, Any]   # Saved preferences loaded from the Store at intake (e.g. currency).
    request: dict[str, Any]       # Latest RequestInterpretation (role, location, country, seniority...).
    needs_clarification: bool     # Router flag set by interpret_request.
    pending_questions: list[str]  # The 1-3 questions to show at the next pause.
    clarify_rounds: int           # How many times we've paused to ask (capped by settings).
    qa_log: Annotated[list[dict], operator.add]  # [{round, question, answer}] for run notes.

    # ---- Planning (HITL #2, optional) ----------------------------------------------
    search_plan: dict[str, Any]   # Current SearchPlan (gets rewritten by broaden_search).

    # ---- Fetching -------------------------------------------------------------------
    postings: list[dict]          # Deduplicated postings accumulated across attempts (overwritten each fetch).
    relevant_count: int           # Postings passing the cheap title-relevance pre-filter.
    fetch_attempts: int           # Number of fetch rounds run so far (1 = initial search).
    broaden_attempts: int         # Number of broadening retries used (max 2).
    raw_fetched: int              # Total postings returned by the API before dedupe.
    adzuna_total: int             # Largest 'total matching ads' count the API reported (market-size signal).
    search_attempts: Annotated[list[dict], operator.add]  # One SearchAttempt per fetch round.
    fatal_fetch_error: str | None # Set when retrying cannot help (bad credentials, unsupported country).

    # ---- Analysis (fan-out / fan-in) ------------------------------------------------
    batch_results: Annotated[list[dict], operator.add]  # Per-batch LLM extractions, merged by reducer.
    analysis: dict[str, Any]      # Deterministic stats + "facts" computed from postings & extractions.

    # ---- Output ---------------------------------------------------------------------
    brief: dict[str, Any]         # Final MarketBrief as JSON.
    brief_markdown: str           # Same brief rendered as Markdown.

    # ---- Bookkeeping ----------------------------------------------------------------
    assumptions: Annotated[list[str], operator.add]  # Every assumption the agent made, for run notes.
    errors: Annotated[list[str], operator.add]       # Non-fatal problems (API errors, LLM fallbacks).
    models_used: Annotated[list[str], operator.add]  # Which LLM answered each structured call.


class BatchTask(TypedDict):
    """Private input for one parallel ``analyse_batch`` task, delivered via ``Send``."""

    batch_id: int
    role: str
    postings: list[dict]
