<div align="center">

# Talent Market Scout

**A human-in-the-loop LangGraph agent that turns a one-line hiring request into an evidence-backed talent market brief.**

*"Engineer, Texas"* → asks what it needs to know → searches live job postings → computes pay, demand and skills → writes a brief where every number links back to real postings.

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1.3-1C3C3C?logo=langchain&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.168-009688?logo=fastapi&logoColor=white)
![React 19](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Tests](https://img.shields.io/badge/tests-18%20passing-2ea44f)

<img src="docs/images/demo.gif" alt="Demo: an ambiguous request pauses for clarifying questions, then a search-plan review, then produces a full market brief" width="900">

<sub>Recorded in demo mode (synthetic data, no API keys). Run it yourself with <code>make setup && make demo</code>.</sub>

<br>

<img src="docs/images/pipeline.svg" alt="Agent pipeline: Understand → Clarify (pause) → Plan (optional pause) → Search (broadens up to 2×) → Analyse (parallel batches) → Write" width="900">

</div>

---

## Contents

- [What it does](#what-it-does)
- [Quick start (2 minutes, no keys)](#quick-start)
- [Run it for real](#run-it-for-real)
- [Screenshots](#screenshots)
- [How it works](#how-it-works)
  - [System architecture](#system-architecture)
  - [The graph](#the-graph)
  - [Human-in-the-loop: pause and resume](#human-in-the-loop-pause-and-resume)
  - [Why the numbers can be trusted](#why-the-numbers-can-be-trusted)
  - [Robustness](#robustness)
- [Assessment requirements → where they live](#assessment-requirements--where-they-live)
- [Tests](#tests)
- [Configuration](#configuration)
- [API reference](#api-reference)
- [Project layout](#project-layout)
- [Troubleshooting](#troubleshooting)
- [Known limitations](#known-limitations)

---

## What it does

A recruiter or customer success manager types a role and a place. The agent:

1. **Understands** the request and decides whether it is specific enough to search.
2. **Asks** 1–3 targeted clarifying questions when it isn't (*"Software, civil, mechanical or electrical?"*). The run **pauses** with LangGraph `interrupt()` and **resumes** with your answers.
3. **Plans** the search (title variants, area, date window). Optionally pauses again so you can approve or edit the plan.
4. **Searches** live Adzuna job postings through a LangChain `@tool` the model calls itself, de-duplicates them, and **broadens the search up to twice** if there are too few.
5. **Analyses** postings in **parallel batches** (LangGraph `Send`), extracting relevance, skills and seniority.
6. **Computes** every statistic in Python (counts, median pay, middle 50%, skill shares, confidence) and **writes** a structured brief:

| Brief section | What's in it |
|---|---|
| Hiring outlook | **Favourable / Competitive / Hard to fill**, with the reasoning |
| Recommendations | Title to advertise, skills to lead the job description with, a salary band |
| Key figures | Relevant postings, median annual pay, pay disclosure rate, freshness |
| Insights | Each with a **High / Medium / Low** confidence tag, support count and sample postings |
| Skills & employers | Most-requested skills and top hiring employers |
| How this brief was made | Questions asked, searches run, assumptions, data caveats, models used |

Output is a Pydantic `MarketBrief`, exported as **JSON and Markdown**, from both the web UI and the CLI.

---

## Quick start

> **No API keys needed.** Demo mode runs the real graph, UI and pause/resume flow against a fake LLM and a fake jobs API. Everything is labelled *Synthetic demo data*.

**Prerequisites:** Python 3.11+ · Node 20+ · `make` (preinstalled on macOS/Linux)

```bash
unzip talent-market-scout.zip && cd talent-market-scout
make setup      # creates backend/.venv, installs Python + npm deps, creates .env
make demo       # builds the UI and serves everything at http://localhost:8000
```

Open **http://localhost:8000** and try the examples:

| Try | What you'll see |
|---|---|
| `Engineer, Texas` | Ambiguous → **clarifying pause** with one-tap answers → brief |
| `Engineer, Texas` + *Review the search plan* switch | Both pauses: questions, then an editable plan |
| `Underwater Welder, Austin` | Too few postings → **broadens the search** ("Attempt 2 of 3") |
| `Data Analyst, Bangalore` | Clear request → straight through, no pause |

Run `make help` to list every command.

---

## Run it for real

### 1. Get two free API keys

<details>
<summary><b>Groq</b> (LLM): about 1 minute</summary>

1. Sign in at [console.groq.com](https://console.groq.com/).
2. Open **API Keys** → **Create API Key**.
3. Copy the key (starts with `gsk_`).

The default model is `openai/gpt-oss-20b`, with `llama-3.3-70b-versatile` as the fallback.
</details>

<details>
<summary><b>Adzuna</b> (job postings): about 2 minutes</summary>

1. Register at [developer.adzuna.com](https://developer.adzuna.com/).
2. Your dashboard shows an **Application ID** and an **Application Key**.

Adzuna covers 19 countries (US, UK, India, Canada, Australia, Germany, France and more).
</details>

### 2. Add them to `.env`

`make setup` already copied `.env.example` to `.env`. Fill in three lines:

```bash
GROQ_API_KEY=gsk_...
ADZUNA_APP_ID=...
ADZUNA_APP_KEY=...
```

`.env` is git-ignored and never leaves your machine.

### 3. Start it

**Option A: Web UI** (two terminals)

```bash
make api        # FastAPI on :8000
```

```bash
make web        # Vite dev server on http://localhost:5173 (proxies /api to :8000)
```

Or as a single process: `make build && make api`, then open http://localhost:8000.

**Option B: CLI**

```bash
cd backend
.venv/bin/python -m app.cli "Data Analyst, Bangalore"                    # pauses interactively if needed
.venv/bin/python -m app.cli "Engineer, Texas" --approve-plan             # also review the plan
.venv/bin/python -m app.cli "Engineer, Texas" --answer "Software|Austin" --out ../samples/02_engineer_texas
```

`--answer` scripts one round of answers (`|` separates answers to that round's questions), so runs are reproducible. `--out` writes `brief.json`, `brief.md` and `transcript.json`.

---

## Screenshots

| Clarifying pause | Search-plan review |
|---|---|
| <img src="docs/images/clarify.png" alt="Clarifying questions with one-tap answers; the run panel shows Clarify paused" width="440"> | <img src="docs/images/plan-review.png" alt="Editable search plan awaiting approval" width="440"> |
| **The brief** | **Insights with evidence** |
| <img src="docs/images/brief.png" alt="Brief: hiring outlook, recommendations, salary band, key figures" width="440"> | <img src="docs/images/brief-insights.png" alt="Insights with confidence tags, skills and employers charts" width="440"> |
| **Broadening a niche search** | **Dark mode** |
| <img src="docs/images/broaden.png" alt="Search step shows Attempt 2 of 3 and the activity log shows the broadening" width="440"> | <img src="docs/images/brief-dark.png" alt="The brief in dark mode" width="440"> |

<details>
<summary>More: methodology, new-brief screen, mobile</summary>

| How this brief was made | New brief | Mobile |
|---|---|---|
| <img src="docs/images/brief-method.png" alt="Methodology section: funnel, questions, searches, assumptions, caveats" width="360"> | <img src="docs/images/composer.png" alt="New brief composer with examples" width="360"> | <img src="docs/images/mobile.png" alt="Mobile layout" width="180"> |

</details>

<sub>Screenshots use demo mode's synthetic data, so names like "Employer 0" are placeholders.</sub>

---

## How it works

### System architecture

```mermaid
flowchart LR
  subgraph Client
    UI["React UI<br/>(Vite)"]
    CLI["CLI<br/>app.cli"]
  end

  subgraph Backend["FastAPI backend"]
    API["api.py<br/>NDJSON streaming"]
    SVC["service.py<br/>run / resume"]
    G["LangGraph StateGraph<br/>graph.py + nodes.py"]
    CP[("InMemorySaver<br/>checkpointer")]
    ST[("SQLite Store<br/>preferences")]
    AN["analysis/<br/>salary · skills · stats"]
  end

  subgraph External
    GROQ["Groq LLM<br/>gpt-oss-20b → llama-3.3-70b fallback"]
    ADZ["Adzuna Jobs API"]
  end

  UI -- "POST /api/runs<br/>POST /resume" --> API
  CLI --> SVC
  API --> SVC --> G
  G <--> CP
  G <--> ST
  G --> AN
  G -- "structured output<br/>+ tool calls" --> GROQ
  G -- "@tool search_jobs" --> ADZ
```

The UI and CLI share `ScoutService`, which streams graph progress (`stream_mode="updates"`) and turns `interrupt()` payloads into *awaiting input* events. Services (LLM, jobs client, settings) are injected through LangGraph's `runtime.context`, never globals, which is why the whole graph runs in tests against fakes.

### The graph

```mermaid
graph TD
  START([start]) --> intake
  intake --> interpret_request
  interpret_request -. "unclear (max 2 rounds)" .-> ask_user["ask_user ⏸ interrupt()"]
  ask_user --> interpret_request
  interpret_request -. clear .-> plan_search
  plan_search -. "approval on" .-> review_plan["review_plan ⏸ interrupt()"]
  plan_search -. "approval off" .-> fetch_postings
  review_plan --> fetch_postings
  fetch_postings -. "too few & retries < 2" .-> broaden_search
  broaden_search --> fetch_postings
  fetch_postings -. "Send × N batches" .-> analyse_batch
  fetch_postings -. "no postings" .-> merge_analysis
  analyse_batch --> merge_analysis
  merge_analysis --> write_brief
  write_brief --> END([end])
```

| Node | Job | LLM call |
|---|---|---|
| `intake` | Normalise the request, load saved preferences from the Store, reset counters | – |
| `interpret_request` | Read request + Q&A → role, location, country, *is it clear?*, 1–3 questions | `RequestInterpretation` |
| `ask_user` | **Pause #1.** `interrupt({questions})`; on resume, append answers to `qa_log` | – |
| `plan_search` | Title variants, location, date window, target count | `SearchPlan` |
| `review_plan` | **Pause #2 (optional).** Approve, or edit any plan field (validated by Pydantic) | – |
| `fetch_postings` | Tool-calling loop: the model calls `search_jobs` within a budget; results de-duplicated and pre-filtered | tool calls |
| `broaden_search` | Wider titles, area or date range (at most 2 times) | `SearchPlan` |
| `analyse_batch` ×N | Parallel per-posting extraction: relevant?, skills, seniority | `BatchExtraction` |
| `merge_analysis` | Fan-in. All statistics and citable *facts* computed in Python | – |
| `write_brief` | Model picks and phrases facts, chooses title, outlook and lead skills | `BriefNarrative` |

The two routing decisions are conditional edges in `nodes.py`:

- **`route_after_interpret`** (clarify or skip): goes to `ask_user` while the request is unclear, capped at 2 rounds. A vague answer (*"not sure"*) earns one more targeted question; after that the agent proceeds and records its assumptions in the brief.
- **`route_after_fetch`** (enough postings?): goes to `broaden_search` while there are fewer than 25 relevant postings and fewer than 2 retries used. Otherwise it returns a list of `Send("analyse_batch", batch)`, so the retry loop and the parallel fan-out sit on one visible edge. Bad credentials skip retrying, since retrying can't help.

### Human-in-the-loop: pause and resume

```mermaid
sequenceDiagram
  autonumber
  actor U as User
  participant UI as Web UI
  participant API as FastAPI
  participant G as LangGraph
  participant CP as Checkpointer

  U->>UI: "Engineer, Texas"
  UI->>API: POST /api/runs
  API->>G: stream(request, thread_id)
  G->>G: interpret_request → unclear
  G->>CP: save state at ask_user
  G-->>API: interrupt({questions})
  API-->>UI: awaiting_input + questions
  UI-->>U: questions with one-tap answers
  U->>UI: "Software", "Austin"
  UI->>API: POST /api/runs/{thread_id}/resume
  API->>G: Command(resume=["Software", "Austin"])
  CP-->>G: restore state
  G->>G: ask_user → interpret_request → plan → search → analyse → write
  G-->>API: progress events…
  API-->>UI: complete + MarketBrief
```

One detail matters: on resume, LangGraph **re-runs the interrupted node from its first line**. So the pause nodes do no work before `interrupt()`. Questions are generated upstream and read from state, which keeps the pause idempotent: no repeated LLM calls, no questions changing under the user.

**Long-term memory:** a LangGraph `Store` (SQLite) remembers a user's *explicitly requested* currency and last country across runs (`memory.py`). Only explicit choices are saved; a test pins this down.

### Why the numbers can be trusted

```mermaid
flowchart LR
  P["Postings<br/>(Adzuna)"] --> X["LLM extracts<br/>relevance · skills · seniority"]
  X --> S["Python computes<br/>counts · median · IQR · shares<br/>confidence tags"]
  S --> F["Facts<br/>statement + number +<br/>support + evidence ids"]
  F --> W["Writer LLM<br/>picks facts by id,<br/>may reword"]
  W --> Gd{"Number guard:<br/>new number in text?"}
  Gd -- no --> B["Brief"]
  Gd -- yes --> R["Use computed<br/>wording instead"] --> B
```

The LLM never does arithmetic. `analysis/stats.py` builds facts; the writer can only select and phrase them. If its sentence contains a number that isn't in the fact, the computed wording is used (`uses_only_known_numbers`, tested with a fake model that invents a number).

- **Salary:** Adzuna's *predicted* salaries are excluded (estimates, not advertised pay). Hourly, daily and monthly figures are detected (text cue checked against magnitude) and annualised: hourly × 2080, daily × 230, monthly × 12. Implausible values are dropped. One currency, per year.
- **Skills:** counted once per posting, with spelling variants merged (Postgres, PostgreSQL and "postgre sql" all become PostgreSQL).
- **Confidence:** **High** ≥ 30 supporting postings, **Medium** 10–29, **Low** < 10. Capped at Medium when the whole sample is under 20 or skills came from the keyword fallback. Salary drops a level when the middle 50% is wider than 60% of the median, or more than 30% of values were converted from a non-annual period.

### Robustness

| Situation | Behaviour |
|---|---|
| > 200 postings | Batches of 30 fan out in parallel (`MAX_CONCURRENCY`); capped at 300, newest first, noted in the brief |
| Niche role / small area | Broadens up to twice, then continues with what it has and labels findings directional |
| Vague request or answer | 1–3 targeted questions, at most 2 rounds, then explicit assumptions |
| Hourly vs annual / missing pay | Normalised as above; disclosure share reported; no band if fewer than 5 disclose |
| Adzuna 429 / timeouts / 5xx | Client throttle + exponential backoff honouring `Retry-After`; errors go back to the model as tool results and into run notes |
| Bad Adzuna credentials | Fatal: no retries; a brief that says it has no data |
| Malformed LLM output | Validation error fed back for a retry → fallback model → deterministic fallback for that step |

---

## Assessment requirements → where they live

| Requirement | Implementation |
|---|---|
| Explicit `StateGraph` with typed state | [`graph.py`](backend/app/graph.py) `build_graph`, [`state.py`](backend/app/state.py) `ScoutState` |
| Clarifying questions with `interrupt()` + `Command(resume=…)` + checkpointer | [`nodes.py`](backend/app/nodes.py) `ask_user`, `InMemorySaver` in `graph.py`, resume in [`service.py`](backend/app/service.py) |
| Conditional edges for decisions | `route_after_interpret`, `route_after_plan`, `route_after_fetch` in `nodes.py` |
| Jobs API as a `@tool` bound to the model | [`tools.py`](backend/app/tools.py) `make_search_jobs_tool`, tool loop in `fetch_postings` |
| De-duplicate; broaden up to 2× | [`analysis/postings.py`](backend/app/analysis/postings.py), `broaden_search` |
| > 200 postings → batched analysis | `dispatch_batches` + `analyse_batch` (`Send` fan-out) |
| Demand, compensation (median + middle 50%), skills | [`analysis/stats.py`](backend/app/analysis/stats.py), [`salary.py`](backend/app/analysis/salary.py), [`skills.py`](backend/app/analysis/skills.py) |
| Pydantic brief (JSON + Markdown), confidence tags, outlook, run notes | [`schemas.py`](backend/app/schemas.py) `MarketBrief`, [`render.py`](backend/app/render.py) |
| ⭐ Web UI | [`frontend/`](frontend/src) (React 19 + Vite), handles both pauses |
| ⭐ Plan-approval pause | `review_plan` |
| ⭐ `Send` API | `route_after_fetch` → `Send("analyse_batch", …)` |
| ⭐ Retry / fallback model | [`llm.py`](backend/app/llm.py) `GroqLLM`, [`fallbacks.py`](backend/app/fallbacks.py) |
| ⭐ Memory `Store` | [`memory.py`](backend/app/memory.py) (SQLite) |
| Samples, write-up | [`samples/`](samples/), [`WRITEUP.md`](WRITEUP.md) |

---

## Tests

```bash
make test
```

18 offline tests run in about a second, using a fake LLM and a fake jobs API (no keys, no network). `make check` runs them plus frontend lint and build; `.github/workflows/ci.yml` runs the same on GitHub if you push the project there.

| Area | Tests |
|---|---|
| Graph paths | clear request goes straight through · ambiguous request pauses and resumes · vague answer asks again, then proceeds with assumptions · plan-approval edits |
| Search | niche role broadens at most twice and says so · > 200 postings batched in parallel |
| Failure handling | Adzuna auth failure doesn't crash · rate-limited API still returns a brief · LLM failure falls back to a deterministic pipeline |
| Memory | explicit currency remembered across runs |
| Analysis | skill variants merge and count once per posting · salary period detection · predicted salaries excluded, hourly annualised · dedupe · title pre-filter · confidence thresholds · number guard |
| HTTP | pause and resume over the streaming API |

---

## Configuration

All settings come from `.env` (see [`.env.example`](.env.example)).

| Variable | Default | Purpose |
|---|---|---|
| `GROQ_API_KEY` | – | **Required.** Groq key |
| `GROQ_MODEL` | `openai/gpt-oss-20b` | Primary model |
| `GROQ_FALLBACK_MODEL` | `llama-3.3-70b-versatile` | Used when the primary fails or returns malformed output twice |
| `ADZUNA_APP_ID` / `ADZUNA_APP_KEY` | – | **Required.** Adzuna credentials |
| `MIN_RELEVANT_POSTINGS` | `25` | Below this, the agent broadens the search |
| `TARGET_POSTINGS` | `150` | How many postings the plan aims for |
| `MAX_ANALYSE_POSTINGS` | `300` | Hard cap on postings sent to the LLM |
| `BATCH_SIZE` | `30` | Postings per analysis batch |
| `MAX_CONCURRENCY` | `3` | Parallel LLM calls during analysis |
| `ADZUNA_MIN_INTERVAL_S` | `1.2` | Client-side throttle between Adzuna calls |
| `STORE_PATH` | `backend/data/store.db` | SQLite file for remembered preferences |

---

## API reference

| Method | Path | Notes |
|---|---|---|
| `POST` | `/api/runs` | `{request, user_id, require_plan_approval}` → NDJSON stream of `progress` events, ending in `awaiting_input` or `complete` |
| `POST` | `/api/runs/{thread_id}/resume` | `{value}` → resumes with `Command(resume=value)` on the same thread |
| `GET` | `/api/runs/{thread_id}` | Current snapshot (pending interrupt or brief) |
| `GET` | `/api/preferences/{user_id}` | What the Store remembers |
| `GET` | `/api/graph` | Mermaid source of the compiled graph |
| `GET` | `/api/health` | Config problems, model, demo flag |

Resume values: clarification takes a list of answers (`["Software", "Austin"]`); plan review takes `{"action": "approve"}` or `{"action": "edit", "plan": {...}}`.

---

## Project layout

```
backend/
  app/
    graph.py          StateGraph wiring: nodes, edges, conditional routers
    state.py          Typed state, field by field
    nodes.py          Node functions and routers
    schemas.py        Pydantic schemas (LLM outputs + MarketBrief)
    prompts.py        System prompts, one per structured call
    tools.py          search_jobs @tool
    jobs_api.py       Adzuna client: throttle, retries, cache, normalisation
    llm.py            Groq wrapper: structured-output retries + fallback model
    fallbacks.py      Deterministic fallbacks per LLM step
    analysis/         postings.py · salary.py · skills.py · stats.py (all the numbers)
    memory.py         LangGraph Store (SQLite) for preferences
    render.py         MarketBrief → Markdown
    service.py        Streaming run/resume (shared by API + CLI)
    api.py, cli.py    Interfaces
  scripts/
    dev_fake_server.py  Demo mode: real graph + API on fakes
  tests/              18 offline tests + fakes
frontend/src/
  App.tsx, run.ts     App shell and run state (streamed events → stepper)
  components/         Composer, PauseForms, RunPanel, BriefView, charts, Sidebar
  styles/tokens.css   Design tokens (light + dark)
docs/
  design/             Product and design-system notes
  images/             README media
samples/              Sample runs (clear + ambiguous request)
WRITEUP.md            One-page write-up: architecture, HITL, failure modes, next steps
Makefile              setup · demo · api · web · test · check
```

---

## Troubleshooting

| Problem | Fix |
|---|---|
| UI shows "GROQ_API_KEY is not set" | Fill in `.env` at the repo root, then restart `make api` |
| `make demo` says the port is in use | Something is already on :8000. Stop it first |
| Brief has no salary band | Fewer than 5 postings disclosed pay (common in some markets, e.g. India). The brief says so |
| Run is slow | Free-tier rate limits: calls back off and retry. Lower `MAX_CONCURRENCY` or `TARGET_POSTINGS` |
| "Country not covered" | Adzuna covers 19 countries; pick a covered market |
| `python3 -m venv` fails | Install Python 3.11+ (`brew install python@3.12` or python.org) |

---

## Known limitations

- **Description snippets.** Adzuna returns about 500 characters per description, so skill shares are lower bounds.
- **Demand-side only.** The outlook reasons from posting volume, freshness, employer spread and specialisation. Candidate supply isn't observed, so it's a reasoned judgement, not a measurement.
- **Aggregator noise.** The same job re-posted with a different title can survive de-duplication and inflate counts slightly.
- **Salary heuristics.** Period detection by magnitude can misread edge cases; static FX rates are approximate.
- **In-memory checkpointer.** Paused runs survive while the API process is up, not across restarts. Preferences do persist.

See [WRITEUP.md](WRITEUP.md) for the design rationale, honest failure modes and what I'd build next.
