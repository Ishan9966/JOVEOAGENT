# Sample runs

Two runs that exercise both paths through the graph:

| Folder | Request | Path through the graph |
|---|---|---|
| `01_data_analyst_bangalore/` | "Data Analyst, Bangalore" | Clear request → no pause → straight through |
| `02_engineer_texas/` | "Engineer, Texas" | Ambiguous → **clarifying pause** → resumed with answers |

Each run writes three files:

| File | What it is |
|---|---|
| `brief.json` | The structured `MarketBrief` (Pydantic → JSON) |
| `brief.md` | The same brief rendered as Markdown |
| `transcript.json` | The request, every pause (questions asked + answers given, or plan review) and the node-by-node progress log |

Generate them against live Groq + Adzuna (needs a filled-in `.env`, see the main README):

```bash
cd backend
.venv/bin/python -m app.cli "Data Analyst, Bangalore" --out ../samples/01_data_analyst_bangalore
.venv/bin/python -m app.cli "Engineer, Texas" --answer "Software engineer|Austin" --out ../samples/02_engineer_texas
```

`--answer` scripts the answers for one clarification round (`|` separates answers to the questions
in that round), so the run is reproducible. Answers are matched to questions in the order the agent
asks them. Drop `--answer` to answer the questions interactively instead.

These are real-data runs only. Demo mode (`make demo`) uses synthetic data and is never saved here.
