"""Turn postings + per-posting LLM extractions into statistics and citable "facts".

Every number that can appear in the brief is produced here, in Python, from the postings.
The writer LLM later chooses and phrases facts, but cannot change their numbers, support
counts or confidence tags.

Confidence thresholds (support = postings behind the finding):
  * High   -> support >= 30   (roughly where a median or a share stops jumping around)
  * Medium -> 10 <= support < 30
  * Low    -> support < 10    (one or two employers can dominate)
Adjustments: capped at Medium when the whole relevant sample is < 20 postings or skills came
from the keyword fallback; salary drops one level when the middle 50% spans more than 60% of
the median (mixed evidence) or when > 30% of pay values were converted from a non-annual period.
"""

from __future__ import annotations

import re
from collections import Counter
from datetime import datetime, timezone

from .postings import normalise_title
from .salary import SalaryStats, compute_salary_stats
from .skills import merge_skill_counts

LEVELS = ["Low", "Medium", "High"]


def confidence_for(
    support: int, sample_size: int, *, dispersion: float | None = None,
    inferred_share: float = 0.0, keyword_fallback: bool = False,
) -> str:
    level = 2 if support >= 30 else 1 if support >= 10 else 0
    if sample_size < 20 or keyword_fallback:
        level = min(level, 1)
    if dispersion is not None and dispersion > 0.6:
        level -= 1
    if inferred_share > 0.3:
        level -= 1
    return LEVELS[max(level, 0)]


def money(v: float | None, cur: str) -> str:
    if v is None:
        return "n/a"
    return f"{cur} {v:,.0f}"


def _age_days(created: str | None, now: datetime) -> float | None:
    if not created:
        return None
    try:
        dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return max((now - dt).total_seconds() / 86400, 0.0)


def _pct(part: int, whole: int) -> int:
    return round(100 * part / whole) if whole else 0


def _fact(fid, dimension, statement, support, confidence, evidence_ids):
    return {
        "id": fid, "dimension": dimension, "statement": statement, "support": support,
        "confidence": confidence, "evidence_ids": evidence_ids[:3],
    }


