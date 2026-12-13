"""Render a MarketBrief (as dict) to readable Markdown."""

from __future__ import annotations


def _money(v, cur):
    return f"{cur} {v:,.0f}" if v is not None else "n/a"


def render_markdown(b: dict) -> str:
    rec, out, notes = b["recommendations"], b["hiring_outlook"], b["run_notes"]
    lines = [
        f"# Talent market brief: {b['role']}, {b['location']}",
        f"_Generated {b['generated_at']} from {notes['postings_relevant']} relevant job postings (Adzuna)._",
        "",
        "## Summary",
        b["summary"],
        "",
        f"## Hiring outlook: **{out['rating']}**",
        out["reason"],
        "",
        "## Insights",
        "| # | Finding | Confidence | Postings |",
        "|---|---|---|---|",
    ]
    for i, ins in enumerate(b["insights"], 1):
        lines.append(f"| {i} | {ins['statement'].replace('|', '/')} | {ins['confidence']} | {ins['postings_count']} |")
    ev = [(i, e) for i, ins in enumerate(b["insights"], 1) for e in ins.get("evidence", []) if e.get("url")]
    if ev:
        lines += ["", "<details><summary>Evidence (sample postings behind each insight)</summary>", ""]
        for i, e in ev:
            lines.append(f"- [{i}] [{e['title']} — {e['company']}]({e['url']})")
        lines += ["", "</details>"]

    lines += ["", "## Recommendations", f"- **Suggested job title:** {rec['suggested_title']} — {rec['title_rationale']}"]
    band = rec.get("salary_band")
    if band:
        lines.append(
            f"- **Salary band (annual):** {_money(band['low'], band['currency'])} – {_money(band['high'], band['currency'])}"
            f" (median {_money(band['median'], band['currency'])}, from {band['based_on_postings']} postings)"
        )
    if rec.get("salary_note"):
        lines.append(f"- **Pay note:** {rec['salary_note']}")
    if rec.get("lead_skills"):
        lines.append(f"- **Lead the job description with:** {', '.join(rec['lead_skills'])}")

    lines += ["", "## Run notes"]
    if notes["questions_asked"]:
        lines.append("**Clarifying questions**")
        for qa in notes["questions_asked"]:
            lines.append(f"- (round {qa['round']}) {qa['question']} → _{qa['answer']}_")
    else:
        lines.append("- No clarifying questions were needed.")
    lines += [
        "",
        f"**Postings:** {notes['postings_fetched']} fetched → {notes['postings_after_dedupe']} after de-duplication → "
        f"{notes['postings_analysed']} analysed → {notes['postings_relevant']} judged relevant.",
        "",
        "**Searches**",
    ]
    for a in notes["search_attempts"]:
        lines.append(
            f"- Attempt {a['attempt']}: {', '.join(a['title_variants'])} | where: {a['where'] or '(whole country)'} "
            f"({a['country_code'].upper()}) | last {a['max_days_old']} days | {a['api_calls']} API calls, "
            f"{a['new_unique_postings']} new unique postings"
        )
    for title, key in (("Assumptions", "assumptions"), ("Data caveats", "data_caveats"), ("Errors handled", "errors")):
        if notes.get(key):
            lines += ["", f"**{title}**", *[f"- {x}" for x in notes[key]]]
    return "\n".join(lines) + "\n"
