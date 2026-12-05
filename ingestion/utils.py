from __future__ import annotations

import datetime as dt
import logging

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

log = logging.getLogger("ads_elt")


def http_session() -> requests.Session:
    """requests.Session with exponential backoff on 429/5xx."""
    retry = Retry(
        total=5,
        backoff_factor=1.5,  # 0s, 1.5s, 3s, 6s, 12s ...
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET", "POST"),
        respect_retry_after_header=True,
    )
    s = requests.Session()
    s.mount("https://", HTTPAdapter(max_retries=retry))
    return s


def resolve_date(value: str) -> dt.date:
    if value == "yesterday":
        return dt.date.today() - dt.timedelta(days=1)
    if value == "today":
        return dt.date.today()
    return dt.date.fromisoformat(value)


def date_range(end: dt.date, days: int) -> list[dt.date]:
    """`days` consecutive dates ending on (and including) `end`, oldest first."""
    return [end - dt.timedelta(days=i) for i in range(days - 1, -1, -1)]


def span(start: dt.date, end: dt.date) -> list[dt.date]:
    if start > end:
        raise ValueError("start date is after end date")
    return [start + dt.timedelta(days=i) for i in range((end - start).days + 1)]
