# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Customer success managers (CSMs) at Joveo**, who today answer a client's hiring questions by
  hand: how competitive is this role here, what should we pay, which skills should the job ad lead
  with. They need a brief they can hand to a client.
- **Joveo interviewers**, who watch the author run the agent live on a role and location they pick
  on the spot, and judge the agent's decisions (clarifying pause, broadening, evidence) as it
  works.

## Product Purpose

Talent Market Scout turns a hiring request ("Data Analyst, Bangalore") into an evidence-backed
talent market brief in minutes. It covers posting volume and freshness, pay (median and middle 50%,
one currency, annual), most-requested skills, top employers, and a hiring outlook (Favourable /
Competitive / Hard to fill) with confidence tags. Success: a CSM would forward the brief to a
client as-is, and an interviewer can follow every decision the agent made.

## Positioning

Every number traces back to real job postings. Statistics are computed in code from fetched Adzuna
postings, not written by the model. Each insight carries its supporting posting count, a
confidence tag and links to sample postings. The agent asks when a request is ambiguous instead of
guessing, and says when evidence is thin.

## Operating Context

- Web app: a request box, a live run log with up to two human-in-the-loop pauses (clarifying
  questions; optional search-plan review), and the finished brief.
- The brief exports as Markdown and JSON.
- Used on a laptop during a screen-shared interview and at a CSM's desk.
- Runs take roughly 30–90 seconds, during which progress streams node by node.

## Capabilities and Constraints

- Backend: LangGraph + FastAPI streaming NDJSON. Frontend: Vite + React + TypeScript, plain CSS.
- Data: Adzuna (19 countries), LLM: Groq. Pauses resume on the same thread.
- Brief fields: summary, insights (statement, confidence, postings count, evidence), recommendations
  (suggested title, salary band, lead skills), hiring outlook with reason, run notes (questions and
  answers, posting funnel, searches, assumptions, caveats, errors).
- Remembers per-profile preferences (explicit currency, country).

## Brand Commitments

- Professional, premium B2B SaaS feel (user's words: "keep things professional and on a premium
  saas side"). Not the "AI-native" look: no warm cream/sand grounds, no moss or novelty accents,
  no decorative mono eyebrows.
- Simple fonts (user's words: "use simple fonts").
- The previous Geist + sand/moss UI was rejected as generic, cramped, confusing and hard to read.

## Evidence on Hand

- Real postings arrive only at runtime from Adzuna. Offline development uses clearly synthetic
  fakes (`backend/scripts/dev_fake_server.py`); their numbers must never be presented as real.
- No customers, testimonials or benchmarks exist; none may be invented.

## Product Principles

1. Evidence before prose: numbers, support counts and sources are always visible next to claims.
2. The brief is the deliverable; the run log explains how it was made.
3. Honest uncertainty: thin evidence, assumptions and errors are stated, not hidden.
4. A pause should feel like a colleague asking one good question, not a form.

## Accessibility & Inclusion

WCAG 2.1 AA contrast; confidence and outlook never rely on colour alone; keyboard-operable pauses.
