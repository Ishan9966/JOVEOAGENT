# Talent Market Scout

*One-page technical write-up | Joveo assignment | December 2026*

Talent Market Scout turns a short hiring request into an evidence-backed market brief. It asks for missing context, searches live Adzuna postings, analyzes demand and pay, and returns a brief whose numeric claims link to supporting postings.

## Architecture

The application is a ten-node LangGraph `StateGraph` over a typed `ScoutState` (`backend/app/graph.py`, `backend/app/state.py`). Conditional edges route unclear requests to clarification and sparse searches through up to two broadening retries. Adzuna search is exposed as a LangChain `@tool` (`backend/app/tools.py`). The model interprets requests and extracts relevance and skills; deterministic guards catch missing role or location details. LangGraph `Send` fans postings into parallel analysis batches. Python computes counts, salary percentiles, skill shares, and confidence, keeping arithmetic out of the model. Pydantic schemas shape intermediate results and the final `MarketBrief`, returned as JSON and Markdown. Insights link to evidence postings (`backend/app/schemas.py`, `backend/app/render.py`).

## Human-in-the-loop

When a request lacks a specific role or location, the graph pauses with `interrupt()` and presents one to three targeted questions. The checkpointer stores the run by thread ID; the API resumes that same thread with `Command(resume=...)` (`backend/app/nodes.py`, `backend/app/service.py`). The graph can ask a second clarification round, then records unresolved assumptions. Pause nodes do no work before interrupting, so resume can safely re-enter them. Users can also enable a second pause to approve or edit the proposed search plan. Pydantic validation rejects invalid edits while keeping the original plan. The React UI handles both pauses.

## Failure modes

- Adzuna descriptions are short snippets, so skills mentioned later in a posting may be missed and skill shares can be low.
- Job-title filters can exclude unusual but relevant roles; model relevance checks can retain adjacent roles. The brief reports exclusions and links findings to postings.
- Job ads show demand, not candidate supply. Hiring outlook is therefore a reasoned, directional judgment, especially when the evidence is thin.
- Pay disclosure is uneven and annualization uses heuristics. The app lowers confidence for uncertain pay and omits a salary band when evidence is inadequate.
- Similar reposts can survive deduplication. Groq or Adzuna rate limits can slow a run; transient model errors retry, malformed output falls back to a second model and deterministic step fallbacks, and bad credentials skip futile search broadening.

## What's next

Use fuller descriptions for a sample of postings to measure skill undercount; add candidate-side supply signals; move run checkpoints and preferences to durable Postgres; build a hand-checked evaluation set for relevance precision and recall plus fact faithfulness; and store results for month-over-month trend comparisons.

## Submission checklist

### Minimum bar: 5 of 6 complete

- [x] LangGraph `StateGraph` with typed state schema
- [x] `interrupt()` and `Command(resume=...)` with a checkpointer
- [x] Conditional clarify/skip and enough-postings/retry routing, with at most two search retries
- [x] Jobs API exposed as a LangChain `@tool` bound to the model
- [x] Pydantic market brief returned as JSON and Markdown
- [ ] Two committed sample runs (one clear, one ambiguous). The `samples/` folder currently contains only its README.

### Good-to-have and stretch: implemented in code

- [x] Minimal web UI handles the clarification pause
- [x] Live application: [talent-market-scout-gamma.vercel.app](https://talent-market-scout-gamma.vercel.app)
- [x] Optional search-plan approval and edit pause
- [x] Parallel analysis with LangGraph `Send` for over 200 postings (up to 300 configured)
- [x] Retry and fallback model for malformed or failed LLM output
- [x] Long-term preference memory through LangGraph Store

**Deployment note:** SQLite-backed preference memory works on durable local storage. The current Vercel serverless deployment has no persistent shared store configured, so preferences may not survive instance restarts.
