import datetime as dt
from unittest.mock import MagicMock

import pytest

pytest.importorskip("google.cloud.bigquery")

from ingestion.config import Settings  # noqa: E402
from ingestion.loader import BigQueryLoader  # noqa: E402


def test_load_targets_partition_decorator_and_truncates():
    client = MagicMock()
    loader = BigQueryLoader(Settings("proj", "raw_ads", "US"), client=client)

    n = loader.load("raw_t", [("a", "STRING")], [{"a": "x"}], dt.date(2026, 11, 29))

    assert n == 1
    args, kwargs = client.load_table_from_json.call_args
    assert args[1] == "proj.raw_ads.raw_t$20261129"
    assert kwargs["job_config"].write_disposition == "WRITE_TRUNCATE"
    assert kwargs["job_config"].time_partitioning.field == "_report_date"


def test_load_skips_empty():
    client = MagicMock()
    loader = BigQueryLoader(Settings("proj", "raw_ads", "US"), client=client)
    assert loader.load("raw_t", [], [], dt.date(2026, 11, 29)) == 0
    client.load_table_from_json.assert_not_called()
