from __future__ import annotations

import datetime as dt
import os
from collections.abc import Iterator

from . import synthetic
from .base import BaseExtractor
from .utils import http_session

_BASE = "https://api.pinterest.com/v5"
_COLUMNS = "SPEND_IN_MICRO_DOLLAR,TOTAL_IMPRESSION,TOTAL_CLICKTHROUGH,TOTAL_CONVERSIONS"


class PinterestExtractor(BaseExtractor):
    source = "pinterest"
    table = "raw_pinterest_ad_insights"
    columns = [
        ("ad_account_id", "STRING"),
        ("campaign_id", "STRING"),
        ("campaign_name", "STRING"),
        ("ad_group_id", "STRING"),
        ("ad_id", "STRING"),
        ("date", "DATE"),
        ("spend_in_micro_dollar", "INT64"),
        ("total_impression", "INT64"),
        ("total_clickthrough", "INT64"),
        ("total_conversions", "INT64"),
        ("currency", "STRING"),
    ]

    def __init__(self, mode: str = "auto"):
        super().__init__(mode)
        self.session = http_session()

    def has_credentials(self) -> bool:
        return bool(
            os.environ.get("PINTEREST_ACCESS_TOKEN") and os.environ.get("PINTEREST_AD_ACCOUNT_ID")
        )

    def extract_synthetic(self, d: dt.date) -> list[dict]:
        return synthetic.pinterest(d)

    # ---- helpers -------------------------------------------------------
    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {os.environ['PINTEREST_ACCESS_TOKEN']}"}

    def _paged(self, path: str, params: dict | None = None) -> Iterator[dict]:
        bookmark = None
        while True:
            p = {**(params or {}), "page_size": 250}
            if bookmark:
                p["bookmark"] = bookmark
            r = self.session.get(f"{_BASE}{path}", headers=self._headers(), params=p, timeout=60)
            r.raise_for_status()
            body = r.json()
            yield from body.get("items", [])
            bookmark = body.get("bookmark")
            if not bookmark:
                break

    # ---- extraction ----------------------------------------------------
    def extract_api(self, d: dt.date) -> list[dict]:
        acct = os.environ["PINTEREST_AD_ACCOUNT_ID"]
        currency = os.environ.get("PINTEREST_CURRENCY", "USD")

        campaigns = {c["id"]: c.get("name") for c in self._paged(f"/ad_accounts/{acct}/campaigns")}
        ads = {a["id"]: a for a in self._paged(f"/ad_accounts/{acct}/ads")}
        ad_ids = list(ads)

        rows = []
        for i in range(0, len(ad_ids), 100):  # API accepts max 100 ad ids per call
            chunk = ad_ids[i : i + 100]
            r = self.session.get(
                f"{_BASE}/ad_accounts/{acct}/ads/analytics",
                headers=self._headers(),
                params={
                    "start_date": d.isoformat(),
                    "end_date": d.isoformat(),
                    "ad_ids": ",".join(chunk),
                    "columns": _COLUMNS,
                    "granularity": "DAY",
                },
                timeout=60,
            )
            r.raise_for_status()
            for rec in r.json():
                m = rec.get("metrics", rec)  # response shape differs slightly by endpoint version
                ad_id = str(rec.get("AD_ID") or m.get("AD_ID"))
                ad = ads.get(ad_id, {})
                rows.append(
                    {
                        "ad_account_id": acct,
                        "campaign_id": ad.get("campaign_id"),
                        "campaign_name": campaigns.get(ad.get("campaign_id")),
                        "ad_group_id": ad.get("ad_group_id"),
                        "ad_id": ad_id,
                        "date": m.get("DATE") or d.isoformat(),
                        "spend_in_micro_dollar": m.get("SPEND_IN_MICRO_DOLLAR"),
                        "total_impression": m.get("TOTAL_IMPRESSION"),
                        "total_clickthrough": m.get("TOTAL_CLICKTHROUGH"),
                        "total_conversions": m.get("TOTAL_CONVERSIONS"),
                        "currency": currency,
                    }
                )
        return rows
