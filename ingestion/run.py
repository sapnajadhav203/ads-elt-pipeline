"""CLI entrypoint.

Examples
  python -m ingestion.run --source all --date yesterday --days 3
  python -m ingestion.run --source tiktok --date 2026-11-29 --mode api
  python -m ingestion.run --source all --start 2026-10-01 --end 2026-10-31   # backfill
"""
from __future__ import annotations

import argparse
import logging
import sys

from .config import get_settings
from .google_ads import GoogleAdsExtractor
from .loader import BigQueryLoader
from .pinterest_ads import PinterestExtractor
from .tiktok_ads import TikTokExtractor
from .utils import date_range, resolve_date, span

EXTRACTORS = {
    "google_ads": GoogleAdsExtractor,
    "tiktok": TikTokExtractor,
    "pinterest": PinterestExtractor,
}

log = logging.getLogger("ads_elt")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Load ad platform data into BigQuery raw tables")
    p.add_argument("--source", default="all", choices=["all", *EXTRACTORS])
    p.add_argument("--date", default="yesterday", help="YYYY-MM-DD | yesterday | today")
    p.add_argument("--days", type=int, default=1, help="reload N days ending at --date")
    p.add_argument("--start", help="backfill start YYYY-MM-DD (use with --end)")
    p.add_argument("--end", help="backfill end YYYY-MM-DD")
    p.add_argument(
        "--mode",
        default="auto",
        choices=["auto", "api", "synthetic"],
        help="auto = API when credentials are set, otherwise synthetic data",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    if args.start or args.end:
        if not (args.start and args.end):
            raise SystemExit("--start and --end must be used together")
        dates = span(resolve_date(args.start), resolve_date(args.end))
    else:
        dates = date_range(resolve_date(args.date), args.days)

    names = list(EXTRACTORS) if args.source == "all" else [args.source]
    loader = BigQueryLoader(get_settings())

    failures = 0
    for name in names:
        extractor = EXTRACTORS[name](mode=args.mode)
        for d in dates:
            try:
                extractor.run(d, loader)
            except Exception:  # keep going so one bad source/day doesn't block the rest
                failures += 1
                log.exception("[%s] failed for %s", name, d)

    if failures:
        log.error("%d extraction(s) failed", failures)
        return 1
    log.info("Ingestion finished OK: %d source(s) x %d day(s)", len(names), len(dates))
    return 0


if __name__ == "__main__":
    sys.exit(main())
