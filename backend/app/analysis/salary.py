"""Salary normalisation: one currency, one period (annual), only disclosed pay.

Rules, in order:
1. Postings whose salary Adzuna *predicted* (``salary_is_predicted``) are not disclosed pay
   and are excluded.
2. A posting's value is the midpoint of min/max (or whichever one exists).
3. Pay period comes from explicit text ("per hour", "/month", "daily rate"...) if present,
   otherwise from magnitude, using per-currency thresholds (an "85" in USD is hourly; an
   "85,000" is annual).
4. Hourly x 2,080, daily x 230, weekly x 52, monthly x 12.
5. Annualised values outside a plausible per-currency range are dropped as inconsistent.
6. If the brief currency differs from the posting currency, a static FX table converts it
   (noted as an assumption in the brief).
"""

from __future__ import annotations

import re
import statistics
from dataclasses import dataclass, field

# Per-currency thresholds: (hourly_max, annual_floor, annual_ceiling)
# hourly_max: a value at or below this is read as hourly pay.
# annual_floor: an annual value below this is implausible for a full-time role; values
#               between hourly_max and annual_floor are read as monthly (or daily for GBP/EUR
#               contractor-style rates).
THRESHOLDS: dict[str, tuple[float, float, float]] = {
    "USD": (250, 15_000, 1_500_000),
    "GBP": (200, 10_000, 1_000_000),
    "EUR": (200, 10_000, 1_000_000),
    "CHF": (250, 20_000, 1_500_000),
    "CAD": (250, 15_000, 1_500_000),
    "AUD": (250, 20_000, 1_500_000),
    "NZD": (250, 20_000, 1_500_000),
    "SGD": (250, 15_000, 1_500_000),
    "INR": (3_000, 100_000, 50_000_000),
    "ZAR": (1_500, 60_000, 15_000_000),
    "BRL": (500, 15_000, 3_000_000),
    "MXN": (1_500, 60_000, 15_000_000),
    "PLN": (500, 25_000, 3_000_000),
}
PERIOD_MULTIPLIER = {"hour": 2080, "day": 230, "week": 52, "month": 12, "year": 1}

# Approximate rates to USD, used only when the user asks for a currency different from the
# postings' own. Deliberately static so results are reproducible; flagged in the brief.
FX_TO_USD = {
    "USD": 1.0, "GBP": 1.27, "EUR": 1.08, "CHF": 1.13, "CAD": 0.73, "AUD": 0.66, "NZD": 0.60,
    "SGD": 0.75, "INR": 0.012, "ZAR": 0.055, "BRL": 0.18, "MXN": 0.055, "PLN": 0.25,
}

_PERIOD_PATTERNS = [
    ("hour", re.compile(r"\b(per|an|a)\s+(hour|hr)\b|/\s*(hour|hr)\b|\bhourly\b|\bp/h\b", re.I)),
    ("day", re.compile(r"\b(per|a)\s+day\b|/\s*day\b|\bdaily rate\b|\bday rate\b|\bp/d\b", re.I)),
    ("week", re.compile(r"\b(per|a)\s+week\b|/\s*week\b|\bweekly (pay|salary|rate)\b", re.I)),
    ("month", re.compile(r"\b(per|a)\s+month\b|/\s*month\b|\bmonthly (pay|salary|stipend|rate)\b", re.I)),
    ("year", re.compile(r"\b(per|a)\s+(year|annum)\b|/\s*(year|yr|annum)\b|\bannual (salary|pay|base)\b|\bp\.a\.|\blpa\b|\bctc\b", re.I)),
]


def _magnitude_period(value: float, currency: str) -> str:
    hourly_max, annual_floor, _ = THRESHOLDS.get(currency, THRESHOLDS["USD"])
    if value <= hourly_max:
        return "hour"
    if value < annual_floor:
        if currency in {"GBP", "EUR", "CHF"} and value <= 2_000:
            return "day"
        return "month"
    return "year"