def build_analysis(
    postings: list[dict], extractions: list[dict], *, currency: str,
    adzuna_total: int, max_days_old: int, now: datetime | None = None,
) -> dict:
    """postings: analysed postings; extractions: [{posting_id, relevant, skills, seniority, method}]."""
    now = now or datetime.now(timezone.utc)
    ext_by_id = {e["posting_id"]: e for e in extractions}
    # A posting without an extraction (e.g. the model skipped it) is kept as relevant: it
    # already passed the title pre-filter.
    relevant = [p for p in postings if ext_by_id.get(p["id"], {}).get("relevant", True)]
    n = len(relevant)
    keyword_fallback = any(e.get("method") == "keyword" for e in extractions)

    # ---- demand ------------------------------------------------------------------
    ages = [(p, _age_days(p.get("created"), now)) for p in relevant]
    dated = [(p, a) for p, a in ages if a is not None]
    within = {d: sum(1 for _, a in dated if a <= d) for d in (7, 14, 30)}
    median_age = sorted(a for _, a in dated)[len(dated) // 2] if dated else None

    employers = Counter(p["company"] for p in relevant if p.get("company") and p["company"] != "Unknown employer")
    top_emp = employers.most_common(5)
    top5_share = _pct(sum(c for _, c in top_emp), n)

    titles = Counter(normalise_title(p["title"]) for p in relevant if p.get("title"))
    contract_time = Counter(p.get("contract_time") or "unspecified" for p in relevant)
    contract_type = Counter(p.get("contract_type") or "unspecified" for p in relevant)
    seniority = Counter(ext_by_id.get(p["id"], {}).get("seniority", "unknown") for p in relevant)

    # ---- compensation --------------------------------------------------------------
    sal: SalaryStats = compute_salary_stats(relevant, currency)

    # ---- skills --------------------------------------------------------------------
    skill_lists = [ext_by_id.get(p["id"], {}).get("skills", []) for p in relevant]
    skills = merge_skill_counts(skill_lists)
    skill_rows = [{"name": s, "count": c, "share": round(c / n, 3) if n else 0} for s, c in skills[:20]]

    def postings_with_skill(name: str) -> list[str]:
        from .skills import canonical_skill
        k = canonical_skill(name)[0]
        return [p["id"] for p, sl in zip(relevant, skill_lists) if k in {canonical_skill(s)[0] for s in sl}]

    # ---- facts ---------------------------------------------------------------------
    facts: list[dict] = []
    newest = [p["id"] for p, _ in sorted(dated, key=lambda x: x[1])]
    if n:
        total_txt = f" (Adzuna lists {adzuna_total:,} matching ads in the searched area)" if adzuna_total else ""
        facts.append(_fact(
            "demand_volume", "demand",
            f"{n} relevant postings from the last {max_days_old} days were analysed{total_txt}.",
            n, confidence_for(n, n), newest,
        ))
    if dated:
        facts.append(_fact(
            "demand_recency", "demand",
            f"{_pct(within[14], len(dated))}% of postings were published in the last 14 days "
            f"and {_pct(within[7], len(dated))}% in the last 7 days.",
            len(dated), confidence_for(len(dated), n), newest,
        ))
    if top_emp:
        emp_txt = ", ".join(f"{name} ({c})" for name, c in top_emp)
        emp_support = sum(c for _, c in top_emp)
        facts.append(_fact(
            "demand_employers", "demand",
            f"Top hiring employers: {emp_txt}; the top {len(top_emp)} account for {top5_share}% of postings.",
            emp_support, confidence_for(emp_support, n),
            [next(p["id"] for p in relevant if p["company"] == name) for name, _ in top_emp],
        ))
    if n:
        facts.append(_fact(
            "pay_disclosure", "compensation",
            f"{_pct(sal.n_disclosed, n)}% of postings disclose pay ({sal.n_disclosed} of {n}).",
            n, confidence_for(n, n), sal.disclosed_ids,
        ))
    if sal.n_disclosed:
        # share of pay values converted from hourly/daily/monthly: each conversion is an assumption
        inferred = sal.n_annualised_from_other_period / sal.n_disclosed
        mid_ids = sal.disclosed_ids  # already the supporting postings
        facts.append(_fact(
            "pay_range", "compensation",
            f"Median advertised pay is {money(sal.median, currency)} per year, with the middle 50% between "
            f"{money(sal.p25, currency)} and {money(sal.p75, currency)} (from {sal.n_disclosed} postings that disclose pay).",
            sal.n_disclosed,
            confidence_for(sal.n_disclosed, n, dispersion=sal.dispersion, inferred_share=inferred),
            mid_ids,
        ))
    for i, row in enumerate(skill_rows[:8]):
        facts.append(_fact(
            f"skill_{i + 1}", "skills",
            f"{row['name']} is requested in {row['count']} of {n} postings ({_pct(row['count'], n)}%).",
            row["count"], confidence_for(row["count"], n, keyword_fallback=keyword_fallback),
            postings_with_skill(row["name"]),
        ))
    known_sen = {k: v for k, v in seniority.items() if k != "unknown"}
    if known_sen:
        top_sen, top_c = max(known_sen.items(), key=lambda kv: kv[1])
        sen_support = sum(known_sen.values())
        facts.append(_fact(
            "seniority_mix", "other",
            f"Most postings with a clear level target {top_sen}-level candidates ({top_c} of {sen_support}).",
            sen_support, confidence_for(sen_support, n),
            [p["id"] for p in relevant if ext_by_id.get(p["id"], {}).get("seniority") == top_sen],
        ))
    ct = {k: v for k, v in contract_type.items() if k != "unspecified"}
    if ct:
        k, c = max(ct.items(), key=lambda kv: kv[1])
        facts.append(_fact(
            "contract_mix", "other",
            f"{_pct(c, sum(ct.values()))}% of postings that state a contract type are {k} ({c} of {sum(ct.values())}).",
            sum(ct.values()), confidence_for(sum(ct.values()), n),
            [p["id"] for p in relevant if p.get("contract_type") == k],
        ))

    return {
        "currency": currency,
        "n_analysed": len(postings),
        "n_relevant": n,
        "relevant_ids": [p["id"] for p in relevant],
        "adzuna_total_matching": adzuna_total,
        "demand": {
            "within_7_days": within[7], "within_14_days": within[14], "within_30_days": within[30],
            "median_age_days": round(median_age, 1) if median_age is not None else None,
            "top_employers": [{"name": k, "count": v} for k, v in top_emp],
            "top5_employer_share_pct": top5_share,
            "distinct_employers": len(employers),
            "contract_time": dict(contract_time), "contract_type": dict(contract_type),
        },
        "compensation": sal.to_dict(),
        "skills": skill_rows,
        "seniority": dict(seniority),
        "top_titles": [{"title": t, "count": c} for t, c in titles.most_common(8)],
        "skill_extraction": "keyword_fallback" if keyword_fallback else "llm",
        "facts": facts,
    }


_NUM_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")


def numbers_in(text: str) -> set[float]:
    out = set()
    for m in _NUM_RE.findall(text or ""):
        try:
            out.add(float(m.replace(",", "")))
        except ValueError:
            pass
    return out


def uses_only_known_numbers(text: str, allowed: set[float]) -> bool:
    """True if every number in text is in allowed (small integers <= 10 are always fine)."""
    return all(x in allowed or (x <= 10 and x == int(x)) for x in numbers_in(text))
