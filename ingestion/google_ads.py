from __future__ import annotations

import datetime as dt
import os

from . import synthetic
from .base import BaseExtractor

_QUERY = """
SELECT
  customer.id, customer.currency_code,
  campaign.id, campaign.name,
  ad_group.id, ad_group_ad.ad.id,
  segments.date,
  metrics.cost_micros, metrics.impressions, metrics.clicks, metrics.conversions
FROM ad_group_ad
WHERE segments.date = '{d}'
"""

_ENV = [
    "GOOGLE_ADS_DEVELOPER_TOKEN",
    "GOOGLE_ADS_CLIENT_ID",
    "GOOGLE_ADS_CLIENT_SECRET",
    "GOOGLE_ADS_REFRESH_TOKEN",
    "GOOGLE_ADS_CUSTOMER_ID",
]


class GoogleAdsExtractor(BaseExtractor):
    source = "google_ads"
    table = "raw_google_ads_ad_insights"
    columns = [
        ("customer_id", "STRING"),
        ("campaign_id", "STRING"),
        ("campaign_name", "STRING"),
        ("ad_group_id", "STRING"),
        ("ad_id", "STRING"),
        ("segments_date", "DATE"),
        ("metrics_cost_micros", "INT64"),
        ("metrics_impressions", "INT64"),
        ("metrics_clicks", "INT64"),
        ("metrics_conversions", "FLOAT64"),
        ("customer_currency_code", "STRING"),
    ]

    def has_credentials(self) -> bool:
        return all(os.environ.get(k) for k in _ENV)

    def extract_synthetic(self, d: dt.date) -> list[dict]:
        return synthetic.google_ads(d)

    def extract_api(self, d: dt.date) -> list[dict]:
        from google.ads.googleads.client import GoogleAdsClient  # needs requirements-real.txt

        cfg = {
            "developer_token": os.environ["GOOGLE_ADS_DEVELOPER_TOKEN"],
            "client_id": os.environ["GOOGLE_ADS_CLIENT_ID"],
            "client_secret": os.environ["GOOGLE_ADS_CLIENT_SECRET"],
            "refresh_token": os.environ["GOOGLE_ADS_REFRESH_TOKEN"],
            "use_proto_plus": True,
        }
        if os.environ.get("GOOGLE_ADS_LOGIN_CUSTOMER_ID"):
            cfg["login_customer_id"] = os.environ["GOOGLE_ADS_LOGIN_CUSTOMER_ID"]
        client = GoogleAdsClient.load_from_dict(cfg)
        svc = client.get_service("GoogleAdsService")
        customer_id = os.environ["GOOGLE_ADS_CUSTOMER_ID"].replace("-", "")

        rows = []
        for batch in svc.search_stream(customer_id=customer_id, query=_QUERY.format(d=d)):
            for r in batch.results:
                rows.append(
                    {
                        "customer_id": str(r.customer.id),
                        "campaign_id": str(r.campaign.id),
                        "campaign_name": r.campaign.name,
                        "ad_group_id": str(r.ad_group.id),
                        "ad_id": str(r.ad_group_ad.ad.id),
                        "segments_date": r.segments.date,
                        "metrics_cost_micros": r.metrics.cost_micros,
                        "metrics_impressions": r.metrics.impressions,
                        "metrics_clicks": r.metrics.clicks,
                        "metrics_conversions": r.metrics.conversions,
                        "customer_currency_code": r.customer.currency_code,
                    }
                )
        return rows
