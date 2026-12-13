"""Thin runtime around the compiled graph, shared by the API and the CLI.

``start`` and ``resume`` stream graph updates, yielding one progress event per node and a
final event that is either ``awaiting_input`` (an interrupt payload to show the user) or
``complete`` (the brief). The same thread_id is used for every resume, which is how the
checkpointer finds the paused run.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any, Iterator

from langgraph.types import Command

from .config import Settings, get_settings
from .graph import build_graph
from .jobs_api import AdzunaClient
from .llm import GroqLLM
from .memory import make_store
from .nodes import ScoutContext

log = logging.getLogger(__name__)


def describe_update(node: str, upd: dict | None) -> str:
    upd = upd or {}
    if node == "intake":
        prefs = upd.get("preferences") or {}
        return "Request received" + (f"; loaded saved preferences ({', '.join(prefs)})" if prefs else "")
    if node == "interpret_request":
        req = upd.get("request") or {}
        if upd.get("needs_clarification"):
            return f"Request is ambiguous; preparing {len(upd.get('pending_questions', []))} question(s)"
        return f"Interpreted as {req.get('role')} in {req.get('location')}"
    if node == "ask_user":
        return "Answers received; re-interpreting the request"
    if node == "plan_search":
        p = upd.get("search_plan") or {}
        return f"Planned searches: {', '.join(p.get('title_variants', []))} in {p.get('where') or 'whole country'}"
    if node == "review_plan":
        return "Search plan approved" + (" with edits" if upd.get("search_plan") else "")
    if node == "fetch_postings":
        a = (upd.get("search_attempts") or [{}])[-1]
        return (f"Fetched postings (attempt {upd.get('fetch_attempts')}, {a.get('api_calls', 0)} API calls): "
                f"{len(upd.get('postings', []))} unique, {upd.get('relevant_count', 0)} relevant")
    if node == "broaden_search":
        return f"Too few postings; broadening search (attempt {(upd.get('broaden_attempts') or 0) + 1} of 3)"
    if node == "analyse_batch":
        b = (upd.get("batch_results") or [{}])[0]
        return f"Analysed batch {b.get('batch_id', 0) + 1} ({len(b.get('items', []))} postings)"
    if node == "merge_analysis":
        a = upd.get("analysis") or {}
        return f"Merged batches: {a.get('n_relevant', 0)} relevant postings, statistics computed"
    if node == "write_brief":
        return "Market brief written"
    return node


class ScoutService:
    def __init__(self, settings: Settings | None = None, *, llm=None, jobs=None, store=None):
        self.settings = settings or get_settings()
        self.store = store if store is not None else make_store(self.settings.store_path)
        self.graph = build_graph(store=self.store)
        self._llm = llm
        self._jobs = jobs

    def config_problems(self) -> list[str]:
        problems = []
        if self._llm is None and not self.settings.has_llm:
            problems.append("GROQ_API_KEY is not set.")
        if self._jobs is None and not self.settings.has_jobs_api:
            problems.append("ADZUNA_APP_ID / ADZUNA_APP_KEY are not set.")
        return problems

    def _context(self) -> ScoutContext:
        llm = self._llm or GroqLLM(self.settings)
        jobs = self._jobs or AdzunaClient(
            self.settings.adzuna_app_id, self.settings.adzuna_app_key, self.settings.adzuna_base_url,
            min_interval_s=self.settings.adzuna_min_interval_s,
        )
        self._llm, self._jobs = llm, jobs
        return ScoutContext(llm=llm, jobs=jobs, settings=self.settings)

    def _cfg(self, thread_id: str) -> dict:
        return {"configurable": {"thread_id": thread_id}, "max_concurrency": self.settings.max_concurrency,
                "recursion_limit": 60}

    def _run(self, payload: Any, thread_id: str) -> Iterator[dict]:
        ctx = self._context()
        cfg = self._cfg(thread_id)
        try:
            for chunk in self.graph.stream(payload, cfg, context=ctx, stream_mode="updates"):
                for node, upd in chunk.items():
                    if node == "__interrupt__":
                        continue
                    yield {"event": "progress", "node": node, "message": describe_update(node, upd)}
        except Exception as e:  # noqa: BLE001 - surface any failure to the client instead of a 500
            log.exception("Run %s failed", thread_id)
            yield {"event": "error", "thread_id": thread_id, "message": f"{type(e).__name__}: {e}"}
            return
        yield self.snapshot(thread_id)

    def start(self, request: str, user_id: str = "default", require_plan_approval: bool = False) -> Iterator[dict]:
        thread_id = str(uuid.uuid4())
        yield {"event": "started", "thread_id": thread_id}
        yield from self._run(
            {"raw_request": request, "user_id": user_id, "require_plan_approval": require_plan_approval}, thread_id
        )

    def resume(self, thread_id: str, value: Any) -> Iterator[dict]:
        yield from self._run(Command(resume=value), thread_id)

    def snapshot(self, thread_id: str) -> dict:
        st = self.graph.get_state(self._cfg(thread_id))
        values = st.values or {}
        pending = [i.value for t in st.tasks for i in t.interrupts]
        base = {"thread_id": thread_id, "request": values.get("request"), "search_plan": values.get("search_plan")}
        if pending:
            return {**base, "event": "awaiting_input", "interrupt": pending[0]}
        if values.get("brief"):
            return {**base, "event": "complete", "brief": values["brief"], "markdown": values.get("brief_markdown", "")}
        return {**base, "event": "unknown", "message": "Run has no pending input and no brief."}

    def preferences(self, user_id: str) -> dict:
        from .memory import load_prefs
        return load_prefs(self.store, user_id)
