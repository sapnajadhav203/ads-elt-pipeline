from __future__ import annotations

import datetime as dt
import logging
import uuid
from abc import ABC, abstractmethod

log = logging.getLogger("ads_elt")


class BaseExtractor(ABC):
    """One subclass per ad platform.

    `columns` is the explicit raw schema (platform-native column names).
    Lineage columns are appended automatically by the loader.
    """

    source: str
    table: str
    columns: list[tuple[str, str]]

    def __init__(self, mode: str = "auto"):
        """mode: 'auto' (API if credentials exist, else synthetic) | 'api' | 'synthetic'."""
        if mode not in {"auto", "api", "synthetic"}:
            raise ValueError(f"bad mode {mode}")
        if mode == "auto":
            mode = "api" if self.has_credentials() else "synthetic"
        self.mode = mode

    @abstractmethod
    def has_credentials(self) -> bool: ...

    @abstractmethod
    def extract_api(self, report_date: dt.date) -> list[dict]: ...

    @abstractmethod
    def extract_synthetic(self, report_date: dt.date) -> list[dict]: ...

    def extract(self, report_date: dt.date) -> list[dict]:
        if self.mode == "api":
            return self.extract_api(report_date)
        return self.extract_synthetic(report_date)

    def add_metadata(self, rows: list[dict], report_date: dt.date, batch_id: str) -> list[dict]:
        now = dt.datetime.now(dt.timezone.utc).isoformat()
        return [
            {
                **r,
                "_report_date": report_date.isoformat(),
                "_source": f"{self.source}:{self.mode}",
                "_batch_id": batch_id,
                "_ingested_at": now,
            }
            for r in rows
        ]

    def run(self, report_date: dt.date, loader) -> int:
        log.info("[%s] extracting %s (mode=%s)", self.source, report_date, self.mode)
        rows = self.extract(report_date)
        rows = self.add_metadata(rows, report_date, batch_id=str(uuid.uuid4()))
        return loader.load(self.table, self.columns, rows, report_date)
