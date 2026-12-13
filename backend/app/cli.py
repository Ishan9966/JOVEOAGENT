"""Command-line runner.

Interactive:   python -m app.cli "Engineer, Texas"
Scripted:      python -m app.cli "Engineer, Texas" --answer "Civil|Houston" --out ../samples/02_engineer_texas
Plan approval: python -m app.cli "Data Analyst, Bangalore" --approve-plan

--answer may be repeated, one per clarification round; "|" separates answers to the
questions within a round. Scripted runs never block on input().
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .service import ScoutService


def _ask(questions: list[str], scripted: list[str] | None) -> list[str]:
    if scripted is not None:
        answers = (scripted + [""] * len(questions))[: len(questions)]
        for q, a in zip(questions, answers):
            print(f"  ? {q}\n  > {a}")
        return answers
    return [input(f"  ? {q}\n  > ").strip() for q in questions]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Talent Market Scout agent")
    ap.add_argument("request", help='Hiring request, e.g. "Data Analyst, Bangalore"')
    ap.add_argument("--user", default="default", help="User id for remembered preferences")
    ap.add_argument("--approve-plan", action="store_true", help="Pause to approve/edit the search plan")
    ap.add_argument("--answer", action="append", default=None, help='Scripted answers for one round, "|"-separated')
    ap.add_argument("--out", help="Directory to write brief.json, brief.md and transcript.json")
    args = ap.parse_args(argv)

    svc = ScoutService()
    if problems := svc.config_problems():
        print("Configuration problem: " + " ".join(problems) + " (copy .env.example to .env)", file=sys.stderr)
        return 2

    scripted_rounds = [a.split("|") for a in args.answer] if args.answer else None
    transcript: dict = {"request": args.request, "pauses": [], "progress": []}
    events = svc.start(args.request, args.user, args.approve_plan)
    final = None
    while True:
        for e in events:
            if e["event"] == "progress":
                print(f"• {e['message']}")
                transcript["progress"].append(e["message"])
            elif e["event"] in {"awaiting_input", "complete", "error", "unknown"}:
                final = e
        assert final is not None
        if final["event"] != "awaiting_input":
            break
        intr = final["interrupt"]
        if intr["type"] == "clarification":
            print(f"\n[paused] The agent needs clarification (round {intr['round']}):")
            scripted = scripted_rounds.pop(0) if scripted_rounds else ([] if scripted_rounds is not None else None)
            answers = _ask(intr["questions"], scripted)
            transcript["pauses"].append({"type": "clarification", "questions": intr["questions"], "answers": answers})
            value = {"answers": answers}
        else:
            print("\n[paused] Proposed search plan:\n" + json.dumps(intr["plan"], indent=2))
            if args.answer is None and sys.stdin.isatty():
                raw = input("Press Enter to approve, or type JSON edits (e.g. {\"max_days_old\": 14}): ").strip()
            else:
                raw = ""
            value = {"action": "edit", "plan": json.loads(raw)} if raw else {"action": "approve"}
            transcript["pauses"].append({"type": "plan_review", "plan": intr["plan"], "decision": value})
        print()
        events = svc.resume(final["thread_id"], value)
        final = None

    if final["event"] != "complete":
        print(f"Run ended without a brief: {final.get('message')}", file=sys.stderr)
        return 1
    print("\n" + final["markdown"])
    if args.out:
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "brief.json").write_text(json.dumps(final["brief"], indent=2, ensure_ascii=False))
        (out / "brief.md").write_text(final["markdown"])
        (out / "transcript.json").write_text(json.dumps(transcript, indent=2, ensure_ascii=False))
        print(f"Saved to {out}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