def detect_period(value: float, currency: str, text: str = "") -> tuple[str, str]:
    """Return (period, how) where how is 'text' or 'magnitude'.

    Text cues win only when they give a plausible annual figure; otherwise (e.g. the ad
    says "per hour" but the number is clearly already annual) magnitude decides.
    """
    _, floor, ceiling = THRESHOLDS.get(currency, THRESHOLDS["USD"])
    for period, pat in _PERIOD_PATTERNS:
        if pat.search(text or "") and floor <= value * PERIOD_MULTIPLIER[period] <= ceiling:
            return period, "text"
    return _magnitude_period(value, currency), "magnitude"


def convert_currency(amount: float, src: str, dst: str) -> float | None:
    if src == dst:
        return amount
    if src not in FX_TO_USD or dst not in FX_TO_USD:
        return None
    return amount * FX_TO_USD[src] / FX_TO_USD[dst]


@dataclass
class SalaryStats:
    currency: str
    n_postings: int
    n_disclosed: int = 0
    n_predicted_excluded: int = 0
    n_inconsistent_excluded: int = 0
    n_annualised_from_other_period: int = 0
    n_period_by_magnitude: int = 0
    converted_from: list[str] = field(default_factory=list)
    median: float | None = None
    p25: float | None = None
    p75: float | None = None
    minimum: float | None = None
    maximum: float | None = None
    disclosed_ids: list[str] = field(default_factory=list)

    @property
    def disclosure_share(self) -> float:
        return self.n_disclosed / self.n_postings if self.n_postings else 0.0

    @property
    def dispersion(self) -> float | None:
        """Interquartile range relative to the median (0.5 = IQR is half the median)."""
        if self.median and self.p25 is not None and self.p75 is not None:
            return (self.p75 - self.p25) / self.median
        return None

    def to_dict(self) -> dict:
        d = {k: v for k, v in self.__dict__.items()}
        d["disclosure_share"] = round(self.disclosure_share, 3)
        d["dispersion"] = round(self.dispersion, 3) if self.dispersion is not None else None
        return d


def annualise_posting(p: dict, target_currency: str) -> tuple[float | None, dict]:
    """Annual pay in target currency for one posting, or None. Second value explains why."""
    if p.get("salary_is_predicted"):
        return None, {"excluded": "predicted"}
    lo, hi = p.get("salary_min"), p.get("salary_max")
    vals = [float(v) for v in (lo, hi) if isinstance(v, (int, float)) and v > 0]
    if not vals:
        return None, {"excluded": "missing"}
    value = sum(vals) / len(vals)
    src = p.get("currency") or target_currency
    period, how = detect_period(value, src, f"{p.get('title', '')} {p.get('description', '')}")
    annual = value * PERIOD_MULTIPLIER[period]
    _, floor, ceiling = THRESHOLDS.get(src, THRESHOLDS["USD"])
    if not (floor <= annual <= ceiling):
        return None, {"excluded": "inconsistent", "period": period}
    converted = convert_currency(annual, src, target_currency)
    if converted is None:
        return None, {"excluded": "no_fx_rate"}
    return converted, {"period": period, "how": how, "src": src}


def _round(v: float) -> float:
    step = 1000 if v >= 20_000 else 100
    return float(round(v / step) * step)


def compute_salary_stats(postings: list[dict], target_currency: str) -> SalaryStats:
    st = SalaryStats(currency=target_currency, n_postings=len(postings))
    values: list[float] = []
    converted: set[str] = set()
    for p in postings:
        annual, info = annualise_posting(p, target_currency)
        if annual is None:
            if info.get("excluded") == "predicted":
                st.n_predicted_excluded += 1
            elif info.get("excluded") in {"inconsistent", "no_fx_rate"}:
                st.n_inconsistent_excluded += 1
            continue
        values.append(annual)
        st.disclosed_ids.append(p["id"])
        if info["period"] != "year":
            st.n_annualised_from_other_period += 1
        if info["how"] == "magnitude":
            st.n_period_by_magnitude += 1
        if info["src"] != target_currency:
            converted.add(info["src"])
    st.n_disclosed = len(values)
    st.converted_from = sorted(converted)
    if values:
        values.sort()
        st.median = _round(statistics.median(values))
        st.minimum, st.maximum = _round(values[0]), _round(values[-1])
        if len(values) >= 2:
            q = statistics.quantiles(values, n=4, method="inclusive")
            st.p25, st.p75 = _round(q[0]), _round(q[2])
        else:
            st.p25 = st.p75 = st.median
    return st
