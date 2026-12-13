"""The jobs API exposed to the model as a LangChain tool.

The tool uses ``response_format="content_and_artifact"``: the model only sees a compact
JSON summary of each page (counts + sample titles), while the full postings travel in
the ``artifact`` straight into graph state. This keeps the tool-calling conversation
small no matter how many postings we fetch.
"""

from __future__ import annotations

import json

from langchain_core.tools import BaseTool, tool

from .jobs_api import SUPPORTED_COUNTRIES, JobsAPIError, JobsClient


def make_search_jobs_tool(client: JobsClient, results_per_page: int = 50) -> BaseTool:
    @tool(response_format="content_and_artifact")
    def search_jobs(
        what: str,
        country: str,
        where: str = "",
        page: int = 1,
        max_days_old: int = 30,
    ) -> tuple[str, dict]:
        """Search live job postings on the Adzuna jobs board.

        Args:
            what: Job title or keywords, e.g. "data analyst". Use one title variant per call.
            country: Two-letter Adzuna country code, e.g. "us", "in", "gb".
            where: City or region within the country, e.g. "Bangalore" or "Texas". Empty string = whole country.
            page: Results page, starting at 1. Each page has up to 50 postings.
            max_days_old: Only return postings published within this many days.
        """
        try:
            res = client.search(
                country=country, what=what, where=where, page=page,
                max_days_old=max_days_old, results_per_page=results_per_page,
            )
        except JobsAPIError as e:
            hint = {
                "rate_limit": "Rate limited: make fewer calls.",
                "timeout": "Timed out: you may retry this call once.",
                "bad_request": f"Check the query; supported countries: {', '.join(sorted(SUPPORTED_COUNTRIES))}.",
                "auth": "Credentials rejected: stop calling the tool.",
                "config": "Jobs API not configured: stop calling the tool.",
            }.get(e.kind, "")
            content = json.dumps({"error": e.kind, "message": str(e), "hint": hint})
            return content, {"postings": [], "error": e.kind, "error_message": str(e), "total_count": 0}

        summary = {
            "what": what, "where": where, "country": country, "page": page,
            "returned": len(res.postings),
            "total_matching": res.total_count,
            "more_pages_available": page * results_per_page < res.total_count,
            "sample_titles": [p["title"] for p in res.postings[:8]],
        }
        return json.dumps(summary), {"postings": res.postings, "total_count": res.total_count, "error": None}

    return search_jobs
