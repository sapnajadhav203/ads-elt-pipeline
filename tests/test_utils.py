import datetime as dt

import pytest

from ingestion.utils import date_range, resolve_date, span


def test_date_range_oldest_first():
    end = dt.date(2026, 11, 29)
    assert date_range(end, 3) == [dt.date(2026, 11, 27), dt.date(2026, 11, 28), end]


def test_span_inclusive():
    assert len(span(dt.date(2026, 10, 1), dt.date(2026, 10, 31))) == 31


def test_span_rejects_reversed():
    with pytest.raises(ValueError):
        span(dt.date(2026, 10, 2), dt.date(2026, 10, 1))


def test_resolve_date():
    assert resolve_date("2026-01-02") == dt.date(2026, 1, 2)
    assert resolve_date("yesterday") == dt.date.today() - dt.timedelta(days=1)
