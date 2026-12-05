import datetime as dt

from ingestion import synthetic
from ingestion.google_ads import GoogleAdsExtractor
from ingestion.pinterest_ads import PinterestExtractor
from ingestion.tiktok_ads import TikTokExtractor

D = dt.date(2026, 11, 29)
CASES = [
    (synthetic.google_ads, GoogleAdsExtractor),
    (synthetic.tiktok, TikTokExtractor),
    (synthetic.pinterest, PinterestExtractor),
]


def test_deterministic():
    for fn, _ in CASES:
        assert fn(D) == fn(D)


def test_differs_by_day():
    for fn, _ in CASES:
        assert fn(D) != fn(D - dt.timedelta(days=1))


def test_row_shape_matches_declared_raw_schema():
    for fn, cls in CASES:
        declared = {name for name, _ in cls.columns}
        for row in fn(D):
            assert set(row) == declared


def test_ad_ids_unique_per_day():
    for fn, _ in CASES:
        ids = [r["ad_id"] for r in fn(D)]
        assert len(ids) == len(set(ids)) == 12


def test_google_units_and_sanity():
    for r in synthetic.google_ads(D):
        assert isinstance(r["metrics_cost_micros"], int)
        assert r["metrics_clicks"] <= r["metrics_impressions"]


def test_tiktok_metrics_are_strings():
    for r in synthetic.tiktok(D):
        assert all(isinstance(r[k], str) for k in ("spend", "impressions", "clicks", "conversion"))
        assert r["stat_time_day"].endswith("00:00:00")
