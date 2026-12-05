from __future__ import annotations

import datetime as dt
import json
import os

from . import synthetic
from .base import BaseExtractor
from .utils import http_session

_URL = "https://business-api.tiktok.com/open_api/v1.3/report/integrated/get/"
_METRICS = [
    "campaign_id", "campaign_name", "adgroup_id",
    "spend", "impressions", "clicks", "conversion",
]  # fmt: skip


class TikTokExtractor(BaseExtractor):
    source = "tiktok"
    table = "raw_tiktok_ad_insights"
    columns = [
        ("advertiser_id", "STRING"),
        ("campaign_id", "STRING"),
        ("campaign_name", "STRING"),
        ("adgroup_id", "STRING"),
        ("ad_id", "STRING"),
        ("stat_time_day", "STRING"),
        ("spend", "STRING"),  # TikTok returns metrics as strings - kept raw on purpose
        ("impressions", "STRING"),
        ("clicks", "STRING"),
        ("conversion", "STRING"),
        ("currency", "STRING"),
    ]

    def __init__(self, mode: str = "auto"):
        super().__init__(mode)
        self.session = http_session()

    def has_credentials(self) -> bool:
        return bool(
            os.environ.get("TIKTOK_ACCESS_TOKEN") and os.environ.get("TIKTOK_ADVERTISER_ID")
        )

    def extract_synthetic(self, d: dt.date) -> list[dict]:
        return synthetic.tiktok(d)

    def extract_api(self, d: dt.date) -> list[dict]:
        token = os.environ["TIKTOK_ACCESS_TOKEN"]
        adv = os.environ["TIKTOK_ADVERTISER_ID"]
        currency = os.environ.get("TIKTOK_CURRENCY", "USD")
        rows, page = [], 1
        while True:
            resp = self.session.get(
                _URL,
                headers={"Access-Token": token},
                params={
                    "advertiser_id": adv,
                    "report_type": "BASIC",
                    "data_level": "AUCTION_AD",
                    "dimensions": json.dumps(["ad_id", "stat_time_day"]),
                    "metrics": json.dumps(_METRICS),
                    "start_date": d.isoformat(),
                    "end_date": d.isoformat(),
                    "page": page,
                    "page_size": 1000,
                },
                timeout=60,
            )
            resp.raise_for_status()
            body = resp.json()
            if body.get("code") != 0:
                raise RuntimeError(f"TikTok API error: {body.get('code')} {body.get('message')}")
            data = body["data"]
            for item in data.get("list", []):
                m, dim = item["metrics"], item["dimensions"]
                rows.append(
                    {
                        "advertiser_id": adv,
                        "campaign_id": m.get("campaign_id"),
                        "campaign_name": m.get("campaign_name"),
                        "adgroup_id": m.get("adgroup_id"),
                        "ad_id": dim["ad_id"],
                        "stat_time_day": dim["stat_time_day"],
                        "spend": m.get("spend"),
                        "impressions": m.get("impressions"),
                        "clicks": m.get("clicks"),
                        "conversion": m.get("conversion"),
                        "currency": currency,
                    }
                )
            if page >= data.get("page_info", {}).get("total_page", 1):
                break
            page += 1
        return rows
