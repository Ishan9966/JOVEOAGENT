# Talent Market Scout: write-up

## Architecture

The agent is one LangGraph `StateGraph` of ten nodes over a typed `ScoutState` (`backend/app/state.py`).
Each node does one job and returns only the keys it changes. State groups into **input** (raw
request, user id, approval flag), **clarification** (interpretation, pending questions, round
counter, append-only Q&A log), **plan**, **fetching** (deduplicated postings, relevant count,
attempt and retry counters, search history, fatal-error flag), **analysis** (append-only batch
results, computed stats) and **output**. Append-only fields use `operator.add` reducers. That is
what lets parallel `analyse_batch` tasks write results without overwriting each other. Services
(LLM, jobs client, settings) arrive through `runtime.context` rather than globals, so the whole
graph runs in tests against a fake LLM and a fake jobs API.

The core design choice is to **separate extraction from arithmetic**. The LLM does what it is good
at: interpreting a vague request, choosing title synonyms, deciding which searches to run, judging
whether "Sales Engineer" belongs in a civil-engineering analysis, and pulling skills out of text.
Python does every count, median, percentile and share, and sets every confidence tag. The output
is a list of *facts*, each with its number, support count and evidence postings. The writer model
only selects and phrases facts by id, and any sentence with a number not in its fact is replaced
by the computed wording. That is how "every number traces back to real postings" is enforced,
rather than hoped for.

Both required decisions are conditional edges. `route_after_interpret` decides clarify or skip.
`route_after_fetch` decides broaden or proceed, and returns either `"broaden_search"` or a list of
`Send("analyse_batch", batch)` objects, so the retry loop and the parallel fan-out sit on one
visible edge.

## Human-in-the-loop

**Pause 1: clarification.** `interpret_request` returns a structured `RequestInterpretation`
(role/location specificity, country, `is_clear`, 1–3 questions with concrete options). Deterministic
guards then make sure a missing role, a missing location or an uncovered country can never be
waved through. If the request is unclear, the router sends it to `ask_user`, which calls
`interrupt({questions})`. The run checkpoints (`InMemorySaver`, keyed by `thread_id`) and the API
returns the questions. Resuming with `Command(resume={"answers": [...]})` on the same thread
re-enters `ask_user`, which receives the answers, appends them to `qa_log` and loops back to
`interpret_request`. A vague answer earns one more targeted round. After two rounds the agent
proceeds and writes its assumptions into the brief.

A design detail that matters: on resume, LangGraph **re-executes the interrupted node from its
first line**. So the pause nodes do nothing before `interrupt()`. The questions are generated
upstream and read from state, which keeps the pause idempotent: no repeated LLM calls, no
questions changing under the user.

**Pause 2: plan review (optional).** With approval on, `review_plan` interrupts with the
`SearchPlan`. The user approves it or edits any field. Edits are validated through the Pydantic
schema, and an invalid edit keeps the original plan and is reported.

**Long-term memory.** A LangGraph `Store` (SQLite) keyed by user remembers an *explicitly
requested* currency and the last country, so the next run reports in the same currency, with FX
conversion flagged. I first saved the derived local currency too. Testing in the UI caught the
result: a Bangalore brief reported in USD because the previous run was Houston. Now only explicit
choices are remembered, and a test pins that down.

## Failure modes (honest)

- **Skills are undercounted.** Adzuna returns ~500-character description snippets, so a skill
  named only further down the posting is missed. Shares are lower bounds.
- **The outlook is a judgement, not a measurement.** Supply isn't observable from job ads. The
  rating reasons from volume, freshness, employer spread and specialisation, and says so. A
  plausible-sounding rating on thin data is the riskiest output, which is why thin evidence is
  labelled directional.
- **Relevance errors in both directions.** The title pre-filter can drop oddly-titled genuine
  roles ("Insights Associate" for Data Analyst). The 20B model sometimes keeps adjacent roles. The
  brief reports how many postings the model excluded, so a reviewer can tell.
- **Salary heuristics.** Inferring hourly vs annual from magnitude can misread edge cases, and
  Adzuna's own estimates are excluded, so disclosure in some markets (e.g. India) is low. The brief
  then gives no band rather than a weak one.
- **Duplicates across aggregators.** The same job re-posted with a slightly different title or
  employer name survives de-duplication and inflates employer counts.
- **Free-tier rate limits.** Parallel batches can hit Groq's tokens-per-minute cap. Calls retry
  with backoff, so runs slow down rather than fail. `MAX_CONCURRENCY` trades speed for headroom.

## What's next

1. **Full descriptions** for a sampled subset (where terms allow), to measure and correct the
   skill undercount.
2. **Supply signals.** Combine postings with a candidate-side source (profile counts, applicant
   ratios) so the outlook rests on supply vs demand, not demand alone.
3. **Durable runs.** A Postgres checkpointer so pauses survive restarts, plus streaming tokens
   from the writer.
4. **An evaluation set.** About 30 role/location pairs with hand-checked briefs to regression-test
   prompts, and score relevance-filter precision/recall and fact-faithfulness on every change.
5. **Time series.** Store each run's facts to show how pay and demand move month to month.
