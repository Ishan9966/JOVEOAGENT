"""Posting hygiene: de-duplication and a cheap title-relevance pre-filter.

The pre-filter only drives the "enough postings?" decision (it costs no LLM calls). The
authoritative relevance judgement is made later by the LLM, per posting, during analysis.
"""

from __future__ import annotations

import re

_SENIORITY_WORDS = {
    "senior", "sr", "junior", "jr", "lead", "principal", "staff", "entry", "level", "mid",
    "associate", "intern", "internship", "trainee", "graduate", "head", "chief", "i", "ii",
    "iii", "iv", "v", "1", "2", "3",
}
_STOP = {"the", "and", "of", "for", "with", "in", "a", "an", "to", "remote", "hybrid", "onsite", "on", "site", "job", "role"}


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9+#]+", (text or "").lower())


def _stem(tok: str) -> str:
    # 6-char prefix: engineer/engineering match; analyst/analytics do not.
    return tok[:6]


def core_stems(title: str) -> set[str]:
    return {_stem(t) for t in _tokens(title) if t not in _SENIORITY_WORDS and t not in _STOP}


def title_relevance(posting_title: str, variants: list[str]) -> float:
    """Best fraction of a variant's core words that appear in the posting title."""
    p = core_stems(posting_title)
    best = 0.0
    for v in variants:
        core = core_stems(v)
        if core:
            best = max(best, len(core & p) / len(core))
    return best


def is_title_relevant(posting_title: str, variants: list[str]) -> bool:
    # Variants of up to 3 core words need all of them; longer ones need three quarters.
    p = core_stems(posting_title)
    for v in variants:
        core = core_stems(v)
        if not core:
            continue
        need = 1.0 if len(core) <= 3 else 0.75
        if len(core & p) / len(core) >= need:
            return True
    return False


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def fingerprint(p: dict) -> str:
    """Same title + employer + location = same opening, even if listed twice."""
    city = (p.get("location") or "").split(",")[0]
    return f"{_norm(p.get('title'))}|{_norm(p.get('company'))}|{_norm(city)}"


def dedupe(existing: list[dict], incoming: list[dict]) -> tuple[list[dict], int]:
    """Merge incoming into existing, dropping duplicates by id and by fingerprint.

    Returns (merged, number_of_new_unique_postings).
    """
    by_id = {p["id"] for p in existing if p.get("id")}
    by_fp = {fingerprint(p) for p in existing}
    merged = list(existing)
    added = 0
    for p in incoming:
        pid, fp = p.get("id"), fingerprint(p)
        if (pid and pid in by_id) or fp in by_fp:
            continue
        merged.append(p)
        if pid:
            by_id.add(pid)
        by_fp.add(fp)
        added += 1
    return merged, added


def normalise_title(title: str) -> str:
    t = re.split(r"\s[-|–—]\s|\(|\[", title or "")[0]
    t = re.sub(r"\s+", " ", t).strip(" -,/")
    return t.title() if t.islower() or t.isupper() else t
