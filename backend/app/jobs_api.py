"""Adzuna jobs API client: throttling, retries with backoff, caching and normalisation.

Failures are raised as ``JobsAPIError`` with a ``kind`` so callers can decide whether
retrying makes sense (rate limits, timeouts) or not (bad credentials, bad country).
"""

from __future__ import annotations

import logging
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Protocol

import httpx

log = logging.getLogger(__name__)

# Countries Adzuna serves, with the currency its salary fields are reported in.
SUPPORTED_COUNTRIES: dict[str, str] = {
    "gb": "GBP", "us": "USD", "at": "EUR", "au": "AUD", "be": "EUR", "br": "BRL",
    "ca": "CAD", "ch": "CHF", "de": "EUR", "es": "EUR", "fr": "EUR", "in": "INR",
    "it": "EUR", "mx": "MXN", "nl": "EUR", "nz": "NZD", "pl": "PLN", "sg": "SGD",
    "za": "ZAR",
}
# Common aliases the LLM or a user might produce.
COUNTRY_ALIASES = {"uk": "gb", "usa": "us", "india": "in", "united states": "us", "united kingdom": "gb"}


def normalise_country(code: str | None) -> str | None:
    if not code:
        return None
    c = code.strip().lower()
    c = COUNTRY_ALIASES.get(c, c)
    return c if c in SUPPORTED_COUNTRIES else None


class JobsAPIError(Exception):
    """kind: config | auth | bad_request | rate_limit | timeout | server | network"""

    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind

    @property
    def retryable(self) -> bool:
        return self.kind in {"rate_limit", "timeout", "server", "network"}

    @property
    def fatal(self) -> bool:
        """Errors where no amount of broadening will help."""
        return self.kind in {"config", "auth"}


@dataclass
class SearchResult:
    total_count: int
    postings: list[dict] = field(default_factory=list)


class JobsClient(Protocol):
    def search(
        self, *, country: str, what: str, where: str = "", page: int = 1,
        max_days_old: int = 30, results_per_page: int = 50,
    ) -> SearchResult: ...


_TAG_RE = re.compile(r"<[^>]+>")


def _clean(text: str | None) -> str:
    return re.sub(r"\s+", " ", _TAG_RE.sub(" ", text or "")).strip()


def normalise_posting(raw: dict, currency: str, query: str) -> dict:
    """Map an Adzuna result to the flat posting dict the rest of the agent uses."""
    company = (raw.get("company") or {}).get("display_name") or "Unknown employer"
    location = raw.get("location") or {}
    return {
        "id": str(raw.get("id") or raw.get("adref") or ""),
        "title": _clean(raw.get("title")),
        "company": _clean(company),
        "location": _clean(location.get("display_name")),
        "area": location.get("area") or [],
        "description": _clean(raw.get("description")),
        "created": raw.get("created"),
        "salary_min": raw.get("salary_min"),
        "salary_max": raw.get("salary_max"),
        # Adzuna fills salary fields with its own *estimate* when the ad has none,
        # flagged by salary_is_predicted == "1". Those are not disclosed pay.
        "salary_is_predicted": str(raw.get("salary_is_predicted", "0")) == "1",
        "contract_time": raw.get("contract_time"),
        "contract_type": raw.get("contract_type"),
        "category": (raw.get("category") or {}).get("label"),
        "url": raw.get("redirect_url"),
        "currency": currency,
        "source_query": query,
    }


class AdzunaClient:
    def __init__(
        self, app_id: str, app_key: str, base_url: str = "https://api.adzuna.com/v1/api",
        *, min_interval_s: float = 1.2, timeout_s: float = 20.0, max_retries: int = 3,
        cache_ttl_s: float = 3600.0, http: httpx.Client | None = None,
    ):
        self.app_id = app_id
        self.app_key = app_key
        self.base_url = base_url.rstrip("/")
        self.min_interval_s = min_interval_s
        self.max_retries = max_retries
        self.cache_ttl_s = cache_ttl_s
        self._http = http or httpx.Client(timeout=timeout_s)
        self._lock = threading.Lock()
        self._last_call = 0.0
        self._cache: dict[tuple, tuple[float, SearchResult]] = {}

    # Free Adzuna keys allow roughly 25 calls/minute; a small client-side gap keeps
    # bursts (the LLM issuing several tool calls at once) under that.
    def _throttle(self) -> None:
        with self._lock:
            wait = self.min_interval_s - (time.monotonic() - self._last_call)
            if wait > 0:
                time.sleep(wait)
            self._last_call = time.monotonic()

    def search(
        self, *, country: str, what: str, where: str = "", page: int = 1,
        max_days_old: int = 30, results_per_page: int = 50,
    ) -> SearchResult:
        if not (self.app_id and self.app_key):
            raise JobsAPIError("config", "Adzuna credentials are missing (ADZUNA_APP_ID / ADZUNA_APP_KEY).")
        cc = normalise_country(country)
        if not cc:
            raise JobsAPIError("bad_request", f"Country '{country}' is not covered by Adzuna.")

        key = (cc, what.lower().strip(), (where or "").lower().strip(), page, max_days_old, results_per_page)
        hit = self._cache.get(key)
        if hit and time.monotonic() - hit[0] < self.cache_ttl_s:
            return hit[1]

        params = {
            "app_id": self.app_id,
            "app_key": self.app_key,
            "results_per_page": min(max(results_per_page, 1), 50),
            "what": what,
            "max_days_old": max_days_old,
            "content-type": "application/json",
        }
        if where:
            params["where"] = where
        url = f"{self.base_url}/jobs/{cc}/search/{max(page, 1)}"

        last_err: JobsAPIError | None = None
        for attempt in range(self.max_retries + 1):
            self._throttle()
            resp: httpx.Response | None = None
            try:
                resp = self._http.get(url, params=params)
            except httpx.TimeoutException:
                last_err = JobsAPIError("timeout", "Adzuna request timed out.")
            except httpx.HTTPError as e:
                last_err = JobsAPIError("network", f"Network error calling Adzuna: {e.__class__.__name__}")
            else:
                if resp.status_code == 200:
                    try:
                        data = resp.json()
                    except ValueError:
                        last_err = JobsAPIError("server", "Adzuna returned a non-JSON response.")
                    else:
                        currency = SUPPORTED_COUNTRIES[cc]
                        result = SearchResult(
                            total_count=int(data.get("count") or 0),
                            postings=[normalise_posting(r, currency, what) for r in data.get("results") or []],
                        )
                        self._cache[key] = (time.monotonic(), result)
                        return result
                elif resp.status_code in (401, 403):
                    raise JobsAPIError("auth", "Adzuna rejected the credentials (HTTP %d)." % resp.status_code)
                elif resp.status_code == 429:
                    last_err = JobsAPIError("rate_limit", "Adzuna rate limit hit (HTTP 429).")
                elif resp.status_code >= 500:
                    last_err = JobsAPIError("server", f"Adzuna server error (HTTP {resp.status_code}).")
                else:
                    raise JobsAPIError("bad_request", f"Adzuna rejected the query (HTTP {resp.status_code}).")

            if attempt < self.max_retries and last_err and last_err.retryable:
                retry_after = 0.0
                if last_err.kind == "rate_limit" and resp is not None:
                    try:
                        retry_after = min(float(resp.headers.get("Retry-After", 0)), 30.0)
                    except ValueError:
                        retry_after = 0.0
                delay = max(retry_after, 1.5 * (2 ** attempt))
                log.warning("Adzuna %s, retrying in %.1fs", last_err.kind, delay)
                time.sleep(delay)
        assert last_err is not None
        raise last_err
