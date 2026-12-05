import datetime as dt
from unittest.mock import MagicMock

from ingestion.tiktok_ads import TikTokExtractor

D = dt.date(2026, 11, 29)


def _tiktok_page(total_pages):
    resp = MagicMock()
    resp.raise_for_status.return_value = None
    resp.json.return_value = {
        "code": 0,
        "data": {
            "page_info": {"total_page": total_pages},
            "list": [
                {
                    "dimensions": {"ad_id": "1", "stat_time_day": "2026-11-29 00:00:00"},
                    "metrics": {
                        "campaign_id": "9", "campaign_name": "C", "adgroup_id": "5",
                        "spend": "1.50", "impressions": "100", "clicks": "3", "conversion": "1",
                    },
                }
            ],
        },
    }
    return resp


def test_tiktok_paginates_and_flattens(monkeypatch):
    monkeypatch.setenv("TIKTOK_ACCESS_TOKEN", "t")
    monkeypatch.setenv("TIKTOK_ADVERTISER_ID", "adv")
    ex = TikTokExtractor(mode="api")
    ex.session = MagicMock()
    ex.session.get.side_effect = [_tiktok_page(2), _tiktok_page(2)]

    rows = ex.extract(D)

    assert ex.session.get.call_count == 2
    assert len(rows) == 2
    assert rows[0]["advertiser_id"] == "adv"
    assert rows[0]["spend"] == "1.50"


def test_auto_mode_falls_back_to_synthetic_without_credentials(monkeypatch):
    monkeypatch.delenv("TIKTOK_ACCESS_TOKEN", raising=False)
    monkeypatch.delenv("TIKTOK_ADVERTISER_ID", raising=False)
    assert TikTokExtractor(mode="auto").mode == "synthetic"


def test_metadata_columns_added():
    ex = TikTokExtractor(mode="synthetic")
    rows = ex.add_metadata([{"a": 1}], D, "batch-1")
    assert rows[0]["_report_date"] == "2026-11-29"
    assert rows[0]["_batch_id"] == "batch-1"
    assert rows[0]["_source"] == "tiktok:synthetic"
    assert "_ingested_at" in rows[0]
