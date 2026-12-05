"""Deterministic synthetic ad-performance generator.

Produces rows in each platform's *native* raw shape (different column names,
units and types) so the dbt staging layer has real harmonisation work to do:

  * Google Ads   : cost in micros, ints, fractional conversions
  * TikTok       : every metric is a STRING, timestamp-style date
  * Pinterest    : spend in micro-dollars, UPPER_SNAKE-derived names

Same (platform, date) always yields the same data, so runs are reproducible.
"""
from __future__ import annotations

import datetime as dt
import random

# (campaign_id, name, base_daily_spend_usd, ctr, cvr, cpm_usd)
_CAMPAIGNS = {
    "google_ads": [
        ("2001", "Brand Search", 220, 0.060, 0.090, 28.0),
        ("2002", "Generic Search", 340, 0.035, 0.045, 22.0),
        ("2003", "Performance Max", 410, 0.020, 0.030, 14.0),
        ("2004", "YouTube Awareness", 150, 0.008, 0.006, 7.0),
    ],
    "tiktok": [
        ("3001", "Spark Ads - Prospecting", 260, 0.012, 0.018, 8.5),
        ("3002", "Retargeting - Cart", 120, 0.025, 0.070, 12.0),
        ("3003", "Creator Collab", 180, 0.015, 0.020, 9.0),
        ("3004", "Brand Takeover", 300, 0.006, 0.004, 6.0),
    ],
    "pinterest": [
        ("4001", "Shopping - Catalog", 190, 0.010, 0.040, 11.0),
        ("4002", "Seasonal Boards", 110, 0.007, 0.020, 9.5),
        ("4003", "Idea Pins Awareness", 90, 0.005, 0.008, 6.5),
        ("4004", "Retargeting", 80, 0.014, 0.055, 13.0),
    ],
}
_ADS_PER_CAMPAIGN = 3
_WEEKDAY_FACTOR = [1.00, 1.03, 1.05, 1.04, 0.98, 0.85, 0.80]  # Mon..Sun
ACCOUNT_IDS = {"google_ads": "123-456-7890", "tiktok": "7000000000001", "pinterest": "549000000001"}


def _rng(platform: str, d: dt.date) -> random.Random:
    return random.Random(f"{platform}-{d.isoformat()}")


def _generate(platform: str, d: dt.date) -> list[dict]:
    """Platform-neutral facts, later reshaped into each platform's native format."""
    rng = _rng(platform, d)
    # slow upward trend over time + weekday seasonality
    trend = 1 + 0.002 * (d - dt.date(2026, 1, 1)).days
    season = _WEEKDAY_FACTOR[d.weekday()]
    out = []
    for c_idx, (cid, cname, base, ctr, cvr, cpm) in enumerate(_CAMPAIGNS[platform]):
        for a_idx in range(_ADS_PER_CAMPAIGN):
            share = (0.5, 0.3, 0.2)[a_idx]
            spend = max(base * trend * season * share * rng.uniform(0.85, 1.15), 0.0)
            impressions = int(spend / cpm * 1000)
            clicks = min(impressions, int(impressions * ctr * rng.uniform(0.8, 1.2)))
            conversions = clicks * cvr * rng.uniform(0.7, 1.3)
            out.append(
                {
                    "campaign_id": cid,
                    "campaign_name": cname,
                    "ad_group_id": f"{cid}{a_idx}",
                    "ad_id": f"{cid}{c_idx}{a_idx}9",
                    "spend": round(spend, 2),
                    "impressions": impressions,
                    "clicks": clicks,
                    "conversions": conversions,
                }
            )
    return out


def google_ads(d: dt.date) -> list[dict]:
    return [
        {
            "customer_id": ACCOUNT_IDS["google_ads"].replace("-", ""),
            "campaign_id": r["campaign_id"],
            "campaign_name": r["campaign_name"],
            "ad_group_id": r["ad_group_id"],
            "ad_id": r["ad_id"],
            "segments_date": d.isoformat(),
            "metrics_cost_micros": int(r["spend"] * 1_000_000),
            "metrics_impressions": r["impressions"],
            "metrics_clicks": r["clicks"],
            "metrics_conversions": round(r["conversions"], 3),
            "customer_currency_code": "USD",
        }
        for r in _generate("google_ads", d)
    ]


def tiktok(d: dt.date) -> list[dict]:
    return [
        {
            "advertiser_id": ACCOUNT_IDS["tiktok"],
            "campaign_id": r["campaign_id"],
            "campaign_name": r["campaign_name"],
            "adgroup_id": r["ad_group_id"],
            "ad_id": r["ad_id"],
            "stat_time_day": f"{d.isoformat()} 00:00:00",
            "spend": f"{r['spend']:.2f}",
            "impressions": str(r["impressions"]),
            "clicks": str(r["clicks"]),
            "conversion": str(int(round(r["conversions"]))),
            "currency": "USD",
        }
        for r in _generate("tiktok", d)
    ]


def pinterest(d: dt.date) -> list[dict]:
    return [
        {
            "ad_account_id": ACCOUNT_IDS["pinterest"],
            "campaign_id": r["campaign_id"],
            "campaign_name": r["campaign_name"],
            "ad_group_id": r["ad_group_id"],
            "ad_id": r["ad_id"],
            "date": d.isoformat(),
            "spend_in_micro_dollar": int(r["spend"] * 1_000_000),
            "total_impression": r["impressions"],
            "total_clickthrough": r["clicks"],
            "total_conversions": int(round(r["conversions"])),
            "currency": "USD",
        }
        for r in _generate("pinterest", d)
    ]
