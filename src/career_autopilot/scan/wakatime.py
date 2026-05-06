"""WakaTime summaries — optional weekly enrichment.

Only runs when `WAKATIME_API_KEY` is set in the environment. Returns
`{project_name_lower: total_seconds}`.
"""

from __future__ import annotations

import os
from datetime import date

import httpx

API_URL = "https://wakatime.com/api/v1/users/current/summaries"


def fetch_weekly_seconds(week_start: date, week_end: date) -> dict[str, float]:
    """Return {project_name (lower-cased): total_seconds} or empty dict."""
    api_key = os.environ.get("WAKATIME_API_KEY")
    if not api_key:
        return {}

    try:
        resp = httpx.get(
            API_URL,
            params={
                "start": week_start.isoformat(),
                "end": week_end.isoformat(),
            },
            auth=(api_key, ""),
            timeout=15.0,
        )
        resp.raise_for_status()
    except (httpx.HTTPError, httpx.TimeoutException):
        return {}

    payload = resp.json().get("data", [])

    totals: dict[str, float] = {}
    for day in payload:
        for proj in day.get("projects", []):
            name = (proj.get("name") or "").lower()
            secs = float(proj.get("total_seconds", 0))
            if name:
                totals[name] = totals.get(name, 0.0) + secs

    return totals
